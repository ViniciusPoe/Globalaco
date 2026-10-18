# -*- coding: utf-8 -*-
"""Orquestra cota local + Google Places (busca de clientes/empresas)."""

from __future__ import annotations

from empresa_busca._places_search import executar_busca_places
from empresa_busca.env_util import (
    limite_diario_padrao,
    max_paginas_text_search_por_busca,
)
from empresa_busca.google_places import buscar_texto_novas_para_cadastro, PlacesApiError
from empresa_busca.env_util import places_api_key
from empresa_busca.quota import saldo_restante
from empresa_busca.ufs import gerar_queries_por_cidade, montar_texto_busca_places


def estado_cota_diaria() -> tuple[int, int, int]:
    """Retorna (usado_hoje, restante, limite_configurado)."""
    limite = limite_diario_padrao()
    from empresa_busca.quota import consumo_hoje
    _, usado = consumo_hoje()
    return usado, saldo_restante(limite), limite


def buscar_empresas(
    termo: str,
    quantidade: int,
    uf_sigla: str | None = None,
    chaves_existentes: set[str] | None = None,
) -> tuple[list[dict], str | None, int]:
    """
    Busca empresas **novas** (fora de ``chaves_existentes``), paginando a API
    até atingir ``quantidade`` ou esgotar páginas / resultados.

    Retorna (linhas, mensagem_erro_ou_None, quantidade_requisições_http).
    """
    limite = limite_diario_padrao()

    if uf_sigla:
        queries = gerar_queries_por_cidade(termo, uf_sigla)
        return executar_busca_places(
            queries, quantidade, limite, saldo_restante(limite),
            chaves_existentes, max_paginas_por_query=3,
            label_entidade="empresa(s)",
        )

    # Sem UF: busca única (comportamento original)
    key = places_api_key()
    if not key:
        return [], (
            "Configure GOOGLE_PLACES_API_KEY no arquivo .env "
            "(Google Cloud, Places API ativa)."
        ), 0

    restante = saldo_restante(limite)
    if restante < 1:
        return [], f"Limite diário de {limite} empresa(s) atingido. Tente amanhã.", 0

    try:
        q = max(1, min(int(quantidade), 50, restante))
    except (TypeError, ValueError):
        return [], "Quantidade inválida.", 0

    chaves = set(chaves_existentes) if chaves_existentes is not None else set()
    texto_places = montar_texto_busca_places(termo, uf_sigla)
    max_pag = max_paginas_text_search_por_busca()

    try:
        rows, nreq = buscar_texto_novas_para_cadastro(
            key, texto_places, q, chaves, max_paginas=max_pag,
        )
    except PlacesApiError as e:
        return [], str(e), 0

    return rows, None, nreq
