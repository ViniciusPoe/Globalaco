# -*- coding: utf-8 -*-
"""Montagem da UI da página Representantes."""

import customtkinter as ctk

import config as cfg
from ui.components import (
    criar_botoes,
    criar_card,
    criar_header,
    criar_pagina,
    criar_treeview,
)
from ui.representantes.constants import COLUNAS_REPRESENTANTES


class RepresentantesBuildMixin:
    def _build_representantes_page(self):
        page = criar_pagina(self.content)
        self._representantes_page = page

        header = criar_header(page, "Representantes", "Gerencie representantes e fornecedores parceiros")
        header.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(
            header,
            text="Representantes usados em produtos e cotações.",
            font=cfg.FONTE_HELPER,
            text_color=cfg.COR_TEXTO_MUTED,
        ).pack(side="left", padx=(0, 20), pady=15)

        self.rep_form_container = criar_card(page, "Dados do representante")
        form_card = self.rep_form_container

        self.rep_status_label = ctk.CTkLabel(
            form_card,
            text="Novo representante",
            font=cfg.FONTE_LABEL,
            text_color="gray40",
        )
        self.rep_status_label.pack(anchor="w", padx=20, pady=(5, 8))

        row1 = ctk.CTkFrame(form_card, fg_color="transparent")
        row1.pack(fill="x", padx=20, pady=(0, 6))

        ctk.CTkLabel(row1, text="Nome:", width=70, anchor="w").pack(side="left")
        self.rep_nome_entry = ctk.CTkEntry(
            row1,
            width=280,
            placeholder_text="Nome (maiúsculas)",
        )
        self.rep_nome_entry.pack(side="left", padx=(0, 16))

        ctk.CTkLabel(row1, text="Telefone:", width=70, anchor="w").pack(side="left")
        self.rep_tel_entry = ctk.CTkEntry(
            row1,
            width=180,
            placeholder_text="(XX) XXXXX-XXXX",
        )
        self.rep_tel_entry.pack(side="left")

        row2 = ctk.CTkFrame(form_card, fg_color="transparent")
        row2.pack(fill="x", padx=20, pady=(0, 6))

        ctk.CTkLabel(row2, text="E-mail:", width=70, anchor="w").pack(side="left")
        self.rep_email_entry = ctk.CTkEntry(
            row2,
            width=280,
            placeholder_text="email@exemplo.com",
        )
        self.rep_email_entry.pack(side="left", padx=(0, 16))

        ctk.CTkLabel(row2, text="WhatsApp:", width=80, anchor="w").pack(side="left")
        self.rep_whatsapp_entry = ctk.CTkEntry(
            row2,
            width=180,
            placeholder_text="(XX) XXXXX-XXXX",
        )
        self.rep_whatsapp_entry.pack(side="left")

        form_actions = ctk.CTkFrame(form_card, fg_color="transparent")
        form_actions.pack(fill="x", padx=20, pady=(0, 15))
        ctk.CTkButton(
            form_actions,
            text="Salvar",
            width=120,
            fg_color=cfg.COR_SUCESSO,
            hover_color=cfg.COR_SUCESSO_HOVER,
            command=self._rep_salvar,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            form_actions,
            text="Cancelar",
            width=100,
            fg_color=cfg.COR_SECUNDARIA,
            hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=self._rep_cancelar,
        ).pack(side="right")

        toolbar = criar_botoes(
            page,
            [
                ("Novo", 100, cfg.COR_SECUNDARIA, cfg.COR_SECUNDARIA_HOVER, self._rep_modo_novo),
                ("Editar", 100, cfg.COR_INFO, cfg.COR_INFO_HOVER, self._rep_modo_editar),
                ("Observacoes", 120, cfg.COR_VERDE_SEC, cfg.COR_VERDE_SEC_HOVER, self._rep_observacoes),
                (
                    "Excluir selecionado",
                    150,
                    cfg.COR_PERIGO,
                    cfg.COR_PERIGO_HOVER,
                    self._rep_remover,
                ),
                (
                    "Filtro",
                    100,
                    cfg.COR_ROXO,
                    cfg.COR_ROXO_HOVER,
                    lambda: self._abrir_filtro_grid(
                        self.rep_tree,
                        COLUNAS_REPRESENTANTES,
                        "Filtrar representantes",
                    ),
                ),
            ],
        )
        toolbar.pack(fill="x", padx=20, pady=(0, 10))

        self.rep_lista_frame = criar_card(page, "Lista de representantes")
        self.rep_lista_frame.pack(fill="both", expand=True)

        self.rep_tree, table = criar_treeview(
            self.rep_lista_frame,
            COLUNAS_REPRESENTANTES,
            height=14,
            sort_callback=self._sort_treeview,
        )
        table.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        self.rep_tree.bind(
            "<Double-1>",
            lambda e: self._rep_modo_editar()
            if self.rep_tree.identify_region(e.x, e.y) in ("cell", "tree")
            else None,
        )

        self.rep_mode = "novo"
        self.rep_editing_id = None
        self._rep_reset_form()
        self._rep_carregar_lista()
