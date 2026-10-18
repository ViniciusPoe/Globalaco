# -*- coding: utf-8 -*-
"""Construção da tela de importação."""

import customtkinter as ctk

import config as cfg
from ui.components import criar_botoes, criar_card, criar_header, criar_pagina


class ImportacaoBuildMixin:
    def _build_importacao_page(self):
        page = criar_pagina(self.content)

        header = criar_header(page, "Importação para cotação", "Cole o texto do pedido para importar itens automaticamente")
        header.pack(fill="x", pady=(0, 15))
        ctk.CTkLabel(
            header,
            text=(
                "Cole abaixo as linhas no formato: Nome Bitola Qtd  ou  "
                "Qtd Nome Bitola  (opcional: UN, KG, M, etc.)"
            ),
            font=cfg.FONTE_HELPER,
            text_color=cfg.COR_TEXTO_MUTED,
        ).pack(side="left", padx=20, pady=15)

        card = criar_card(page, "Texto para importar")
        card.pack(fill="both", expand=True, pady=(0, 15))

        self.importacao_texto = ctk.CTkTextbox(
            card,
            font=("Consolas", 12),
            wrap="word",
            height=320,
        )
        self.importacao_texto.pack(fill="both", expand=True, padx=20, pady=(0, 10))
        self.importacao_texto.insert(
            "1.0",
            'Ex.: Niple 2" 10\nLuva 2.1/2" 15\n20 Tubo galvanizado 1" KG\n',
        )

        btn_row = criar_botoes(
            card,
            [
                (
                    "Importar para cotação",
                    180,
                    cfg.COR_SUCESSO,
                    cfg.COR_SUCESSO_HOVER,
                    self._executar_importacao,
                ),
                (
                    "Limpar",
                    80,
                    cfg.COR_SECUNDARIA,
                    cfg.COR_SECUNDARIA_HOVER,
                    lambda: self.importacao_texto.delete("1.0", "end"),
                ),
            ],
        )
        btn_row.pack(fill="x", padx=20, pady=(0, 15))

        card_cli = criar_card(page, "Importar cadastro de clientes")
        card_cli.pack(fill="x", pady=(0, 15))
        ctk.CTkLabel(
            card_cli,
            text=(
                "Planilha .xls ou .xlsx com colunas: Cliente (obrigatório), Cidade, "
                "DDD, Telefone, Contato, E-mail, CNPJ (demais opcionais). "
                "Nomes de empresa iguais aos já cadastrados (ou repetidos na planilha) são ignorados."
            ),
            font=cfg.FONTE_HELPER,
            text_color=cfg.COR_TEXTO_MUTED,
            wraplength=720,
            justify="left",
        ).pack(anchor="w", padx=20, pady=(12, 8))
        btn_cli = criar_botoes(
            card_cli,
            [
                (
                    "Escolher Excel e importar clientes",
                    240,
                    cfg.COR_PRIMARIA,
                    cfg.COR_PRIMARIA_HOVER,
                    self._importar_clientes_excel,
                ),
            ],
        )
        btn_cli.pack(fill="x", padx=20, pady=(0, 15))
