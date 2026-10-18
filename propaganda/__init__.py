# -*- coding: utf-8 -*-
"""Envio de propaganda (e-mail / WhatsApp) para clientes."""

from propaganda.limites import (
    propaganda_cooldown_dias,
    propaganda_max_clientes_lote,
    propaganda_whatsapp_por_dia,
    smtp_propaganda_credenciais,
)
from propaganda.ia_gerar_texto import (
    extrair_json_da_resposta_ia,
    gerar_textos_propaganda_ia,
)
from propaganda.placeholders import aplicar_placeholders_propaganda
from propaganda.whatsapp_link import telefone_para_wa_me, url_whatsapp

__all__ = [
    "aplicar_placeholders_propaganda",
    "extrair_json_da_resposta_ia",
    "gerar_textos_propaganda_ia",
    "propaganda_cooldown_dias",
    "propaganda_max_clientes_lote",
    "propaganda_whatsapp_por_dia",
    "smtp_propaganda_credenciais",
    "telefone_para_wa_me",
    "url_whatsapp",
]
