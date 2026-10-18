# -*- coding: utf-8 -*-
"""Cota diária da busca Places em Fornecedores (arquivo separado de Clientes)."""

from empresa_busca.quota import DailyQuota

_fornecedor_quota = DailyQuota("fornecedor_places_quota.json")

consumo_hoje = _fornecedor_quota.consumo_hoje
saldo_restante = _fornecedor_quota.saldo_restante
registrar_consumo = _fornecedor_quota.registrar_consumo
