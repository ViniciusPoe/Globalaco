# -*- coding: utf-8 -*-
"""Tela principal do cadastro de fornecedores."""

import customtkinter as ctk

import config as cfg
from ui.cadastro_fornecedores.constants import COLUNAS_FORNECEDORES
from ui.components import (
    criar_botoes,
    criar_card,
    criar_header,
    criar_pagina,
    criar_treeview,
)


class CadastroFornecedoresBuildMixin:
    def _build_cadastro_fornecedores_page(self):
        page = criar_pagina(self.content)
        self._cadastro_fornecedores_page = page

        header = criar_header(page, "Fornecedores", "Cadastro e busca de fornecedores por produto")
        header.pack(fill="x", pady=(0, 10))

        tabview = ctk.CTkTabview(page, fg_color=cfg.COR_FUNDO)
        tabview.pack(fill="both", expand=True)

        tab_cad = tabview.add("Cadastro")
        self._cad_forn_build_tab_cadastro(tab_cad)

        tab_busca = tabview.add("Busca por produto")
        self._cad_forn_build_tab_busca_places(tab_busca)

        self.cad_forn_mode = "novo"
        self.cad_forn_editing_id = None
        self._cad_forn_reset_form()
        self._carregar_fornecedores_cadastrados()

    def _cad_forn_build_tab_cadastro(self, parent):
        self.cad_forn_form_container = criar_card(parent, "Dados do fornecedor")
        form_card = self.cad_forn_form_container

        self.cad_forn_status_label = ctk.CTkLabel(
            form_card,
            text="Novo fornecedor",
            font=cfg.FONTE_LABEL,
            text_color="gray40",
        )
        self.cad_forn_status_label.pack(anchor="w", padx=20, pady=(5, 8))

        row1 = ctk.CTkFrame(form_card, fg_color="transparent")
        row1.pack(fill="x", padx=20, pady=(0, 6))

        ctk.CTkLabel(row1, text="Nome:", width=70, anchor="w").pack(side="left")
        self.cad_forn_nome_entry = ctk.CTkEntry(
            row1,
            width=320,
            placeholder_text="Nome do fornecedor",
        )
        self.cad_forn_nome_entry.pack(side="left", padx=(0, 16))

        ctk.CTkLabel(
            row1,
            text="Telefone:",
            width=70,
            anchor="w",
        ).pack(side="left")
        self.cad_forn_tel_entry = ctk.CTkEntry(
            row1,
            width=180,
            placeholder_text="(XX) XXXXX-XXXX",
        )
        self.cad_forn_tel_entry.pack(side="left")

        row2 = ctk.CTkFrame(form_card, fg_color="transparent")
        row2.pack(fill="x", padx=20, pady=(0, 6))

        ctk.CTkLabel(row2, text="E-mail:", width=70, anchor="w").pack(side="left")
        self.cad_forn_email_entry = ctk.CTkEntry(
            row2,
            width=280,
            placeholder_text="email@exemplo.com",
        )
        self.cad_forn_email_entry.pack(side="left", padx=(0, 16))

        ctk.CTkLabel(row2, text="WhatsApp:", width=80, anchor="w").pack(side="left")
        self.cad_forn_whatsapp_entry = ctk.CTkEntry(
            row2,
            width=180,
            placeholder_text="(XX) XXXXX-XXXX",
        )
        self.cad_forn_whatsapp_entry.pack(side="left")

        form_actions = ctk.CTkFrame(form_card, fg_color="transparent")
        form_actions.pack(fill="x", padx=20, pady=(0, 15))
        ctk.CTkButton(
            form_actions,
            text="Salvar",
            width=120,
            fg_color=cfg.COR_SUCESSO,
            hover_color=cfg.COR_SUCESSO_HOVER,
            command=self._cad_forn_salvar,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            form_actions,
            text="Cancelar",
            width=100,
            fg_color=cfg.COR_SECUNDARIA,
            hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=self._cad_forn_cancelar,
        ).pack(side="right")

        toolbar = criar_botoes(
            parent,
            [
                (
                    "Novo",
                    100,
                    cfg.COR_SECUNDARIA,
                    cfg.COR_SECUNDARIA_HOVER,
                    self._cad_forn_modo_novo,
                ),
                (
                    "Editar",
                    100,
                    cfg.COR_INFO,
                    cfg.COR_INFO_HOVER,
                    self._cad_forn_modo_editar,
                ),
                (
                    "Produtos",
                    120,
                    cfg.COR_VERDE_SEC,
                    cfg.COR_VERDE_SEC_HOVER,
                    self._cad_forn_abrir_produtos,
                ),
                (
                    "Observacoes",
                    120,
                    cfg.COR_LARANJA,
                    cfg.COR_LARANJA_HOVER,
                    self._cad_forn_observacoes,
                ),
                (
                    "Excluir selecionado",
                    150,
                    cfg.COR_PERIGO,
                    cfg.COR_PERIGO_HOVER,
                    self._cad_forn_remover,
                ),
                (
                    "Filtro",
                    100,
                    cfg.COR_ROXO,
                    cfg.COR_ROXO_HOVER,
                    lambda: self._abrir_filtro_grid(
                        self.cad_forn_tree,
                        COLUNAS_FORNECEDORES,
                        "Filtrar fornecedores",
                    ),
                ),
            ],
        )
        toolbar.pack(fill="x", padx=20, pady=(0, 10))

        self.cad_forn_lista_frame = criar_card(parent, "Lista de fornecedores")
        self.cad_forn_lista_frame.pack(fill="both", expand=True)

        self.cad_forn_tree, table = criar_treeview(
            self.cad_forn_lista_frame,
            COLUNAS_FORNECEDORES,
            height=14,
            sort_callback=self._sort_treeview,
        )
        table.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        self.cad_forn_tree.bind(
            "<Double-1>",
            lambda e: self._cad_forn_modo_editar(),
        )
