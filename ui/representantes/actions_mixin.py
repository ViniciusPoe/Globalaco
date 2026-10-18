# -*- coding: utf-8 -*-
"""Observacoes de representantes."""

import logging
from tkinter import messagebox

log = logging.getLogger(__name__)

from ui.components import obter_selecionado_tree
from ui.observacoes_dialog import abrir_dialog_observacoes


class RepresentantesActionsMixin:
    def _rep_observacoes(self):
        rid = obter_selecionado_tree(self.rep_tree)
        if not rid:
            messagebox.showwarning(
                "Aviso",
                "Selecione um representante para abrir as observacoes.",
            )
            return

        try:
            row = self.db.obter_fornecedor_por_id(rid)
        except Exception as e:
            log.error("Falha ao obter representante: %s", e)
            messagebox.showerror("Erro", f"Falha ao obter representante:\n{e}")
            return
        if not row:
            return

        nome = row.get("nome", "") or "Representante"

        abrir_dialog_observacoes(
            parent=self._representantes_page,
            entity_id=rid,
            entity_label=f"Representante: {nome}",
            entity_detail=None,
            db_listar_fn=self.db.listar_observacoes_fornecedor,
            db_adicionar_fn=self.db.adicionar_observacao_fornecedor,
            db_remover_fn=self.db.remover_observacao_fornecedor,
            filtro_callback=self._abrir_filtro_grid,
            db=self.db,
            entidade_tipo="fornecedor",
            entity_name=nome,
        )
