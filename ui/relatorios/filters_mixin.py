# -*- coding: utf-8 -*-
"""Filtros de data, vendedor, planilha e cliente."""

from datetime import datetime, timedelta

from utils import clear_entries


class RelatoriosFiltersMixin:
    def _rel_periodo_mensal_atual(self):
        hoje = datetime.now()
        inicio = hoje.replace(day=1)
        self._rel_data_ini.set_date(inicio)
        self._rel_data_fim.set_date(hoje)

    def _rel_periodo_rapido(self, dias):
        hoje = datetime.now()
        if dias == 0:
            self._rel_data_ini.set_date(hoje)
            self._rel_data_fim.set_date(hoje)
        else:
            inicio = hoje - timedelta(days=dias)
            self._rel_data_ini.set_date(inicio)
            self._rel_data_fim.set_date(hoje)

    def _rel_limpar_filtros(self):
        clear_entries(self._rel_cliente)
        self._rel_periodo_mensal_atual()
        self._rel_vendedor.set("Todos")
        self._rel_planilha.set("Todas")
        if hasattr(self, "_rel_agrupamento"):
            self._rel_agrupamento.set("Mensal")

    def _rel_parse_data(self, widget):
        txt = widget.get().strip()
        if not txt:
            return None
        try:
            dt = datetime.strptime(txt, "%d/%m/%Y")
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            return None

    def _rel_coletar_filtros(self):
        data_ini = self._rel_parse_data(self._rel_data_ini)
        data_fim = self._rel_parse_data(self._rel_data_fim)
        vendedor = self._rel_vendedor.get()
        if vendedor == "Todos":
            vendedor = None
        planilha = self._rel_planilha.get()
        if planilha == "Todas":
            planilha = None
        cliente = self._rel_cliente.get().strip() or None
        agrupamento = "mensal"
        if hasattr(self, "_rel_agrupamento"):
            agrupamento = (self._rel_agrupamento.get() or "Mensal").strip().lower()
        return data_ini, data_fim, vendedor, planilha, cliente, agrupamento
