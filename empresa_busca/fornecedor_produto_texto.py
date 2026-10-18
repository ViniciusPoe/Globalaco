# -*- coding: utf-8 -*-
"""Monta o textQuery da Places API para \"quem fornece este produto\"."""

from __future__ import annotations

from empresa_busca.ufs import NOME_POR_UF


def montar_texto_busca_fornecedor_produto(
    produto: str,
    uf_sigla: str | None,
    cidade: str | None = None,
) -> str:
    """
    Enfatiza fornecimento/distribuição do produto (PT-BR para resultados no Brasil).
    Com cidade: query mais específica para maximizar resultados únicos.
    """
    p = (produto or "").strip()
    if not p:
        return ""
    nucleo = (
        f"fornecedor distribuidor atacadista {p} materiais construção tubos aço"
    )
    if not uf_sigla:
        if cidade:
            return f"{nucleo} {cidade} Brasil"
        return f"{nucleo} Brasil"
    u = uf_sigla.strip().upper()
    if cidade:
        return f"{nucleo} {cidade} {u}"
    nome_uf = NOME_POR_UF.get(u, u)
    return f"{nucleo} {nome_uf} Brasil"


def gerar_queries_fornecedor_por_cidade(
    produto: str,
    uf_sigla: str | None = None,
) -> list[str]:
    """
    Gera uma lista de queries de fornecedor — uma por cidade.

    Com UF: itera pelas cidades principais do estado.
    Sem UF: itera pelas maiores cidades do Brasil inteiro.
    """
    from empresa_busca.cidades import CIDADES_POR_UF, CIDADES_PRINCIPAIS_BRASIL

    if uf_sigla:
        u = uf_sigla.strip().upper()
        cidades = CIDADES_POR_UF.get(u, ())
        if not cidades:
            return [montar_texto_busca_fornecedor_produto(produto, uf_sigla)]
        return [
            montar_texto_busca_fornecedor_produto(produto, uf_sigla, cidade=c)
            for c in cidades
        ]
    # Sem UF: percorre as maiores cidades do Brasil
    p = (produto or "").strip()
    if not p:
        return []
    nucleo = (
        f"fornecedor distribuidor atacadista {p} materiais construção tubos aço"
    )
    return [f"{nucleo} {cidade}" for cidade in CIDADES_PRINCIPAIS_BRASIL]
