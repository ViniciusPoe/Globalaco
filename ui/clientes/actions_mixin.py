# -*- coding: utf-8 -*-
"""Observacoes do cliente (janela separada)."""

import logging
from tkinter import messagebox

log = logging.getLogger(__name__)

from ui.components import obter_selecionado_tree
from ui.observacoes_dialog import abrir_dialog_observacoes


class ClientesActionsMixin:
    def _cli_observacoes(self):
        cid = obter_selecionado_tree(self.cli_tree)
        if not cid:
            messagebox.showwarning(
                "Aviso",
                "Selecione um cliente para abrir as observacoes.",
            )
            return

        try:
            row = self.db.obter_cliente(cid)
        except Exception as e:
            log.error("Falha ao obter cliente: %s", e)
            messagebox.showerror("Erro", f"Falha ao obter cliente:\n{e}")
            return
        if not row:
            return

        empresa = row.get("nome_empresa", "") or "Cliente"
        doc = (row.get("cnpj_cpf") or "").strip()

        abrir_dialog_observacoes(
            parent=self._clientes_page,
            entity_id=cid,
            entity_label=f"Cliente: {empresa}",
            entity_detail=f"CNPJ / CPF: {doc}" if doc else None,
            db_listar_fn=self.db.listar_observacoes_cliente,
            db_adicionar_fn=self.db.adicionar_observacao_cliente,
            db_remover_fn=self.db.remover_observacao_cliente,
            filtro_callback=self._abrir_filtro_grid,
            db=self.db,
            entidade_tipo="cliente",
            entity_name=empresa,
        )
