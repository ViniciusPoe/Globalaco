# -*- coding: utf-8 -*-
"""Montagem da UI da pagina de transportadoras."""

import config as cfg
from ui.components import criar_botoes, criar_card, criar_header, criar_pagina, criar_treeview
from ui.transportadoras.constants import COLUNAS_TRANSPORTADORAS


class TransportadorasBuildMixin:
    def _build_transportadoras_page(self):
        page = criar_pagina(self.content)
        self._transportadoras_page = page

        header = criar_header(
            page,
            "Transportadoras",
            "Cadastro interno de transportadoras e cidades atendidas",
        )
        header.pack(fill="x", pady=(0, 10))

        self.transp_mode = "novo"
        self.transp_editing_id = None

        self._transp_build_tab_cadastro(page)
        self._transp_reset_form()
        self._transp_carregar_lista()

    def _transp_build_tab_cadastro(self, parent):
        import customtkinter as ctk

        self.transp_form_container = criar_card(parent, "Dados da transportadora")
        form_card = self.transp_form_container

        self.transp_status_label = ctk.CTkLabel(
            form_card,
            text="Nova transportadora",
            font=cfg.FONTE_LABEL,
            text_color="gray40",
        )
        self.transp_status_label.pack(anchor="w", padx=20, pady=(5, 8))

        row1 = ctk.CTkFrame(form_card, fg_color="transparent")
        row1.pack(fill="x", padx=20, pady=(0, 10))

        ctk.CTkLabel(row1, text="Nome:", width=70, anchor="w").pack(side="left")
        self.transp_nome_entry = ctk.CTkEntry(
            row1,
            width=240,
            placeholder_text="Nome da transportadora",
        )
        self.transp_nome_entry.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(row1, text="CNPJ:", width=52, anchor="w").pack(side="left")
        self.transp_cnpj_entry = ctk.CTkEntry(
            row1,
            width=170,
            placeholder_text="00.000.000/0000-00",
        )
        self.transp_cnpj_entry.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(row1, text="Telefone:", width=70, anchor="w").pack(side="left")
        self.transp_tel_entry = ctk.CTkEntry(
            row1,
            width=150,
            placeholder_text="(XX) XXXXX-XXXX",
        )
        self.transp_tel_entry.pack(side="left")

        row2 = ctk.CTkFrame(form_card, fg_color="transparent")
        row2.pack(fill="x", padx=20, pady=(0, 10))

        ctk.CTkLabel(row2, text="E-mail:", width=70, anchor="w").pack(side="left")
        self.transp_email_entry = ctk.CTkEntry(
            row2,
            width=280,
            placeholder_text="opcional",
        )
        self.transp_email_entry.pack(side="left", padx=(0, 16))

        ctk.CTkLabel(row2, text="WhatsApp:", width=80, anchor="w").pack(side="left")
        self.transp_whatsapp_entry = ctk.CTkEntry(
            row2,
            width=150,
            placeholder_text="(XX) XXXXX-XXXX",
        )
        self.transp_whatsapp_entry.pack(side="left", padx=(0, 16))

        ctk.CTkLabel(row2, text="Endereço:", width=72, anchor="w").pack(side="left")
        self.transp_endereco_entry = ctk.CTkEntry(
            row2,
            width=280,
            placeholder_text="Endereço principal",
        )
        self.transp_endereco_entry.pack(side="left")

        form_actions = ctk.CTkFrame(form_card, fg_color="transparent")
        form_actions.pack(fill="x", padx=20, pady=(0, 15))
        ctk.CTkButton(
            form_actions,
            text="Salvar",
            width=120,
            fg_color=cfg.COR_SUCESSO,
            hover_color=cfg.COR_SUCESSO_HOVER,
            command=self._transp_salvar,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            form_actions,
            text="Cancelar",
            width=100,
            fg_color=cfg.COR_SECUNDARIA,
            hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=self._transp_cancelar,
        ).pack(side="right")

        toolbar = criar_botoes(
            parent,
            [
                ("Novo", 100, cfg.COR_SECUNDARIA, cfg.COR_SECUNDARIA_HOVER, self._transp_modo_novo),
                ("Editar", 100, cfg.COR_INFO, cfg.COR_INFO_HOVER, self._transp_modo_editar),
                ("Cidades", 110, cfg.COR_VERDE_SEC, cfg.COR_VERDE_SEC_HOVER, self._transp_abrir_cidades),
                ("Observacoes", 120, cfg.COR_LARANJA, cfg.COR_LARANJA_HOVER, self._transp_observacoes),
                ("Excluir", 100, cfg.COR_PERIGO, cfg.COR_PERIGO_HOVER, self._transp_remover),
                (
                    "Filtro",
                    100,
                    cfg.COR_ROXO,
                    cfg.COR_ROXO_HOVER,
                    lambda: self._abrir_filtro_grid(
                        self.transp_tree,
                        COLUNAS_TRANSPORTADORAS,
                        "Filtrar transportadoras",
                    ),
                ),
            ],
        )
        toolbar.pack(fill="x", padx=20, pady=(0, 10))

        self.transp_lista_frame = criar_card(parent, "Lista de transportadoras")
        self.transp_lista_frame.pack(fill="both", expand=True)

        self.transp_tree, table = criar_treeview(
            self.transp_lista_frame,
            COLUNAS_TRANSPORTADORAS,
            height=12,
            sort_callback=self._sort_treeview,
        )
        table.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        self.transp_tree.bind(
            "<Double-1>",
            lambda e: self._transp_modo_editar()
            if self.transp_tree.identify_region(e.x, e.y) in ("cell", "tree")
            else None,
        )
