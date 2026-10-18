# -*- coding: utf-8 -*-
"""Modos novo/editar e reset do formulario de transportadoras."""

from tkinter import messagebox

from ui.components import mostrar_form_sem_encolher_lista, ocultar_form_restaurando_lista
from utils import clear_entries


class TransportadorasWorkflowMixin:
    def _transp_mostrar_form(self):
        mostrar_form_sem_encolher_lista(
            self.transp_form_container,
            lista_frame=getattr(self, "transp_lista_frame", None),
            page=getattr(self, "_transportadoras_page", None),
            pady=(0, 10),
        )

    def _transp_ocultar_form(self):
        if hasattr(self, "transp_form_container"):
            ocultar_form_restaurando_lista(
                self.transp_form_container,
                lista_frame=getattr(self, "transp_lista_frame", None),
                page=getattr(self, "_transportadoras_page", None),
            )

    def _transp_reset_form(self):
        clear_entries(
            self.transp_nome_entry,
            self.transp_cnpj_entry,
            self.transp_email_entry,
            self.transp_tel_entry,
            self.transp_whatsapp_entry,
            self.transp_endereco_entry,
        )
        if hasattr(self, "transp_status_label"):
            self.transp_status_label.configure(text="Nova transportadora")

    def _transp_encerrar_formulario(self):
        self.transp_mode = "novo"
        self.transp_editing_id = None
        self._transp_reset_form()
        self._transp_ocultar_form()

    def _transp_modo_novo(self):
        self._transp_encerrar_formulario()
        self._transp_mostrar_form()

    def _transp_modo_editar(self):
        sel = self.transp_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Aviso",
                "Selecione uma transportadora para editar.",
            )
            return
        try:
            tid = int(sel[0])
        except (TypeError, ValueError):
            return
        row = self.db.obter_transportadora(tid)
        if not row:
            return

        self.transp_mode = "editar"
        self.transp_editing_id = tid
        self._transp_reset_form()
        self.transp_nome_entry.insert(0, row.get("nome", "") or "")
        self.transp_cnpj_entry.insert(0, row.get("cnpj", "") or "")
        self.transp_email_entry.insert(0, row.get("email", "") or "")
        self.transp_tel_entry.insert(0, row.get("telefone", "") or "")
        self.transp_whatsapp_entry.insert(0, row.get("whatsapp", "") or "")
        self.transp_endereco_entry.insert(0, row.get("endereco", "") or "")
        if hasattr(self, "transp_status_label"):
            self.transp_status_label.configure(
                text=f"Editando transportadora (ID {tid}) - Salvar para gravar",
            )
        self._transp_mostrar_form()

    def _transp_cancelar(self):
        self._transp_encerrar_formulario()
