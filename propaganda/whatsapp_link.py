# -*- coding: utf-8 -*-
"""Links wa.me (abre WhatsApp no navegador / app)."""

from __future__ import annotations

import re
from urllib.parse import quote


def telefone_para_wa_me(telefone: str) -> str | None:
    """
    Retorna número só dígitos com DDI 55 para wa.me, ou None se inválido.
    Aceita telefone BR 10 ou 11 dígitos (após limpar).
    """
    d = re.sub(r"\D", "", (telefone or "").strip())
    if len(d) == 11:
        return "55" + d
    if len(d) == 10:
        return "55" + d
    if len(d) >= 12 and d.startswith("55") and len(d) <= 13:
        return d
    return None


def url_whatsapp(telefone: str, mensagem: str) -> str | None:
    num = telefone_para_wa_me(telefone)
    if not num:
        return None
    q = quote(mensagem or "", safe="")
    return f"https://wa.me/{num}?text={q}"
