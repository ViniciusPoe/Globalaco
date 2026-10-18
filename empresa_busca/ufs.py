# -*- coding: utf-8 -*-
"""UFs do Brasil para filtro geográfico na busca Places (texto da consulta)."""

from __future__ import annotations

# Ordem alfabética por sigla (27 unidades federativas)
UFS_BRASIL: tuple[tuple[str, str], ...] = (
    ("AC", "Acre"),
    ("AL", "Alagoas"),
    ("AP", "Amapá"),
    ("AM", "Amazonas"),
    ("BA", "Bahia"),
    ("CE", "Ceará"),
    ("DF", "Distrito Federal"),
    ("ES", "Espírito Santo"),
    ("GO", "Goiás"),
    ("MA", "Maranhão"),
    ("MT", "Mato Grosso"),
    ("MS", "Mato Grosso do Sul"),
    ("MG", "Minas Gerais"),
    ("PA", "Pará"),
    ("PB", "Paraíba"),
    ("PR", "Paraná"),
    ("PE", "Pernambuco"),
    ("PI", "Piauí"),
    ("RJ", "Rio de Janeiro"),
    ("RN", "Rio Grande do Norte"),
    ("RS", "Rio Grande do Sul"),
    ("RO", "Rondônia"),
    ("RR", "Roraima"),
    ("SC", "Santa Catarina"),
    ("SP", "São Paulo"),
    ("SE", "Sergipe"),
    ("TO", "Tocantins"),
)

NOME_POR_UF: dict[str, str] = {sig: nome for sig, nome in UFS_BRASIL}

LABELS_UF_COMBO: list[str] = [f"{sig} — {nome}" for sig, nome in UFS_BRASIL]


def label_padrao_uf() -> str:
    """São Paulo como padrão ao ativar o filtro."""
    return f"SP — {NOME_POR_UF['SP']}"


def sigla_de_label_combo(label: str) -> str | None:
    """Extrai a sigla a partir do texto do combobox (`MG — Minas Gerais`)."""
    if not label or "—" not in label:
        return None
    sig = label.split("—", 1)[0].strip().upper()
    return sig if len(sig) == 2 and sig in NOME_POR_UF else None


def montar_texto_busca_places(
    termo_usuario: str,
    uf_sigla: str | None,
    cidade: str | None = None,
) -> str:
    """
    Monta o textQuery enviado ao Google Places.
    Sem UF: só o termo (país já restringido via regionCode=BR na API).
    Com UF + cidade: ``"termo cidade UF"`` — maximiza resultados únicos.
    Com UF sem cidade: ``"termo estado Brasil"`` (fallback antigo).
    """
    t = (termo_usuario or "").strip()
    if not uf_sigla:
        return t
    u = uf_sigla.strip().upper()
    if cidade:
        return f"{t} {cidade} {u}"
    nome = NOME_POR_UF.get(u, u)
    return f"{t} {nome} Brasil"


def gerar_queries_por_cidade(
    termo_usuario: str,
    uf_sigla: str,
) -> list[str]:
    """
    Gera uma lista de queries — uma por cidade principal do UF.
    Se o UF não tiver cidades cadastradas, retorna a query genérica.
    """
    from empresa_busca.cidades import CIDADES_POR_UF

    u = uf_sigla.strip().upper()
    cidades = CIDADES_POR_UF.get(u, ())
    if not cidades:
        return [montar_texto_busca_places(termo_usuario, uf_sigla)]
    return [
        montar_texto_busca_places(termo_usuario, uf_sigla, cidade=c)
        for c in cidades
    ]
