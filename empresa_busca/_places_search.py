# -*- coding: utf-8 -*-
"""Lógica comum de busca Places (usada por service.py e fornecedor_places_service.py)."""

from __future__ import annotations

from empresa_busca.env_util import places_api_key
from empresa_busca.google_places import PlacesApiError, buscar_multiplas_queries_novas


def executar_busca_places(
    queries: list[str],
    quantidade: int,
    limite_diario: int,
    saldo_restante: int,
    chaves_existentes: set[str] | None = None,
    max_paginas_por_query: int = 3,
    label_entidade: str = "empresa(s)",
) -> tuple[list[dict], str | None, int]:
    """
    Executa busca Places com validação de API key, quota e quantidade.

    Retorna (linhas, mensagem_erro_ou_None, quantidade_requisições_http).
    """
    key = places_api_key()
    if not key:
        return [], (
            "Configure GOOGLE_PLACES_API_KEY no arquivo .env "
            "(Google Cloud, Places API ativa)."
        ), 0

    if saldo_restante < 1:
        return [], (
            f"Limite diário de {limite_diario} {label_entidade} atingido. "
            "Tente amanhã."
        ), 0

    try:
        q = int(quantidade)
    except (TypeError, ValueError):
        return [], "Quantidade inválida.", 0
    q = max(1, min(q, 50, saldo_restante))

    chaves = set(chaves_existentes) if chaves_existentes is not None else set()

    try:
        rows, nreq = buscar_multiplas_queries_novas(
            key, queries, q, chaves, max_paginas_por_query=max_paginas_por_query,
        )
    except PlacesApiError as e:
        return [], str(e), 0

    return rows, None, nreq
