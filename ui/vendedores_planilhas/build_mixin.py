# -*- coding: utf-8 -*-
"""Montagem da UI da página Vendedores e planilhas."""

import customtkinter as ctk

import config as cfg
from ui.components import criar_botoes, criar_card, criar_header, criar_pagina, criar_treeview
from ui.vendedores_planilhas.constants import COLUNAS_PLANILHAS, COLUNAS_VENDEDORES


class VendedoresPlanilhasBuildMixin:
    def _build_vendedores_planilhas_page(self):
        page = criar_pagina(self.content)
        self._vendedores_planilhas_page = page

        header = criar_header(page, "Vendedores e Planilhas", "Configure vendedores e modelos de exportação")
        header.pack(fill="x", pady=(0, 10))

        tabview = ctk.CTkTabview(page, fg_color=cfg.COR_FUNDO)
        tabview.pack(fill="both", expand=True)
        self._vp_tabview = tabview

        tab_v = tabview.add("Vendedores")
        self._vp_build_tab_vendedores(tab_v)

        tab_p = tabview.add("Modelos de planilha")
        self._vp_build_tab_planilhas(tab_p)

        self._vp_carregar_vendedores()
        self._vp_carregar_planilhas()

    def _vp_build_tab_vendedores(self, parent):
        outer = ctk.CTkFrame(parent, fg_color="transparent")
        outer.pack(fill="both", expand=True)

        hint = ctk.CTkLabel(
            outer,
            text="Os vendedores aparecem na abertura do sistema e nas cotações.",
            font=cfg.FONTE_LABEL,
            text_color="gray40",
        )
        hint.pack(anchor="w", padx=20, pady=(12, 8))

        toolbar = criar_botoes(
            outer,
            [
                (
                    "Novo",
                    100,
                    cfg.COR_SECUNDARIA,
                    cfg.COR_SECUNDARIA_HOVER,
                    self._vp_vend_modo_novo,
                ),
                (
                    "Editar",
                    100,
                    cfg.COR_INFO,
                    cfg.COR_INFO_HOVER,
                    self._vp_vend_modo_editar,
                ),
                (
                    "Excluir selecionado",
                    150,
                    cfg.COR_PERIGO,
                    cfg.COR_PERIGO_HOVER,
                    self._vp_vend_remover,
                ),
                (
                    "Filtro",
                    100,
                    cfg.COR_ROXO,
                    cfg.COR_ROXO_HOVER,
                    lambda: self._abrir_filtro_grid(
                        self._vp_vend_tree,
                        COLUNAS_VENDEDORES,
                        "Filtrar vendedores",
                    ),
                ),
            ],
        )
        toolbar.pack(fill="x", padx=20, pady=(0, 8))

        self._vp_vend_lista_frame = criar_card(outer, "Lista de vendedores")
        self._vp_vend_lista_frame.pack(fill="both", expand=True, padx=0, pady=0)

        self._vp_vend_form_container = criar_card(outer, "Dados do vendedor")
        form = self._vp_vend_form_container

        self._vp_vend_status_label = ctk.CTkLabel(
            form,
            text="Novo vendedor",
            font=cfg.FONTE_LABEL,
            text_color="gray40",
        )
        self._vp_vend_status_label.pack(anchor="w", padx=20, pady=(8, 6))

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(0, 8))
        ctk.CTkLabel(row, text="Nome:", width=110, anchor="w").pack(side="left")
        self._vp_vend_nome = ctk.CTkEntry(
            row,
            width=220,
            placeholder_text="Nome do vendedor",
        )
        self._vp_vend_nome.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(row, text="Tel. exibição:", width=95, anchor="w").pack(
            side="left",
        )
        self._vp_vend_tel = ctk.CTkEntry(
            row,
            width=200,
            placeholder_text="Como aparece na planilha",
        )
        self._vp_vend_tel.pack(side="left", padx=(0, 12))

        row2 = ctk.CTkFrame(form, fg_color="transparent")
        row2.pack(fill="x", padx=20, pady=(0, 8))
        ctk.CTkLabel(row2, text="E-mail:", width=110, anchor="w").pack(side="left")
        self._vp_vend_email = ctk.CTkEntry(
            row2,
            width=280,
            placeholder_text="opcional",
        )
        self._vp_vend_email.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(row2, text="WhatsApp:", width=80, anchor="w").pack(side="left")
        self._vp_vend_wa = ctk.CTkEntry(
            row2,
            width=200,
            placeholder_text="opcional",
        )
        self._vp_vend_wa.pack(side="left")

        row3 = ctk.CTkFrame(form, fg_color="transparent")
        row3.pack(fill="x", padx=20, pady=(0, 8))
        ctk.CTkLabel(row3, text="Senha SMTP:", width=110, anchor="w").pack(side="left")
        self._vp_vend_smtp_senha = ctk.CTkEntry(
            row3,
            width=280,
            placeholder_text="Senha de app Gmail (16 caracteres)",
            show="*",
        )
        self._vp_vend_smtp_senha.pack(side="left", padx=(0, 12))
        ctk.CTkLabel(
            row3,
            text="Gere em myaccount.google.com > Segurança > Senhas de app",
            font=cfg.FONTE_HELPER,
            text_color="gray45",
        ).pack(side="left")

        form_actions = ctk.CTkFrame(form, fg_color="transparent")
        form_actions.pack(fill="x", padx=20, pady=(0, 14))
        ctk.CTkButton(
            form_actions,
            text="Salvar",
            width=120,
            fg_color=cfg.COR_SUCESSO,
            hover_color=cfg.COR_SUCESSO_HOVER,
            command=self._vp_vend_salvar,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            form_actions,
            text="Cancelar",
            width=100,
            fg_color=cfg.COR_SECUNDARIA,
            hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=self._vp_vend_cancelar,
        ).pack(side="right")

        self._vp_vend_tree, vend_table = criar_treeview(
            self._vp_vend_lista_frame,
            COLUNAS_VENDEDORES,
            height=12,
            sort_callback=self._sort_treeview,
        )
        vend_table.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        self._vp_vend_tree.bind(
            "<Double-1>",
            lambda e: self._vp_vend_modo_editar()
            if self._vp_vend_tree.identify_region(e.x, e.y) in ("cell", "tree")
            else None,
        )

        self._vp_vend_mode = "novo"
        self._vp_vend_editing_id = None
        self._vp_vend_reset_form()

    def _vp_build_tab_planilhas(self, parent):
        outer = ctk.CTkFrame(parent, fg_color="transparent")
        outer.pack(fill="both", expand=True)

        hint = ctk.CTkLabel(
            outer,
            text=(
                "Cada modelo aponta para um arquivo na pasta templates "
                "(exportação da cotação)."
            ),
            font=cfg.FONTE_LABEL,
            text_color="gray40",
        )
        hint.pack(anchor="w", padx=20, pady=(12, 8))

        toolbar = criar_botoes(
            outer,
            [
                (
                    "Novo",
                    100,
                    cfg.COR_SECUNDARIA,
                    cfg.COR_SECUNDARIA_HOVER,
                    self._vp_pl_modo_novo,
                ),
                (
                    "Editar",
                    100,
                    cfg.COR_INFO,
                    cfg.COR_INFO_HOVER,
                    self._vp_pl_modo_editar,
                ),
                (
                    "Excluir selecionado",
                    150,
                    cfg.COR_PERIGO,
                    cfg.COR_PERIGO_HOVER,
                    self._vp_pl_remover,
                ),
                (
                    "Filtro",
                    100,
                    cfg.COR_ROXO,
                    cfg.COR_ROXO_HOVER,
                    lambda: self._abrir_filtro_grid(
                        self._vp_pl_tree,
                        COLUNAS_PLANILHAS,
                        "Filtrar modelos de planilha",
                    ),
                ),
            ],
        )
        toolbar.pack(fill="x", padx=20, pady=(0, 8))

        self._vp_pl_lista_frame = criar_card(outer, "Lista de modelos")
        self._vp_pl_lista_frame.pack(fill="both", expand=True, padx=0, pady=0)

        self._vp_pl_form_container = criar_card(outer, "Dados do modelo")
        pl_form = self._vp_pl_form_container

        self._vp_pl_status_label = ctk.CTkLabel(
            pl_form,
            text="Novo modelo de planilha",
            font=cfg.FONTE_LABEL,
            text_color="gray40",
        )
        self._vp_pl_status_label.pack(anchor="w", padx=20, pady=(8, 6))

        row = ctk.CTkFrame(pl_form, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(0, 8))
        ctk.CTkLabel(row, text="Nome:", width=110, anchor="w").pack(side="left")
        self._vp_pl_nome = ctk.CTkEntry(
            row,
            width=260,
            placeholder_text="Nome exibido ao escolher o modelo",
        )
        self._vp_pl_nome.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(row, text="Arquivo:", width=70, anchor="w").pack(side="left")
        self._vp_pl_arquivo = ctk.CTkEntry(
            row,
            width=260,
            placeholder_text="ex.: GLOBAL ACO.xls",
        )
        self._vp_pl_arquivo.pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            row,
            text="Procurar…",
            width=100,
            fg_color=cfg.COR_SECUNDARIA,
            hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=self._vp_pl_escolher_arquivo,
        ).pack(side="left")

        form_actions = ctk.CTkFrame(pl_form, fg_color="transparent")
        form_actions.pack(fill="x", padx=20, pady=(0, 14))
        ctk.CTkButton(
            form_actions,
            text="Salvar",
            width=120,
            fg_color=cfg.COR_SUCESSO,
            hover_color=cfg.COR_SUCESSO_HOVER,
            command=self._vp_pl_salvar,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            form_actions,
            text="Cancelar",
            width=100,
            fg_color=cfg.COR_SECUNDARIA,
            hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=self._vp_pl_cancelar,
        ).pack(side="right")

        self._vp_pl_tree, pl_table = criar_treeview(
            self._vp_pl_lista_frame,
            COLUNAS_PLANILHAS,
            height=12,
            sort_callback=self._sort_treeview,
        )
        pl_table.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        self._vp_pl_tree.bind(
            "<Double-1>",
            lambda e: self._vp_pl_modo_editar()
            if self._vp_pl_tree.identify_region(e.x, e.y) in ("cell", "tree")
            else None,
        )

        self._vp_pl_mode = "novo"
        self._vp_pl_editing_id = None
        self._vp_pl_reset_form()
