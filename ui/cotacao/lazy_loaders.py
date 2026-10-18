# -*- coding: utf-8 -*-
"""Imports tardios (startup mais leve)."""


def lazy_cnpj():
    from cnpj_api import buscar_cnpj, formatar_cnpj, validar_cnpj

    return buscar_cnpj, formatar_cnpj, validar_cnpj


def lazy_export():
    from export import exportar_cotacao, enviar_email

    return exportar_cotacao, enviar_email
