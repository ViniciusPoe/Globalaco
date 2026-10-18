# -*- coding: utf-8 -*-
"""Preenchimento da planilha de cotacao (.xls)."""

from export.excel_fill.custom import (
    _customizar_acos_iguatemi,
    _customizar_ganges,
    _customizar_global_aco,
    _customizar_total_tubos,
    _customizar_unitubos_prime,
)
from export.excel_fill.fields import (
    _escrever_condicoes_pos_itens,
    _escrever_condicoes_pre_itens,
    _escrever_dados_cliente,
    _escrever_data,
    _escrever_numero_cotacao,
)
from export.excel_fill.items import _escrever_itens, _preparar_area_itens
from export.excel_fill.logo import _inserir_logo
from export.excel_fill.totals_borders import (
    _aplicar_borda_direita,
    _corrigir_bordas_merges,
    _escrever_totais,
)
from export.excel_fill.vendor import _preencher_dados_vendedor

__all__ = [
    "_aplicar_borda_direita",
    "_corrigir_bordas_merges",
    "_customizar_acos_iguatemi",
    "_customizar_ganges",
    "_customizar_global_aco",
    "_customizar_total_tubos",
    "_customizar_unitubos_prime",
    "_escrever_condicoes_pos_itens",
    "_escrever_condicoes_pre_itens",
    "_escrever_dados_cliente",
    "_escrever_data",
    "_escrever_itens",
    "_escrever_numero_cotacao",
    "_escrever_totais",
    "_inserir_logo",
    "_preparar_area_itens",
    "_preencher_dados_vendedor",
]
