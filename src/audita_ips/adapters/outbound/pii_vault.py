"""Bóveda PII cifrada con AES-256-GCM (ADR-001, Ley 1581/2012, NFR-07)."""

from __future__ import annotations

import base64
import os
from dataclasses import dataclass

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


@dataclass(frozen=True)
class _EncryptedEntry:
    categoria_pii: str
    nonce: bytes
    ciphertext: bytes


class AesGcmPiiVault:
    """Implementa PiiVaultPort cifrando cada token PII en reposo con AES-256-GCM."""

    def __init__(self, key_b64: str | None = None) -> None:
        raw_b64 = key_b64 or os.getenv("PII_VAULT_KEY_B64", "")
        if raw_b64:
            key = base64.b64decode(raw_b64)
            if len(key) != 32:
                raise ValueError("PII_VAULT_KEY_B64 debe decodificar exactamente 32 bytes (256 bits).")
        else:
            key = AESGCM.generate_key(bit_length=256)
        self._aesgcm = AESGCM(key)
        # paquete_id -> {token -> _EncryptedEntry}
        self._vault: dict[str, dict[str, _EncryptedEntry]] = {}

    def store_tokens(
        self,
        paquete_id: str,
        token_map: dict[str, tuple[str, str]],
    ) -> None:
        bucket = self._vault.setdefault(paquete_id, {})
        aad = paquete_id.encode("utf-8")
        for token, (categoria, raw_value) in token_map.items():
            nonce = os.urandom(12)
            ciphertext = self._aesgcm.encrypt(nonce, raw_value.encode("utf-8"), aad)
            bucket[token] = _EncryptedEntry(
                categoria_pii=categoria,
                nonce=nonce,
                ciphertext=ciphertext,
            )

    def depseudonymize_text(self, paquete_id: str, anonymized_text: str) -> str:
        """Des-pseudonimiza controladamente solo al aprobarse HITL (RF-10)."""
        bucket = self._vault.get(paquete_id, {})
        if not bucket:
            return anonymized_text
        aad = paquete_id.encode("utf-8")
        restored = anonymized_text
        for token, entry in bucket.items():
            if token in restored:
                plaintext = self._aesgcm.decrypt(entry.nonce, entry.ciphertext, aad).decode("utf-8")
                restored = restored.replace(token, plaintext)
        return restored

    def inspect_encrypted_blob(self, paquete_id: str, token: str) -> bytes | None:
        """Expone únicamente el ciphertext (para pruebas de verificación de cifrado en reposo)."""
        entry = self._vault.get(paquete_id, {}).get(token)
        return entry.ciphertext if entry else None
