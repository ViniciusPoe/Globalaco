# -*- coding: utf-8 -*-
"""Modos novo/editar e reset do formulário de clientes."""

from tkinter import messagebox

from ui.components import mostrar_form_sem_encolher_lista, ocultar_form_restaurando_lista
from utils import clear_entries


class ClientesWorkflowMixin:
    def _cli_mostrar_form(self):
        mostrar_form_sem_encolher_lista(
            self.cli_form_container,
            lista_frame=getattr(self, "cli_lista_frame", None),
            page=getattr(self, "_clientes_page", None),
            pady=(0, 10),
        )

    def _cli_ocultar_form(self):
        if hasattr(self, "cli_form_container"):
            ocultar_form_restaurando_lista(
                self.cli_form_container,
                lista_frame=getattr(self, "cli_lista_frame", None),
                page=getattr(self, "_clientes_page", None),
            )

    def _cli_encerrar_formulario(self):
        self.cli_mode = "novo"
        self.cli_editing_id = None
        self._cli_reset_form()
        self._cli_ocultar_form()

    def _cli_reset_form(self):
        clear_entries(
            self.cli_empresa_entry,
            self.cli_cnpj_entry,
            self.cli_tel_entry,
            self.cli_whatsapp_entry,
            self.cli_email_entry,
            self.cli_contato_entry,
            self.cli_cidade_entry,
        )
        if hasattr(self, "cli_status_label"):
            self.cli_status_label.configure(text="Novo cliente")

    def _cli_modo_novo(self):
        self._cli_encerrar_formulario()
        self._cli_mostrar_form()

    def _cli_modo_editar(self):
        sel = self.cli_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Aviso",
                "Selecione um cliente para editar.",
            )
            return
        try:
            cid = int(sel[0])
        except (TypeError, ValueError):
            return
        row = self.db.obter_cliente(cid)
        if not row:
            return

        self.cli_mode = "editar"
        self.cli_editing_id = cid
        self._cli_reset_form()
        self.cli_empresa_entry.insert(0, row.get("nome_empresa", "") or "")
        self.cli_cnpj_entry.insert(0, row.get("cnpj_cpf", "") or "")
        self.cli_tel_entry.insert(0, row.get("telefone", "") or "")
        self.cli_whatsapp_entry.insert(0, row.get("whatsapp", "") or "")
        self.cli_email_entry.insert(0, row.get("email", "") or "")
        self.cli_contato_entry.insert(0, row.get("contato", "") or "")
        self.cli_cidade_entry.insert(0, row.get("cidade", "") or "")
        if hasattr(self, "cli_status_label"):
            self.cli_status_label.configure(
                text=f"Editando cliente (ID {cid}) — Salvar para gravar",
            )
        self._cli_mostrar_form()

    def _cli_cancelar(self):
        self._cli_encerrar_formulario()
