# -*- coding: utf-8 -*-
"""Utilitários de ambiente para integrações de busca."""

import os

from env_config import load_project_dotenv


load_project_dotenv()


def places_api_key() -> str:
    return (os.environ.get("GOOGLE_PLACES_API_KEY") or "").strip()


def limite_diario_padrao() -> int:
    raw = os.environ.get("EMPRESA_BUSCA_LIMITE_DIARIO", "50")
    try:
        n = int(raw)
    except ValueError:
        return 50
    return max(1, min(n, 500))


def max_paginas_text_search_por_busca() -> int:
    """
    Máximo de requisições HTTP (páginas) por clique em Buscar.
    Cada página traz até 20 lugares; aumente se pedir muitas empresas novas
    e a API devolver várias já cadastradas.
    """
    raw = os.environ.get("EMPRESA_BUSCA_MAX_PAGINAS_POR_BUSCA", "10")
    try:
        n = int(raw)
    except ValueError:
        return 10
    return max(1, min(n, 30))


def fornecedor_places_limite_diario() -> int:
    raw = os.environ.get("FORNECEDOR_PLACES_LIMITE_DIARIO", "50")
    try:
        n = int(raw)
    except ValueError:
        return 50
    return max(1, min(n, 500))
