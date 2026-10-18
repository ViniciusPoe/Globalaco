# -*- coding: utf-8 -*-
"""Busca Places focada em fornecedores por produto (cadastro separado de clientes)."""

from __future__ import annotations

from empresa_busca._places_search import executar_busca_places
from empresa_busca.env_util import fornecedor_places_limite_diario
from empresa_busca.fornecedor_places_quota import saldo_restante
from empresa_busca.fornecedor_produto_texto import gerar_queries_fornecedor_por_cidade


def estado_cota_fornecedor_places() -> tuple[int, int, int]:
    """(usado_hoje, restante, limite_configurado)."""
    limite = fornecedor_places_limite_diario()
    from empresa_busca.fornecedor_places_quota import consumo_hoje
    _, usado = consumo_hoje()
    return usado, saldo_restante(limite), limite


def buscar_fornecedores_por_produto_places(
    produto: str,
    quantidade: int,
    uf_sigla: str | None = None,
    chaves_existentes: set[str] | None = None,
) -> tuple[list[dict], str | None, int]:
    """
    Retorna (linhas novas, erro_ou_None, requisições HTTP).

    Sempre subdivide por cidade para maximizar resultados únicos.
    """
    queries = gerar_queries_fornecedor_por_cidade(produto, uf_sigla)
    if not queries:
        return [], "Informe o produto a buscar.", 0

    limite = fornecedor_places_limite_diario()
    return executar_busca_places(
        queries, quantidade, limite, saldo_restante(limite),
        chaves_existentes, max_paginas_por_query=2,
        label_entidade="fornecedor(es) novo(s)",
    )
