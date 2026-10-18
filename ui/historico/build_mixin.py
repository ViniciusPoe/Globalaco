# -*- coding: utf-8 -*-
"""Construção da tela de histórico."""

import logging
from tkinter import messagebox

import config as cfg
import customtkinter as ctk
from ui.components import (
    TREE_TAGS_HISTORICO,
    criar_card,
    criar_header,
    criar_pagina,
    criar_treeview,
    obter_selecionado_tree,
    preencher_tree_simples,
)
from ui.historico.constants import COLUNAS_HIST
from ui.historico.helpers import formatar_data, status_label, tag_status
from utils import fmt_num_cotacao

log = logging.getLogger(__name__)


class HistoricoBuildMixin:
    def _build_historico_page(self):
        page = criar_pagina(self.content)
        self._historico_page = page

        header = criar_header(page, "Histórico de Cotações", "Visualize, edite e gerencie cotações anteriores")
        header.pack(fill="x", pady=(0, 15))

        grid_frame = criar_card(page, "Cotações")
        grid_frame.pack(fill="both", expand=True)

        self.hist_tree, table = criar_treeview(
            grid_frame,
            COLUNAS_HIST,
            tags=TREE_TAGS_HISTORICO,
            sort_callback=self._sort_treeview,
        )
        table.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        import tkinter as tk
        self._hist_limite_label = tk.Label(
            grid_frame,
            text="",
            font=("Segoe UI", 11),
            fg="#dc3545",
            bg="white",
            anchor="w",
        )
        self._hist_limite_label.pack(fill="x", padx=20, pady=(0, 2))

        self.hist_tree.bind("<<TreeviewSelect>>", self._on_historico_select)
        self.hist_tree.bind(
            "<Double-1>",
            lambda e: self._ver_detalhes_cotacao()
            if self.hist_tree.identify_region(e.x, e.y) in ("cell", "tree")
            else None,
        )

        buttons = ctk.CTkFrame(grid_frame, fg_color="transparent")

        def _sep():
            ctk.CTkFrame(buttons, width=2, height=28, fg_color="#d0d0d0").pack(
                side="left", padx=8, pady=4
            )

        def _btn(text, width, fg, hover, cmd):
            b = ctk.CTkButton(
                buttons,
                text=text,
                width=width,
                fg_color=fg,
                hover_color=hover,
                command=cmd,
            )
            b.pack(side="left", padx=3)
            return b

        self._btn_editar = _btn("Editar Cotação", 140, cfg.COR_LARANJA, cfg.COR_LARANJA_HOVER, self._editar_cotacao_hist)
        self._btn_reexportar = _btn("Reexportar", 120, cfg.COR_INFO, cfg.COR_INFO_HOVER, self._reexportar_cotacao_hist)
        self._btn_detalhes = _btn("Ver Detalhes", 120, cfg.COR_SECUNDARIA, cfg.COR_SECUNDARIA_HOVER, self._ver_detalhes_cotacao)
        self._btn_observacoes = _btn("Observacoes", 120, cfg.COR_PRIMARIA, cfg.COR_PRIMARIA_HOVER, self._cotacao_observacoes_hist)
        self._btn_copiar = _btn("Copiar", 100, cfg.COR_ROXO, cfg.COR_ROXO_HOVER, self._copiar_cotacao_hist)
        _sep()
        self._btn_reprovar = _btn("Reprovar", 110, cfg.COR_PERIGO, cfg.COR_PERIGO_HOVER, self._reprovar_cotacao_hist)
        self._btn_pedido = _btn("Pedido", 100, cfg.COR_VERDE_SEC, cfg.COR_VERDE_SEC_HOVER, self._marcar_pedido_hist)
        _sep()
        self._btn_remover = _btn("Remover", 100, cfg.COR_PERIGO, cfg.COR_PERIGO_HOVER, self._remover_cotacao_hist)
        _sep()
        _btn(
            "Filtro",
            100,
            cfg.COR_ROXO,
            cfg.COR_ROXO_HOVER,
            lambda: self._abrir_filtro_grid(self.hist_tree, COLUNAS_HIST, "Filtrar histórico"),
        )

        self._hist_btns_acao = [
            self._btn_editar,
            self._btn_reexportar,
            self._btn_detalhes,
            self._btn_observacoes,
            self._btn_copiar,
            self._btn_reprovar,
            self._btn_pedido,
            self._btn_remover,
        ]
        for b in self._hist_btns_acao:
            b.configure(state="disabled")

        buttons.pack(fill="x", padx=20, pady=(5, 15))

        self._carregar_historico()

    _HIST_LIMITE = 500

    def _carregar_historico(self):
        if not hasattr(self, "hist_tree"):
            return
        try:
            cotacoes, total = self.db.listar_cotacoes()
        except Exception as e:
            log.error("Falha ao listar cotações: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar histórico de cotações:\n{e}")
            return
        try:
            obs_ids = self.db.ids_cotacoes_com_observacao()
        except Exception:
            obs_ids = set()
        preencher_tree_simples(
            self.hist_tree,
            cotacoes,
            colunas_fn=lambda cotacao: (
                cotacao["id"],
                fmt_num_cotacao(cotacao.get("numero", "")),
                formatar_data(cotacao.get("created_at")),
                cotacao.get("razao_social", ""),
                cotacao.get("cnpj", ""),
                cotacao.get("vendedor", "") or "",
                cotacao.get("planilha", "") or "",
                "Sim" if int(cotacao["id"]) in obs_ids else "",
                status_label(cotacao.get("status", "")),
            ),
            tags_fn=tag_status,
        )
        if hasattr(self, "_hist_limite_label"):
            if total > self._HIST_LIMITE:
                self._hist_limite_label.configure(
                    text=f"Exibindo {self._HIST_LIMITE} de {total} cotações (as mais recentes)."
                )
            else:
                self._hist_limite_label.configure(text="")

    def _get_cotacao_selecionada(self):
        if not hasattr(self, "hist_tree"):
            return None
        return obter_selecionado_tree(self.hist_tree)

    def _on_historico_select(self, event=None):
        selecionado = self._get_cotacao_selecionada()
        if not hasattr(self, "_hist_btns_acao"):
            return
        estado = "normal" if selecionado is not None else "disabled"
        for b in self._hist_btns_acao:
            b.configure(state=estado)
