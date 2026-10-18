# -*- coding: utf-8 -*-
"""Aba «Categorias de produto» dentro da página Produtos."""

from tkinter import ttk

import customtkinter as ctk

import config as cfg
from ui.components import ScrollablePageShell, criar_botoes, criar_card


class CategoriasProdutoBuildMixin:
    def _build_categorias_produto_tab(self, parent):
        """Conteúdo da aba (parent = frame da aba no CTkTabview)."""
        hint = ctk.CTkFrame(parent, fg_color="transparent")
        hint.pack(fill="x", padx=12, pady=(8, 6))
        ctk.CTkLabel(
            hint,
            text=(
                "Tipos e subcategorias para classificar produtos. "
                "No cadastro (aba Cadastro) só podem ser escolhidas categorias "
                "sem filhos."
            ),
            font=cfg.FONTE_HELPER,
            text_color=cfg.COR_TEXTO_MUTED,
            anchor="w",
            justify="left",
        ).pack(anchor="w")

        self.pcat_form_container = criar_card(parent, "Dados da categoria")
        form_card = self.pcat_form_container

        self.pcat_status_label = ctk.CTkLabel(
            form_card,
            text="Clique em Novo para cadastrar",
            font=cfg.FONTE_LABEL,
            text_color="gray40",
        )
        self.pcat_status_label.pack(anchor="w", padx=20, pady=(5, 8))

        row1 = ctk.CTkFrame(form_card, fg_color="transparent")
        row1.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkLabel(
            row1, text="Nome:", width=120, anchor="w",
        ).pack(side="left")
        self.pcat_nome_entry = ctk.CTkEntry(
            row1,
            width=360,
            placeholder_text="Ex.: Tubos, Galvanizado, PVC",
        )
        self.pcat_nome_entry.pack(side="left", padx=(0, 16))

        row2 = ctk.CTkFrame(form_card, fg_color="transparent")
        row2.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkLabel(row2, text="Categoria pai:", width=120, anchor="w").pack(
            side="left",
        )
        self.pcat_parent_cb = ctk.CTkComboBox(
            row2,
            values=["(Raiz)"],
            width=420,
            state="readonly",
        )
        self.pcat_parent_cb.set("(Raiz)")
        self.pcat_parent_cb.pack(side="left")
        self._pcat_parent_label_to_id = {"(Raiz)": None}

        form_actions = ctk.CTkFrame(form_card, fg_color="transparent")
        form_actions.pack(fill="x", padx=20, pady=(0, 15))
        ctk.CTkButton(
            form_actions,
            text="Salvar",
            width=120,
            fg_color=cfg.COR_SUCESSO,
            hover_color=cfg.COR_SUCESSO_HOVER,
            command=self._pcat_salvar,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            form_actions,
            text="Cancelar",
            width=100,
            fg_color=cfg.COR_SECUNDARIA,
            hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=self._pcat_cancelar,
        ).pack(side="right")

        toolbar = criar_botoes(
            parent,
            [
                (
                    "Novo",
                    100,
                    cfg.COR_SECUNDARIA,
                    cfg.COR_SECUNDARIA_HOVER,
                    self._pcat_modo_novo,
                ),
                (
                    "Editar",
                    100,
                    cfg.COR_INFO,
                    cfg.COR_INFO_HOVER,
                    self._pcat_modo_editar,
                ),
                (
                    "Excluir selecionado",
                    160,
                    cfg.COR_PERIGO,
                    cfg.COR_PERIGO_HOVER,
                    self._pcat_excluir,
                ),
                (
                    "Filtro",
                    100,
                    cfg.COR_ROXO,
                    cfg.COR_ROXO_HOVER,
                    lambda: self._abrir_filtro_grid(
                        self.pcat_tree,
                        [],
                        "Filtrar categorias (nome)",
                        kind="tree",
                    ),
                ),
            ],
        )
        toolbar.pack(fill="x", padx=12, pady=(0, 10))

        self.pcat_lista_frame = criar_card(parent, "Árvore de categorias")
        self.pcat_lista_frame.pack(fill="both", expand=True, padx=0, pady=(0, 8))

        wrap = ctk.CTkFrame(self.pcat_lista_frame, fg_color="transparent")
        wrap.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        self.pcat_tree = ttk.Treeview(
            wrap,
            show="tree",
            height=16,
            selectmode="browse",
        )
        self.pcat_tree.column("#0", width=560, minwidth=240)
        sb = ttk.Scrollbar(
            wrap, orient="vertical", command=self.pcat_tree.yview,
        )
        self.pcat_tree.configure(yscrollcommand=sb.set)
        self.pcat_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        ScrollablePageShell.registrar_scroll_interno(self.pcat_tree)
        self.pcat_tree.bind(
            "<Double-1>",
            lambda e: self._pcat_modo_editar()
            if self.pcat_tree.identify_region(e.x, e.y) in ("cell", "tree")
            else None,
        )

        self.pcat_mode = "novo"
        self.pcat_editing_id = None
        self._pcat_encerrar_formulario()
        self._pcat_carregar_arvore()
