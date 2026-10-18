# -*- coding: utf-8 -*-
"""Montagem da UI da página Relatórios."""

import tkinter as tk

import customtkinter as ctk

import config as cfg
from ui.components import criar_card, criar_header, criar_pagina
from ui.relatorios import lazy_loaders


class RelatoriosBuildMixin:
    def _build_relatorios_page(self):
        lazy_loaders.ensure_matplotlib()
        DateEntry = lazy_loaders.DateEntry
        page = criar_pagina(self.content)

        header = criar_header(page, "Relatórios", "Analise vendas, cotações e desempenho")
        header.pack(fill="x", pady=(0, 10))

        filtros_frame = criar_card(page)
        filtros_frame.pack(fill="x", pady=(0, 10))

        row1 = ctk.CTkFrame(filtros_frame, fg_color="transparent")
        row1.pack(fill="x", padx=15, pady=(10, 5))

        ctk.CTkLabel(row1, text="Data Início:", width=75, anchor="w").pack(
            side="left",
        )
        date_ini_wrapper = tk.Frame(row1, bg=cfg.COR_FUNDO, highlightthickness=0)
        date_ini_wrapper.pack(side="left", padx=(0, 15))
        self._rel_data_ini = DateEntry(
            date_ini_wrapper,
            width=12,
            date_pattern="dd/mm/yyyy",
            locale="pt_BR",
            showweeknumbers=False,
        )
        self._rel_data_ini.pack()
        self._rel_data_ini.delete(0, "end")

        ctk.CTkLabel(row1, text="Data Fim:", width=65, anchor="w").pack(side="left")
        date_fim_wrapper = tk.Frame(row1, bg=cfg.COR_FUNDO, highlightthickness=0)
        date_fim_wrapper.pack(side="left", padx=(0, 15))
        self._rel_data_fim = DateEntry(
            date_fim_wrapper,
            width=12,
            date_pattern="dd/mm/yyyy",
            locale="pt_BR",
            showweeknumbers=False,
        )
        self._rel_data_fim.pack()
        self._rel_data_fim.delete(0, "end")

        ctk.CTkLabel(row1, text="Vendedor:", width=68, anchor="w").pack(side="left")
        _vendedores, _planilhas = self.db.relatorio_filtros_distintos()
        vendedores = ["Todos"] + _vendedores
        self._rel_vendedor = ctk.CTkComboBox(
            row1, values=vendedores, width=140, state="readonly",
        )
        self._rel_vendedor.set("Todos")
        self._rel_vendedor.pack(side="left", padx=(0, 15))

        ctk.CTkLabel(row1, text="Planilha:", width=60, anchor="w").pack(side="left")
        planilhas = ["Todas"] + _planilhas
        self._rel_planilha = ctk.CTkComboBox(
            row1, values=planilhas, width=140, state="readonly",
        )
        self._rel_planilha.set("Todas")
        self._rel_planilha.pack(side="left", padx=(0, 15))

        ctk.CTkLabel(row1, text="Agrupar:", width=60, anchor="w").pack(side="left")
        self._rel_agrupamento = ctk.CTkComboBox(
            row1,
            values=["Mensal", "Diario"],
            width=110,
            state="readonly",
        )
        self._rel_agrupamento.set("Mensal")
        self._rel_agrupamento.pack(side="left", padx=(0, 15))

        row2 = ctk.CTkFrame(filtros_frame, fg_color="transparent")
        row2.pack(fill="x", padx=15, pady=(0, 10))

        ctk.CTkLabel(row2, text="Cliente:", width=75, anchor="w").pack(side="left")
        self._rel_cliente = ctk.CTkEntry(
            row2, width=250, placeholder_text="Buscar por razão social...",
        )
        self._rel_cliente.pack(side="left", padx=(0, 15))

        for txt, dias in [
            ("Hoje", 0), ("7 dias", 7), ("30 dias", 30), ("90 dias", 90), ("Ano", 365),
        ]:
            ctk.CTkButton(
                row2,
                text=txt,
                width=60,
                height=28,
                fg_color=cfg.COR_SECUNDARIA,
                hover_color=cfg.COR_SECUNDARIA_HOVER,
                font=cfg.FONTE_PEQUENA,
                command=lambda d=dias: self._rel_periodo_rapido(d),
            ).pack(side="left", padx=2)

        ctk.CTkButton(
            row2,
            text="Limpar Filtros",
            width=100,
            height=28,
            fg_color=cfg.COR_PERIGO,
            hover_color=cfg.COR_PERIGO_HOVER,
            font=cfg.FONTE_PEQUENA,
            command=self._rel_limpar_filtros,
        ).pack(side="left", padx=(10, 0))

        ctk.CTkButton(
            row2,
            text="Gerar Relatório",
            width=130,
            height=32,
            fg_color=cfg.COR_VERDE_SEC,
            hover_color=cfg.COR_VERDE_SEC_HOVER,
            font=cfg.FONTE_PEQUENA_BOLD,
            command=self._rel_gerar,
        ).pack(side="right")

        ctk.CTkButton(
            row2,
            text="Exportar Excel",
            width=120,
            height=32,
            fg_color=cfg.COR_INFO,
            hover_color=cfg.COR_INFO_HOVER,
            font=cfg.FONTE_PEQUENA_BOLD,
            command=self._rel_exportar_excel,
        ).pack(side="right", padx=(0, 10))

        self._rel_content = ctk.CTkFrame(page, fg_color="transparent")
        self._rel_content.pack(fill="both", expand=True)

        self._rel_cotacoes = []
        self._rel_canvas_widgets = []

        self._rel_periodo_mensal_atual()
        self._rel_gerar()
