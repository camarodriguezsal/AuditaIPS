#!/usr/bin/env python3
"""Verificador determinístico de configuración de fronteras hexagonales en AuditaIPS."""

from __future__ import annotations

import sys
from pathlib import Path

REQUIRED_RUFF_DIRS = [
    "src/audita_ips/bc1_ingesta/domain",
    "src/audita_ips/bc1_ingesta/application",
    "src/audita_ips/bc2_conocimiento/domain",
    "src/audita_ips/bc2_conocimiento/application",
    "src/audita_ips/bc3_preauditoria/domain",
    "src/audita_ips/bc3_preauditoria/application",
    "src/audita_ips/bc4_glosas/domain",
    "src/audita_ips/bc4_glosas/application",
    "src/audita_ips/adapters/inbound",
]

REQUIRED_BANNED_IN_CORE = [
    "fastapi",
    "mcp",
    "langgraph",
    "langchain_google_genai",
    "pgvector",
    "psycopg",
]


def main() -> int:
    root = Path(__file__).resolve().parents[3]
    errors: list[str] = []

    for rel_dir in REQUIRED_RUFF_DIRS:
        ruff_path = root / rel_dir / "ruff.toml"
        if not ruff_path.exists():
            errors.append(f"Falta archivo de fronteras: {rel_dir}/ruff.toml")
            continue
        content = ruff_path.read_text(encoding="utf-8")
        if "TID251" not in content:
            errors.append(f"{rel_dir}/ruff.toml no activa la regla TID251.")
        if rel_dir.endswith(("domain", "application")):
            for banned in REQUIRED_BANNED_IN_CORE:
                if f'"{banned}"' not in content:
                    errors.append(f"{rel_dir}/ruff.toml no prohíbe '{banned}'.")

    if errors:
        for err in errors:
            print(f"[ERROR] {err}", file=sys.stderr)
        return 1

    print("[OK] Todas las fronteras hexagonales ruff.toml están configuradas correctamente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
