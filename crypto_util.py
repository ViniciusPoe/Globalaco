# -*- coding: utf-8 -*-
"""Criptografia de dados sensíveis (Fernet / AES-128-CBC)."""

from __future__ import annotations

import logging
import os

from env_config import load_project_dotenv

log = logging.getLogger(__name__)

load_project_dotenv()

_KEY_ENV = "SMTP_ENCRYPTION_KEY"


def _get_key() -> bytes | None:
    raw = (os.environ.get(_KEY_ENV) or "").strip()
    if not raw:
        return None
    return raw.encode("utf-8")


def encriptar(texto: str) -> str:
    """Retorna o texto criptografado (base64). Se não houver chave, retorna vazio."""
    if not texto:
        return ""
    key = _get_key()
    if not key:
        log.warning("SMTP_ENCRYPTION_KEY não configurada no .env — senha não será salva.")
        return ""
    from cryptography.fernet import Fernet

    f = Fernet(key)
    return f.encrypt(texto.encode("utf-8")).decode("utf-8")


def decriptar(token: str) -> str:
    """Retorna o texto original. Se falhar, retorna string vazia."""
    if not token:
        return ""
    key = _get_key()
    if not key:
        return ""
    from cryptography.fernet import Fernet, InvalidToken

    try:
        f = Fernet(key)
        return f.decrypt(token.encode("utf-8")).decode("utf-8")
    except (InvalidToken, Exception) as e:
        log.warning("Falha ao decriptar token (dado corrompido ou chave incorreta): %s", e)
        return ""


def chave_configurada() -> bool:
    """Retorna True se a chave de criptografia está presente no .env."""
    return bool(_get_key())
