# -*- coding: utf-8 -*-
"""Modos novo/editar do cadastro de fornecedores (card)."""

from tkinter import messagebox

from ui.components import mostrar_form_sem_encolher_lista, ocultar_form_restaurando_lista
from utils import clear_entries


class CadastroFornecedoresWorkflowMixin:
    def _cad_forn_mostrar_form(self):
        mostrar_form_sem_encolher_lista(
            self.cad_forn_form_container,
            lista_frame=getattr(self, "cad_forn_lista_frame", None),
            page=getattr(self, "_cadastro_fornecedores_page", None),
            pady=(0, 10),
        )

    def _cad_forn_ocultar_form(self):
        if hasattr(self, "cad_forn_form_container"):
            ocultar_form_restaurando_lista(
                self.cad_forn_form_container,
                lista_frame=getattr(self, "cad_forn_lista_frame", None),
                page=getattr(self, "_cadastro_fornecedores_page", None),
            )

    def _cad_forn_encerrar_formulario(self):
        self.cad_forn_mode = "novo"
        self.cad_forn_editing_id = None
        self._cad_forn_reset_form()
        self._cad_forn_ocultar_form()

    def _cad_forn_reset_form(self):
        clear_entries(self.cad_forn_nome_entry, self.cad_forn_tel_entry, self.cad_forn_email_entry, self.cad_forn_whatsapp_entry)
        if hasattr(self, "cad_forn_status_label"):
            self.cad_forn_status_label.configure(text="Novo fornecedor")

    def _cad_forn_modo_novo(self):
        self._cad_forn_encerrar_formulario()
        self._cad_forn_mostrar_form()

    def _cad_forn_modo_editar(self):
        sel = self.cad_forn_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Aviso",
                "Selecione um fornecedor para editar.",
            )
            return
        try:
            fid = int(sel[0])
        except (TypeError, ValueError):
            return
        row = self.db.obter_cadastro_fornecedor(fid)
        if not row:
            return

        self.cad_forn_mode = "editar"
        self.cad_forn_editing_id = fid
        self._cad_forn_reset_form()
        self.cad_forn_nome_entry.insert(0, row.get("nome", "") or "")
        self.cad_forn_tel_entry.insert(0, row.get("telefone", "") or "")
        self.cad_forn_email_entry.insert(0, row.get("email", "") or "")
        self.cad_forn_whatsapp_entry.insert(0, row.get("whatsapp", "") or "")
        if hasattr(self, "cad_forn_status_label"):
            self.cad_forn_status_label.configure(
                text=f"Editando fornecedor (ID {fid}) — Salvar para gravar",
            )
        self._cad_forn_mostrar_form()

    def _cad_forn_cancelar(self):
        self._cad_forn_encerrar_formulario()
