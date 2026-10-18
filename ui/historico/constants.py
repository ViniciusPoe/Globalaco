# -*- coding: utf-8 -*-
"""Constantes da tela de histórico."""

COLUNAS_HIST = [
    ("id", "ID", 50, "center"),
    ("numero", "Número", 80, "center"),
    ("data", "Data", 100, "center"),
    ("cliente", "Cliente", 200, "w"),
    ("cnpj", "CNPJ", 130, "center"),
    ("vendedor", "Vendedor", 110, "center"),
    ("planilha", "Planilha", 110, "center"),
    ("obs", "Obs.", 50, "center"),
    ("status", "Status", 100, "center"),
]

COLUNAS_DETALHES = [
    ("item", "#", 40, "center"),
    ("qtd", "Qtd", 70, "center"),
    ("unidade", "Unid", 60, "center"),
    ("descricao", "Descrição", 360, "w"),
    ("preco_unit", "Preço Unit.", 120, "center"),
    ("preco_total", "Preço Total", 120, "center"),
]

COLUNAS_OBS = [
    ("id", "ID", 40, "center"),
    ("data_hora", "Data / Hora", 150, "center"),
    ("texto", "Observação", 650, "w"),
]
