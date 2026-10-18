# -*- coding: utf-8 -*-
"""Montagem da UI da página de clientes."""

import customtkinter as ctk

import config as cfg
from ui.clientes.constants import COLUNAS_CLIENTES
from ui.components import TREE_TAGS_BASE, criar_botoes, criar_card, criar_header, criar_pagina, criar_treeview

TREE_TAGS_CLIENTES = {
    **TREE_TAGS_BASE,
    "ambos_odd": {"background": "#a5d6a7"},
    "ambos_even": {"background": "#81c784"},
    "parcial_odd": {"background": "#c8e6c9"},
    "parcial_even": {"background": "#a5d6a7"},
}


class ClientesBuildMixin:
    def _build_clientes_page(self):
        page = criar_pagina(self.content)
        self._clientes_page = page

        header = criar_header(page, "Clientes", "Gerencie o cadastro e ações de marketing")
        header.pack(fill="x", pady=(0, 10))

        tabview = ctk.CTkTabview(page, fg_color=cfg.COR_FUNDO)
        tabview.pack(fill="both", expand=True)
        self._cli_tabview = tabview

        tab_cad = tabview.add("Cadastro")
        self._cli_build_tab_cadastro(tab_cad)

        tab_busca = tabview.add("Busca de empresas")
        self._cli_build_tab_busca(tab_busca)

        self.cli_mode = "novo"
        self.cli_editing_id = None
        self._cli_reset_form()
        self._cli_carregar_lista()
        # Formulário oculto até Novo/Editar (igual à tela de produtos)

    def _cli_build_tab_cadastro(self, parent):
        self.cli_form_container = criar_card(parent, "Dados do cliente")
        form_card = self.cli_form_container

        self.cli_status_label = ctk.CTkLabel(
            form_card,
            text="Novo cliente",
            font=cfg.FONTE_LABEL,
            text_color="gray40",
        )
        self.cli_status_label.pack(anchor="w", padx=20, pady=(5, 8))

        add_row = ctk.CTkFrame(form_card, fg_color="transparent")
        add_row.pack(fill="x", padx=20, pady=(0, 10))

        ctk.CTkLabel(add_row, text="Empresa:", width=70, anchor="w").pack(
            side="left",
        )
        self.cli_empresa_entry = ctk.CTkEntry(
            add_row,
            width=220,
            placeholder_text="Nome da empresa",
        )
        self.cli_empresa_entry.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(add_row, text="CNPJ/CPF:", width=72, anchor="w").pack(
            side="left",
        )
        self.cli_cnpj_entry = ctk.CTkEntry(
            add_row,
            width=170,
            placeholder_text="opcional",
        )
        self.cli_cnpj_entry.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(add_row, text="Telefone:", width=70, anchor="w").pack(
            side="left",
        )
        self.cli_tel_entry = ctk.CTkEntry(
            add_row,
            width=140,
            placeholder_text="(XX) XXXXX-XXXX",
        )
        self.cli_tel_entry.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(add_row, text="WhatsApp:", width=80, anchor="w").pack(
            side="left",
        )
        self.cli_whatsapp_entry = ctk.CTkEntry(
            add_row,
            width=140,
            placeholder_text="(XX) XXXXX-XXXX",
        )
        self.cli_whatsapp_entry.pack(side="left", padx=(0, 12))

        add_row_cid = ctk.CTkFrame(form_card, fg_color="transparent")
        add_row_cid.pack(fill="x", padx=20, pady=(0, 10))

        ctk.CTkLabel(add_row_cid, text="Cidade:", width=70, anchor="w").pack(
            side="left",
        )
        self.cli_cidade_entry = ctk.CTkEntry(
            add_row_cid,
            width=280,
            placeholder_text="opcional",
        )
        self.cli_cidade_entry.pack(side="left", padx=(0, 12))

        add_row2 = ctk.CTkFrame(form_card, fg_color="transparent")
        add_row2.pack(fill="x", padx=20, pady=(0, 12))

        ctk.CTkLabel(add_row2, text="E-mail:", width=70, anchor="w").pack(
            side="left",
        )
        self.cli_email_entry = ctk.CTkEntry(
            add_row2,
            width=280,
            placeholder_text="opcional",
        )
        self.cli_email_entry.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(add_row2, text="Contato:", width=60, anchor="w").pack(
            side="left",
        )
        self.cli_contato_entry = ctk.CTkEntry(
            add_row2,
            width=220,
            placeholder_text="Nome do contato",
        )
        self.cli_contato_entry.pack(side="left")

        form_actions = ctk.CTkFrame(form_card, fg_color="transparent")
        form_actions.pack(fill="x", padx=20, pady=(0, 15))
        ctk.CTkButton(
            form_actions,
            text="Salvar",
            width=120,
            fg_color=cfg.COR_SUCESSO,
            hover_color=cfg.COR_SUCESSO_HOVER,
            command=self._cli_salvar,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            form_actions,
            text="Cancelar",
            width=100,
            fg_color=cfg.COR_SECUNDARIA,
            hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=self._cli_cancelar,
        ).pack(side="right")

        filtro_row = ctk.CTkFrame(parent, fg_color="transparent")
        filtro_row.pack(fill="x", padx=20, pady=(0, 6))
        ctk.CTkLabel(
            filtro_row, text="Vendedor:", width=80, anchor="w",
            font=cfg.FONTE_LABEL,
        ).pack(side="left")
        self._cli_filtro_vendedor = ctk.CTkComboBox(
            filtro_row, width=220, values=["(todos)"],
            command=lambda _: self._cli_carregar_lista(),
        )
        self._cli_filtro_vendedor.set("(todos)")
        self._cli_filtro_vendedor.pack(side="left", padx=(0, 16))
        ctk.CTkLabel(
            filtro_row,
            text="Selecione um vendedor para ver o status de envios do mês",
            font=cfg.FONTE_HELPER,
            text_color=cfg.COR_TEXTO_MUTED,
        ).pack(side="left")

        toolbar = criar_botoes(
            parent,
            [
                ("Novo", 100, cfg.COR_SECUNDARIA, cfg.COR_SECUNDARIA_HOVER, self._cli_modo_novo),
                ("Editar", 100, cfg.COR_INFO, cfg.COR_INFO_HOVER, self._cli_modo_editar),
                None,  # separador
                ("Observações", 120, cfg.COR_VERDE_SEC, cfg.COR_VERDE_SEC_HOVER, self._cli_observacoes),
                ("Propaganda", 120, cfg.COR_PRIMARIA, cfg.COR_PRIMARIA_HOVER, self._cli_abrir_propaganda),
                None,  # separador
                ("Excluir", 100, cfg.COR_PERIGO, cfg.COR_PERIGO_HOVER, self._cli_remover),
                None,  # separador
                (
                    "Filtro",
                    100,
                    cfg.COR_ROXO,
                    cfg.COR_ROXO_HOVER,
                    lambda: self._abrir_filtro_grid(
                        self.cli_tree,
                        COLUNAS_CLIENTES,
                        "Filtrar clientes",
                    ),
                ),
            ],
        )
        toolbar.pack(fill="x", padx=20, pady=(0, 10))

        self.cli_lista_frame = criar_card(parent, "Lista de clientes")
        self.cli_lista_frame.pack(fill="both", expand=True)

        self.cli_tree, table = criar_treeview(
            self.cli_lista_frame,
            COLUNAS_CLIENTES,
            tags=TREE_TAGS_CLIENTES,
            height=12,
            selectmode="extended",
            sort_callback=self._sort_treeview,
        )
        table.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        self.cli_tree.bind(
            "<Double-1>",
            lambda e: self._cli_modo_editar()
            if self.cli_tree.identify_region(e.x, e.y) in ("cell", "tree")
            else None,
        )
