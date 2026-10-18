# -*- coding: utf-8 -*-
"""Montagem da UI da página Produtos."""

import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

import config as cfg
from config import BITOLAS, FORNECEDOR_PADRAO, UNIDADES
from ui.components import (
    ScrollablePageShell,
    TreeviewTooltip,
    criar_botoes,
    criar_header,
    criar_pagina,
    criar_treeview,
)

COLUNAS_GRID_PRODUTOS = [
    ("id", "ID", 50, "center"),
    ("nome", "Produto", 220, "w"),
    ("categoria", "Categoria", 160, "w"),
    ("bitola", "Bitola", 100, "center"),
    ("unidade", "Unid", 60, "center"),
    ("fornecedor", "Representante", 120, "center"),
    ("preco", "Preço Unit.", 100, "center"),
]


class ProdutosBuildMixin:
    def _build_produtos_page(self):
        page = criar_pagina(self.content)
        self._produtos_page = page

        header = criar_header(page, "Produtos", "Cadastro de produtos, preços e categorias")
        header.pack(fill="x", pady=(0, 10))

        tabview = ctk.CTkTabview(page, fg_color=cfg.COR_FUNDO)
        tabview.pack(fill="both", expand=True)
        self._prod_tabview = tabview

        tab_cad = tabview.add("Cadastro")
        self._build_produtos_tab_cadastro(tab_cad)

        tab_cat = tabview.add("Categorias de produto")
        self._build_categorias_produto_tab(tab_cat)

        self.prod_mode = "novo"
        self.prod_editing_id = None
        self._reset_produtos_form()
        self._ocultar_form_produto()
        self._carregar_produtos()

    def _build_produtos_tab_cadastro(self, parent):
        self._build_produtos_toolbar(parent)

        form = ctk.CTkFrame(parent, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        form.pack(fill="x", pady=(0, 15))
        self.prod_form_container = form

        self._build_produtos_step1(form)
        self._build_produtos_step2(form)
        form.columnconfigure(0, weight=1)
        form.columnconfigure(1, weight=1)

        self._build_produtos_lista(parent)

    # ── Step 1: Dados do produto ─────────────────────────────────────────

    def _build_produtos_step1(self, form):
        self.prod_step1 = ctk.CTkFrame(form, fg_color="transparent")
        self.prod_step1.grid(row=0, column=0, sticky="nsew", padx=20, pady=15)

        # Nome
        self.prod_nome_label = ctk.CTkLabel(
            self.prod_step1, text="Nome do Produto:", anchor="w",
        )
        self.prod_nome_label.grid(row=0, column=0, sticky="w")
        self.prod_nome_entry = ctk.CTkEntry(self.prod_step1, width=320)
        self.prod_nome_entry.grid(row=0, column=1, sticky="ew", padx=(10, 0))

        # Autocomplete multi
        self._build_produtos_autocomplete()

        self._build_prod_categoria_bloco_step1()

        # Unidade
        ctk.CTkLabel(
            self.prod_step1, text="Unidade:", anchor="w",
        ).grid(row=3, column=0, sticky="w", pady=(8, 0))
        self.prod_unidade_cb = ctk.CTkComboBox(
            self.prod_step1, values=UNIDADES, width=100,
        )
        self.prod_unidade_cb.grid(
            row=3, column=1, sticky="w", padx=(10, 0), pady=(8, 0),
        )
        self.prod_unidade_cb.set("UN")
        self.prod_unidade_cb.configure(command=self._on_unidade_change)

        # Representante
        ctk.CTkLabel(
            self.prod_step1, text="Representante:", anchor="w",
        ).grid(row=4, column=0, sticky="w", pady=(8, 0))
        nomes_forn = sorted(self.db.listar_nomes_fornecedores())
        self.prod_fornecedor_cb = ctk.CTkComboBox(
            self.prod_step1, values=nomes_forn, width=180, state="readonly",
        )
        self.prod_fornecedor_cb.grid(
            row=4, column=1, sticky="w", padx=(10, 0), pady=(8, 0),
        )
        if FORNECEDOR_PADRAO in nomes_forn:
            self.prod_fornecedor_cb.set(FORNECEDOR_PADRAO)
        elif nomes_forn:
            self.prod_fornecedor_cb.set(nomes_forn[0])

        # Bitolas
        self._build_produtos_bitolas()

        # Redução
        self._build_produtos_reducao()

        # Ações do step 1
        self._build_produtos_step1_actions()

        self.prod_step1.columnconfigure(1, weight=1)

    def _build_produtos_autocomplete(self):
        self.prod_nome_combo_multi = ctk.CTkEntry(
            self.prod_step1, width=320,
            placeholder_text="Digite para buscar produto...",
        )
        self.prod_nome_combo_multi.bind("<KeyRelease>", self._on_multi_search)
        self._multi_all_values = []
        self._multi_autocomplete_frame = ctk.CTkFrame(
            self.prod_step1, fg_color="white", corner_radius=cfg.CORNER_RADIUS_SM,
            border_width=1, border_color=cfg.COR_BORDA,
        )
        self._multi_autocomplete_listbox = tk.Listbox(
            self._multi_autocomplete_frame, height=6, font=cfg.FONTE_MINI,
            relief="flat", selectbackground=cfg.COR_PRIMARIA, activestyle="none",
        )
        self._multi_autocomplete_sb = ttk.Scrollbar(
            self._multi_autocomplete_frame, orient="vertical",
            command=self._multi_autocomplete_listbox.yview,
        )
        self._multi_autocomplete_listbox.configure(
            yscrollcommand=self._multi_autocomplete_sb.set,
        )
        self._multi_autocomplete_listbox.pack(
            side="left", fill="both", expand=True, padx=2, pady=2,
        )
        self._multi_autocomplete_sb.pack(side="right", fill="y", pady=2)
        self._multi_autocomplete_listbox.bind(
            "<ButtonRelease-1>", self._on_multi_autocomplete_select,
        )
        self._multi_autocomplete_listbox.bind(
            "<Motion>", self._on_multi_autocomplete_hover,
        )
        ScrollablePageShell.registrar_scroll_prioritario(
            self._multi_autocomplete_listbox,
        )

    def _build_produtos_bitolas(self):
        ctk.CTkLabel(
            self.prod_step1, text="Bitolas disponíveis:", anchor="w",
        ).grid(row=5, column=0, columnspan=2, sticky="w", pady=(12, 4))

        bitolas_frame = ctk.CTkFrame(
            self.prod_step1, fg_color=cfg.COR_FUNDO_ELEVADO,
            corner_radius=cfg.CORNER_RADIUS_CARD,
        )
        bitolas_frame.grid(row=6, column=0, columnspan=2, sticky="nsew")
        self.prod_bitola_checks = []
        for i, bitola in enumerate(BITOLAS):
            cb = ctk.CTkCheckBox(bitolas_frame, text=bitola)
            cb.grid(row=i // 3, column=i % 3, sticky="w", padx=10, pady=3)
            self.prod_bitola_checks.append(cb)
        self.prod_sem_bitola_cb = ctk.CTkCheckBox(
            bitolas_frame, text="Sem bitola",
            command=self._on_sem_bitola_toggle,
        )
        nbit = len(BITOLAS) + 1
        self.prod_sem_bitola_cb.grid(
            row=nbit // 3, column=nbit % 3, sticky="w", padx=10, pady=3,
        )

        sel_btns = ctk.CTkFrame(self.prod_step1, fg_color="transparent")
        sel_btns.grid(row=7, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ctk.CTkButton(
            sel_btns, text="Selecionar todas", width=140,
            command=self._selecionar_todas_bitolas,
        ).pack(side="left", padx=(0, 5))
        ctk.CTkButton(
            sel_btns, text="Limpar seleção", width=140,
            command=self._limpar_bitolas,
        ).pack(side="left", padx=5)

    def _build_produtos_reducao(self):
        reducao_frame = ctk.CTkFrame(self.prod_step1, fg_color="transparent")
        reducao_frame.grid(
            row=8, column=0, columnspan=2, sticky="w", pady=(10, 0),
        )
        self.prod_reducao_check = ctk.CTkCheckBox(
            reducao_frame, text="Redução completa",
            font=ctk.CTkFont(weight="bold"),
            command=self._on_reducao_completa_toggle,
        )
        self.prod_reducao_check.pack(side="left", padx=(0, 20))
        self.prod_reducao_simples_check = ctk.CTkCheckBox(
            reducao_frame, text="Redução simples (2 bitolas)",
            font=ctk.CTkFont(weight="bold"),
            command=self._on_reducao_simples_toggle,
            state="disabled",
        )
        self.prod_reducao_simples_check.pack(side="left")
        for cb in self.prod_bitola_checks:
            cb.configure(command=self._on_bitola_selection_change)

    def _build_produtos_step1_actions(self):
        actions_row = ctk.CTkFrame(self.prod_step1, fg_color="transparent")
        actions_row.grid(
            row=9, column=0, columnspan=2, sticky="e", pady=(12, 0),
        )
        self.prod_step1_next_btn = ctk.CTkButton(
            actions_row, text="Avançar para definir preços",
            fg_color=cfg.COR_SUCESSO, hover_color=cfg.COR_SUCESSO_HOVER,
            command=self._preparar_passo_precos,
        )
        self.prod_step1_next_btn.pack(side="right", padx=(5, 0))
        self.prod_cancel_btn = ctk.CTkButton(
            actions_row, text="Cancelar",
            fg_color=cfg.COR_SECUNDARIA, hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=self._cancelar_operacao_produto,
        )
        self.prod_cancel_btn.pack(side="right", padx=(0, 5))

    # ── Step 2: Preços ───────────────────────────────────────────────────

    def _build_produtos_step2(self, form):
        self.prod_step2 = ctk.CTkFrame(form, fg_color=cfg.COR_FUNDO_PAINEL)
        self.prod_step2.grid(row=0, column=1, sticky="nsew", padx=20, pady=15)
        self.prod_preco_entries = {}

    # ── Toolbar ──────────────────────────────────────────────────────────

    def _build_produtos_toolbar(self, page):
        toolbar = criar_botoes(
            page,
            [
                ("Novo", 100, cfg.COR_SECUNDARIA, cfg.COR_SECUNDARIA_HOVER, self._modo_novo_produto),
                ("Editar", 100, cfg.COR_INFO, cfg.COR_INFO_HOVER, self._modo_editar_produto),
                ("Copiar", 100, cfg.COR_VERDE_SEC, cfg.COR_VERDE_SEC_HOVER, self._copiar_produto),
                None,  # separador
                ("Alt. Múltipla", 130, cfg.COR_LARANJA, cfg.COR_LARANJA_HOVER, self._modo_alteracao_multipla),
                None,  # separador
                ("Excluir Sel.", 120, cfg.COR_PERIGO, cfg.COR_PERIGO_HOVER, self._remover_produto_db),
                ("Filtro", 100, cfg.COR_ROXO, cfg.COR_ROXO_HOVER,
                 lambda: self._abrir_filtro_grid(
                     self.prod_tree,
                     COLUNAS_GRID_PRODUTOS,
                     "Filtrar produtos",
                 )),
            ],
        )
        toolbar.pack(fill="x", padx=20, pady=(0, 10))

    # ── Lista de Produtos ────────────────────────────────────────────────

    def _build_produtos_lista(self, page):
        lista_frame = ctk.CTkFrame(page, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        lista_frame.pack(fill="both", expand=True)
        self.prod_lista_frame = lista_frame

        ctk.CTkLabel(
            lista_frame, text="Lista de Produtos", font=cfg.FONTE_SUBTITULO,
        ).pack(anchor="w", padx=20, pady=(15, 5))

        self.prod_tree, table_container = criar_treeview(
            lista_frame,
            COLUNAS_GRID_PRODUTOS,
            height=18,
            selectmode="extended",
            sort_callback=self._sort_treeview,
        )
        table_container.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        self.prod_tree.bind("<<TreeviewSelect>>", self._on_produto_select)

        # Tooltip mostrando caminho completo da categoria
        def _cat_tooltip_text(values):
            if not values or len(values) < 3:
                return ""
            cat_txt = values[2]
            paths = getattr(self.prod_tree, "_cat_full_paths", {})
            return paths.get(cat_txt, "")

        TreeviewTooltip(self.prod_tree, "categoria", _cat_tooltip_text)

