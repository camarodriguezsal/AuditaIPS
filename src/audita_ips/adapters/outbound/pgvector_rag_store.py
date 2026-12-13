"""Adaptador secundario PostgreSQL 16 + pgvector (ADR-003, gemini-embedding-001 768d)."""

from __future__ import annotations

import os
from datetime import date
from typing import Any

import psycopg
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from pgvector.psycopg import register_vector

from audita_ips.bc2_conocimiento.domain.models import CitaVerificada, NormativeChunk
from audita_ips.shared.logging import get_logger, log_event

_logger = get_logger("audita_ips.adapters.pgvector")


class PgVectorNormativeRagStore:
    """Implementa NormativeRagPort sobre pgvector (HNSW coseno) + tsvector léxico."""

    def __init__(
        self,
        dsn: str,
        *,
        embeddings_provider: Any | None = None,
        dimensions: int = 768,
    ) -> None:
        self._dsn = dsn
        self._dimensions = dimensions
        if embeddings_provider is not None:
            self._embeddings = embeddings_provider
        else:
            model = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")
            api_key = os.getenv("GEMINI_API_KEY", "")
            self._embeddings = GoogleGenerativeAIEmbeddings(
                model=model,
                google_api_key=api_key,
                output_dimensionality=dimensions,
            )
        self._init_schema()

    def _connect(self) -> psycopg.Connection[Any]:
        conn = psycopg.connect(self._dsn)
        register_vector(conn)
        return conn

    def _init_schema(self) -> None:
        # Regla crítica psycopg v3 + pgvector: confirmar CREATE EXTENSION antes de register_vector
        with psycopg.connect(self._dsn) as conn:
            conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            conn.commit()

        with self._connect() as conn:
            conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS bc2_normative_chunks (
                    chunk_id TEXT PRIMARY KEY,
                    fuente TEXT NOT NULL,
                    articulo TEXT NOT NULL,
                    numeral TEXT NOT NULL,
                    contenido TEXT NOT NULL,
                    vigencia_desde DATE NOT NULL,
                    modalidades TEXT[] NOT NULL DEFAULT '{{}}',
                    codigos_glosa TEXT[] NOT NULL DEFAULT '{{}}',
                    embedding vector({self._dimensions}) NOT NULL,
                    contenido_tsv tsvector GENERATED ALWAYS AS (
                        to_tsvector('spanish', fuente || ' ' || articulo || ' ' || numeral || ' ' || contenido)
                    ) STORED
                );
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_bc2_normative_hnsw
                ON bc2_normative_chunks
                USING hnsw (embedding vector_cosine_ops);
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_bc2_normative_tsv
                ON bc2_normative_chunks
                USING gin (contenido_tsv);
                """
            )
            conn.commit()

    def index_chunks(self, chunks: list[NormativeChunk]) -> int:
        if not chunks:
            return 0
        texts = [
            f"{c.fuente} | {c.articulo} {c.numeral}: {c.contenido}"
            for c in chunks
        ]
        vectors = self._embeddings.embed_documents(texts)

        with self._connect() as conn:
            for chunk, vec in zip(chunks, vectors, strict=True):
                conn.execute(
                    """
                    INSERT INTO bc2_normative_chunks (
                        chunk_id, fuente, articulo, numeral, contenido,
                        vigencia_desde, modalidades, codigos_glosa, embedding
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (chunk_id) DO UPDATE SET
                        fuente = EXCLUDED.fuente,
                        articulo = EXCLUDED.articulo,
                        numeral = EXCLUDED.numeral,
                        contenido = EXCLUDED.contenido,
                        vigencia_desde = EXCLUDED.vigencia_desde,
                        modalidades = EXCLUDED.modalidades,
                        codigos_glosa = EXCLUDED.codigos_glosa,
                        embedding = EXCLUDED.embedding;
                    """,
                    (
                        chunk.chunk_id,
                        chunk.fuente,
                        chunk.articulo,
                        chunk.numeral,
                        chunk.contenido,
                        chunk.vigencia_desde,
                        list(chunk.modalidades),
                        list(chunk.codigos_glosa),
                        vec,
                    ),
                )
            conn.commit()
        log_event(
            _logger,
            "pgvector_chunks_indexed",
            correlation_id="SYSTEM",
            bounded_context="BC-2",
            count=len(chunks),
        )
        return len(chunks)

    def get_chunk(self, chunk_id: str) -> NormativeChunk | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT chunk_id, fuente, articulo, numeral, contenido,
                       vigencia_desde, modalidades, codigos_glosa
                FROM bc2_normative_chunks
                WHERE chunk_id = %s;
                """,
                (chunk_id,),
            ).fetchone()
        if not row:
            return None
        return NormativeChunk(
            chunk_id=row[0],
            fuente=row[1],
            articulo=row[2],
            numeral=row[3],
            contenido=row[4],
            vigencia_desde=row[5] if isinstance(row[5], date) else date.fromisoformat(str(row[5])),
            modalidades=tuple(row[6] or ()),
            codigos_glosa=tuple(row[7] or ()),
        )

    def hybrid_search(
        self,
        query: str,
        *,
        limit: int = 4,
        modalidad: str | None = None,
        codigo_glosa: str | None = None,
    ) -> list[CitaVerificada]:
        query_vec = self._embeddings.embed_query(query)
        mod_upper = modalidad.strip().upper() if modalidad else None
        glosa_upper = codigo_glosa.strip().upper() if codigo_glosa else None

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    chunk_id,
                    fuente,
                    articulo,
                    numeral,
                    contenido,
                    (
                        0.65 * (1 - (embedding <=> %s::vector))
                        + 0.35 * COALESCE(
                            ts_rank_cd(contenido_tsv, plainto_tsquery('spanish', %s)),
                            0
                        )
                        + CASE WHEN %s::text IS NOT NULL AND %s = ANY(modalidades)
                               THEN 0.20 ELSE 0 END
                        + CASE WHEN %s::text IS NOT NULL AND %s = ANY(codigos_glosa)
                               THEN 0.25 ELSE 0 END
                    ) AS hybrid_score
                FROM bc2_normative_chunks
                ORDER BY hybrid_score DESC
                LIMIT %s;
                """,
                (query_vec, query, mod_upper, mod_upper, glosa_upper, glosa_upper, limit),
            ).fetchall()

        return [
            CitaVerificada(
                chunk_id=row[0],
                fuente=row[1],
                articulo=row[2],
                numeral=row[3],
                extracto=row[4],
                score=min(1.0, round(float(row[5]), 4)),
            )
            for row in rows
        ]

    def ping(self) -> bool:
        with psycopg.connect(self._dsn) as conn:
            conn.execute("SELECT 1;")
        return True
