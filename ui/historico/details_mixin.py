# -*- coding: utf-8 -*-
"""Janela de detalhes do histórico."""

from tkinter import messagebox

import customtkinter as ctk

import config as cfg
from ui.components import criar_card, criar_treeview, preencher_tree_simples
from ui.historico.constants import COLUNAS_DETALHES
from ui.historico.helpers import status_label
from utils import fmt_money, fmt_num_cotacao


class HistoricoDetailsMixin:
    def _ver_detalhes_cotacao(self):
        cid = self._get_cotacao_selecionada()
        if not cid:
            messagebox.showwarning(
                "Aviso",
                "Selecione uma cotação para ver os detalhes.",
            )
            return

        dados = self._coletar_dados_cotacao_por_id(cid)
        if not dados:
            return

        win = ctk.CTkToplevel(self)
        win.title(f"Detalhes da Cotação Nº {fmt_num_cotacao(dados['numero'])}")
        win.geometry("900x520")
        win.grab_set()
        win.protocol("WM_DELETE_WINDOW", lambda: (win.grab_release(), win.destroy()))

        top = ctk.CTkFrame(win, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        top.pack(fill="x", padx=20, pady=(20, 10))
        ctk.CTkLabel(
            top,
            text=(
                f"Cotação Nº {fmt_num_cotacao(dados['numero'])} - "
                f"{dados.get('razao_social', '')}"
            ),
            font=cfg.FONTE_SUBTITULO_G,
        ).pack(anchor="w", padx=15, pady=10)
        ctk.CTkLabel(
            top,
            text=f"CNPJ: {dados.get('cnpj', '')}   |   Status: {status_label(dados.get('status', ''))}",
            font=cfg.FONTE_PEQUENA,
        ).pack(anchor="w", padx=15, pady=(0, 2))
        ctk.CTkLabel(
            top,
            text=(
                f"Telefone: {dados.get('telefone', '')}   |   "
                f"Vendedor: {dados.get('vendedor', '') or ''}   |   "
                f"Planilha: {dados.get('planilha', '') or ''}"
            ),
            font=cfg.FONTE_PEQUENA,
        ).pack(anchor="w", padx=15, pady=(0, 10))

        body = criar_card(win)
        body.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        det_filt_row = ctk.CTkFrame(body, fg_color="transparent")
        det_filt_row.pack(fill="x", padx=15, pady=(15, 4))
        tree, table = criar_treeview(body, COLUNAS_DETALHES, height=12)
        ctk.CTkButton(
            det_filt_row,
            text="Filtro por coluna",
            width=130,
            fg_color=cfg.COR_ROXO,
            hover_color=cfg.COR_ROXO_HOVER,
            command=lambda: self._abrir_filtro_grid(
                tree,
                COLUNAS_DETALHES,
                "Filtrar itens da cotação",
            ),
        ).pack(side="right")
        table.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        itens = dados.get("itens", [])
        preencher_tree_simples(
            tree,
            itens,
            colunas_fn=lambda item: (
                item.get("item_numero", ""),
                f"{item.get('quantidade', 0.0):.2f}".replace(".", ","),
                item.get("unidade", ""),
                item.get("descricao", ""),
                fmt_money(item.get("preco_unitario", 0.0)),
                fmt_money(item.get("preco_total", 0.0)),
            ),
        )
        total = sum(item.get("preco_total", 0.0) for item in itens)

        ctk.CTkLabel(
            body,
            text=f"Total da Cotação: {fmt_money(total)}",
            font=cfg.FONTE_NORMAL_BOLD,
            text_color=cfg.COR_PRIMARIA,
        ).pack(anchor="e", padx=20, pady=(0, 18))
