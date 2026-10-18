# -*- coding: utf-8 -*-
"""Constantes da tela de cadastro de fornecedores."""

# Grade da aba Busca por produto (Places + termo pesquisado)
COLUNAS_FORN_PLACES_BUSCA = [
    ("produto", "Produto buscado", 160, "w"),
    ("nome", "Nome", 180, "w"),
    ("telefone", "Telefone", 100, "center"),
    ("site", "Site", 140, "w"),
    ("endereco", "Endereço", 200, "w"),
    ("cidade", "Cidade", 100, "w"),
]

# Valor especial no combobox de histórico (id lógico 0 = todas as únicas)
FORN_PLACES_BUSCA_HISTORICO_TODAS = (
    "(Todos os fornecedores encontrados — únicos)"
)

COLUNAS_FORNECEDORES = [
    ("id", "ID", 50, "center"),
    ("nome", "Nome", 250, "w"),
    ("telefone", "Telefone", 130, "center"),
    ("whatsapp", "WhatsApp", 130, "center"),
    ("email", "E-mail", 190, "w"),
    ("obs", "Obs.", 45, "center"),
]

COLUNAS_PRODUTOS = [
    ("n", "Nº", 40, "center"),
    ("descricao", "Descrição", 520, "w"),
]
