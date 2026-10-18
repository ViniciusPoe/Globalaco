# -*- coding: utf-8 -*-
"""Constantes da tela de cadastro de clientes."""

COLUNAS_CLIENTES = [
    ("id", "ID", 50, "center"),
    ("nome_empresa", "Nome da empresa", 170, "w"),
    ("cidade", "Cidade", 90, "w"),
    ("cnpj_cpf", "CNPJ / CPF", 120, "center"),
    ("telefone", "Telefone", 110, "center"),
    ("whatsapp", "WhatsApp", 110, "center"),
    ("email", "E-mail", 150, "w"),
    ("contato", "Contato", 110, "w"),
    ("obs", "Obs.", 45, "center"),
    ("ult_email", "Ult. Email", 85, "center"),
    ("ult_whatsapp", "Ult. WhatsApp", 95, "center"),
]

COLUNAS_OBS_CLIENTE = [
    ("id", "ID", 40, "center"),
    ("data_hora", "Data / Hora", 150, "center"),
    ("texto", "Observação", 520, "w"),
]

COLUNAS_BUSCA_EMPRESAS = [
    ("nome", "Nome", 200, "w"),
    ("telefone", "Telefone", 100, "center"),
    ("site", "Site", 160, "w"),
    ("endereco", "Endereço", 220, "w"),
    ("cidade", "Cidade", 120, "w"),
]

# Valor especial no combobox de histórico (id lógico 0 = todas as únicas)
BUSCA_HISTORICO_TODAS_LABEL = "(Todas as empresas já encontradas — únicas)"
