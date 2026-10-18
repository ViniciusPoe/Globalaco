# -*- coding: utf-8 -*-
"""Formulário oculto até Novo/Editar (vendedores e modelos de planilha)."""

from tkinter import messagebox

from ui.components import mostrar_form_sem_encolher_lista, ocultar_form_restaurando_lista
from utils import clear_entries


class VendedoresPlanilhasWorkflowMixin:
    # ── Vendedores ──────────────────────────────────────────────────────

    def _vp_vend_mostrar_form(self):
        mostrar_form_sem_encolher_lista(
            self._vp_vend_form_container,
            lista_frame=getattr(self, "_vp_vend_lista_frame", None),
            page=getattr(self, "_vendedores_planilhas_page", None),
            pady=(0, 10),
            padx=0,
        )

    def _vp_vend_ocultar_form(self):
        if hasattr(self, "_vp_vend_form_container"):
            ocultar_form_restaurando_lista(
                self._vp_vend_form_container,
                lista_frame=getattr(self, "_vp_vend_lista_frame", None),
                page=getattr(self, "_vendedores_planilhas_page", None),
            )

    def _vp_vend_encerrar_formulario(self):
        self._vp_vend_mode = "novo"
        self._vp_vend_editing_id = None
        self._vp_vend_reset_form()
        self._vp_vend_ocultar_form()

    def _vp_vend_reset_form(self):
        clear_entries(
            self._vp_vend_nome,
            self._vp_vend_tel,
            self._vp_vend_email,
            self._vp_vend_wa,
            self._vp_vend_smtp_senha,
        )
        if hasattr(self, "_vp_vend_status_label"):
            self._vp_vend_status_label.configure(text="Novo vendedor")

    def _vp_vend_modo_novo(self):
        self._vp_vend_encerrar_formulario()
        self._vp_vend_mostrar_form()

    def _vp_vend_modo_editar(self):
        sel = self._vp_vend_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Aviso",
                "Selecione um vendedor para editar.",
            )
            return
        try:
            vid = int(sel[0])
        except (TypeError, ValueError):
            return
        row = self.db.obter_vendedor_por_id(vid)
        if not row:
            return

        self._vp_vend_mode = "editar"
        self._vp_vend_editing_id = vid
        self._vp_vend_reset_form()
        self._vp_vend_nome.insert(0, row.get("nome", "") or "")
        self._vp_vend_tel.insert(0, row.get("telefone_exibicao", "") or "")
        self._vp_vend_email.insert(0, row.get("email", "") or "")
        self._vp_vend_wa.insert(0, row.get("whatsapp", "") or "")
        # Não exibe a senha real — apenas indica se já existe uma configurada
        if row.get("smtp_senha"):
            self._vp_vend_smtp_senha.configure(
                placeholder_text="Senha configurada (deixe vazio para manter)",
            )
        else:
            self._vp_vend_smtp_senha.configure(
                placeholder_text="Senha de app Gmail (16 caracteres)",
            )
        if hasattr(self, "_vp_vend_status_label"):
            self._vp_vend_status_label.configure(
                text=f"Editando vendedor (ID {vid}) — Salvar para gravar",
            )
        self._vp_vend_mostrar_form()

    def _vp_vend_cancelar(self):
        self._vp_vend_encerrar_formulario()

    # ── Planilhas ───────────────────────────────────────────────────────

    def _vp_pl_mostrar_form(self):
        mostrar_form_sem_encolher_lista(
            self._vp_pl_form_container,
            lista_frame=getattr(self, "_vp_pl_lista_frame", None),
            page=getattr(self, "_vendedores_planilhas_page", None),
            pady=(0, 10),
            padx=0,
        )

    def _vp_pl_ocultar_form(self):
        if hasattr(self, "_vp_pl_form_container"):
            ocultar_form_restaurando_lista(
                self._vp_pl_form_container,
                lista_frame=getattr(self, "_vp_pl_lista_frame", None),
                page=getattr(self, "_vendedores_planilhas_page", None),
            )

    def _vp_pl_encerrar_formulario(self):
        self._vp_pl_mode = "novo"
        self._vp_pl_editing_id = None
        self._vp_pl_reset_form()
        self._vp_pl_ocultar_form()

    def _vp_pl_reset_form(self):
        clear_entries(self._vp_pl_nome, self._vp_pl_arquivo)
        if hasattr(self, "_vp_pl_status_label"):
            self._vp_pl_status_label.configure(text="Novo modelo de planilha")

    def _vp_pl_modo_novo(self):
        self._vp_pl_encerrar_formulario()
        self._vp_pl_mostrar_form()

    def _vp_pl_modo_editar(self):
        sel = self._vp_pl_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Aviso",
                "Selecione um modelo para editar.",
            )
            return
        try:
            pid = int(sel[0])
        except (TypeError, ValueError):
            return
        row = self.db.obter_planilha_modelo_por_id(pid)
        if not row:
            return

        self._vp_pl_mode = "editar"
        self._vp_pl_editing_id = pid
        self._vp_pl_reset_form()
        self._vp_pl_nome.insert(0, row.get("nome", "") or "")
        self._vp_pl_arquivo.insert(0, row.get("arquivo_xls", "") or "")
        if hasattr(self, "_vp_pl_status_label"):
            self._vp_pl_status_label.configure(
                text=f"Editando modelo (ID {pid}) — Salvar para gravar",
            )
        self._vp_pl_mostrar_form()

    def _vp_pl_cancelar(self):
        self._vp_pl_encerrar_formulario()
