# -*- coding: utf-8 -*-
"""Observacoes do cadastro de fornecedores."""

import logging
from tkinter import messagebox

log = logging.getLogger(__name__)

from ui.components import obter_selecionado_tree
from ui.observacoes_dialog import abrir_dialog_observacoes


class CadastroFornecedoresActionsMixin:
    def _cad_forn_observacoes(self):
        fid = obter_selecionado_tree(self.cad_forn_tree)
        if not fid:
            messagebox.showwarning(
                "Aviso",
                "Selecione um fornecedor para abrir as observacoes.",
            )
            return

        try:
            row = self.db.obter_cadastro_fornecedor(fid)
        except Exception as e:
            log.error("Falha ao obter fornecedor: %s", e)
            messagebox.showerror("Erro", f"Falha ao obter fornecedor:\n{e}")
            return
        if not row:
            return

        nome = row.get("nome", "") or "Fornecedor"

        abrir_dialog_observacoes(
            parent=self._cadastro_fornecedores_page,
            entity_id=fid,
            entity_label=f"Fornecedor: {nome}",
            entity_detail=None,
            db_listar_fn=self.db.listar_observacoes_cadastro_fornecedor,
            db_adicionar_fn=self.db.adicionar_observacao_cadastro_fornecedor,
            db_remover_fn=self.db.remover_observacao_cadastro_fornecedor,
            filtro_callback=self._abrir_filtro_grid,
            db=self.db,
            entidade_tipo="cadastro_fornecedor",
            entity_name=nome,
        )
