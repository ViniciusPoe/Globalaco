# -*- coding: utf-8 -*-
"""Limites configuráveis (env .env)."""

import os


def propaganda_max_clientes_lote() -> int:
    raw = os.environ.get("PROPAGANDA_MAX_CLIENTES_LOTE", "100")
    try:
        n = int(raw)
    except ValueError:
        return 100
    return max(1, min(n, 200))


def propaganda_whatsapp_por_dia() -> int:
    raw = os.environ.get("PROPAGANDA_WHATSAPP_POR_DIA", "10")
    try:
        n = int(raw)
    except ValueError:
        return 10
    return max(1, min(n, 50))


def propaganda_cooldown_dias() -> int:
    raw = os.environ.get("PROPAGANDA_COOLDOWN_DIAS", "15")
    try:
        n = int(raw)
    except ValueError:
        return 15
    return max(1, min(n, 365))


def smtp_propaganda_credenciais() -> tuple[str, str]:
    """E-mail e senha de app Gmail (ou conta configurada) para disparo."""
    e = (os.environ.get("PROPAGANDA_SMTP_EMAIL") or "").strip()
    s = (os.environ.get("PROPAGANDA_SMTP_SENHA") or "").strip()
    return e, s
