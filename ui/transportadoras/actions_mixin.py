# -*- coding: utf-8 -*-
"""Observacoes de transportadoras."""

import logging
from tkinter import messagebox

log = logging.getLogger(__name__)

from ui.components import obter_selecionado_tree
from ui.observacoes_dialog import abrir_dialog_observacoes


class TransportadorasActionsMixin:
    def _transp_observacoes(self):
        tid = obter_selecionado_tree(self.transp_tree)
        if not tid:
            messagebox.showwarning(
                "Aviso",
                "Selecione uma transportadora para abrir as observacoes.",
            )
            return

        try:
            row = self.db.obter_transportadora(tid)
        except Exception as e:
            log.error("Falha ao obter transportadora: %s", e)
            messagebox.showerror("Erro", f"Falha ao obter transportadora:\n{e}")
            return
        if not row:
            return

        nome = row.get("nome", "") or "Transportadora"

        abrir_dialog_observacoes(
            parent=self._transportadoras_page,
            entity_id=tid,
            entity_label=f"Transportadora: {nome}",
            entity_detail=None,
            db_listar_fn=self.db.listar_observacoes_transportadora,
            db_adicionar_fn=self.db.adicionar_observacao_transportadora,
            db_remover_fn=self.db.remover_observacao_transportadora,
            filtro_callback=self._abrir_filtro_grid,
            db=self.db,
            entidade_tipo="transportadora",
            entity_name=nome,
        )
