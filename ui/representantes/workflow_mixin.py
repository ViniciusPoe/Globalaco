# -*- coding: utf-8 -*-
"""Modos novo/editar do cadastro de representantes."""

from tkinter import messagebox

from ui.components import mostrar_form_sem_encolher_lista, ocultar_form_restaurando_lista
from utils import clear_entries


class RepresentantesWorkflowMixin:
    def _rep_mostrar_form(self):
        mostrar_form_sem_encolher_lista(
            self.rep_form_container,
            lista_frame=getattr(self, "rep_lista_frame", None),
            page=getattr(self, "_representantes_page", None),
            pady=(0, 10),
        )

    def _rep_ocultar_form(self):
        if hasattr(self, "rep_form_container"):
            ocultar_form_restaurando_lista(
                self.rep_form_container,
                lista_frame=getattr(self, "rep_lista_frame", None),
                page=getattr(self, "_representantes_page", None),
            )

    def _rep_encerrar_formulario(self):
        self.rep_mode = "novo"
        self.rep_editing_id = None
        self._rep_reset_form()
        self._rep_ocultar_form()

    def _rep_reset_form(self):
        clear_entries(self.rep_nome_entry, self.rep_tel_entry, self.rep_email_entry, self.rep_whatsapp_entry)
        if hasattr(self, "rep_status_label"):
            self.rep_status_label.configure(text="Novo representante")

    def _rep_modo_novo(self):
        self._rep_encerrar_formulario()
        self._rep_mostrar_form()

    def _rep_modo_editar(self):
        sel = self.rep_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Aviso",
                "Selecione um representante para editar.",
            )
            return
        try:
            rid = int(sel[0])
        except (TypeError, ValueError):
            return
        row = self.db.obter_fornecedor_por_id(rid)
        if not row:
            return

        self.rep_mode = "editar"
        self.rep_editing_id = rid
        self._rep_reset_form()
        self.rep_nome_entry.insert(0, row.get("nome", "") or "")
        self.rep_tel_entry.insert(0, row.get("telefone", "") or "")
        self.rep_email_entry.insert(0, row.get("email", "") or "")
        self.rep_whatsapp_entry.insert(0, row.get("whatsapp", "") or "")
        if hasattr(self, "rep_status_label"):
            self.rep_status_label.configure(
                text=f"Editando representante (ID {rid}) — Salvar para gravar",
            )
        self._rep_mostrar_form()

    def _rep_cancelar(self):
        self._rep_encerrar_formulario()
