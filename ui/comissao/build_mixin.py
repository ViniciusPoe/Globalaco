# -*- coding: utf-8 -*-
"""Pagina de comissao sobre pedidos fechados."""

from datetime import datetime
from tkinter import messagebox

import customtkinter as ctk

import config as cfg
from ui.components import criar_card, criar_header, criar_pagina, criar_treeview, preencher_tree_simples
from ui.historico.helpers import formatar_data
from utils import fmt_money, parse_float

_MESES = [
    ("01", "Janeiro"),
    ("02", "Fevereiro"),
    ("03", "Marco"),
    ("04", "Abril"),
    ("05", "Maio"),
    ("06", "Junho"),
    ("07", "Julho"),
    ("08", "Agosto"),
    ("09", "Setembro"),
    ("10", "Outubro"),
    ("11", "Novembro"),
    ("12", "Dezembro"),
]

_COLUNAS_COMISSAO = [
    ("numero", "Numero", 90, "center"),
    ("data_pedido", "Data Pedido", 100, "center"),
    ("cliente", "Cliente", 240, "w"),
    ("vendedor", "Vendedor", 120, "center"),
    ("cidade", "Cidade", 140, "w"),
    ("uf", "UF", 55, "center"),
    ("valor_total", "Valor Pedido", 120, "center"),
    ("percentual", "Comissao %", 100, "center"),
    ("valor_comissao", "Valor Comissao", 130, "center"),
    ("cnpj", "CNPJ", 140, "center"),
    ("telefone", "Telefone", 120, "center"),
    ("cond_pagamento", "Cond. Pagto.", 120, "center"),
    ("prazo_entrega", "Prazo Entrega", 110, "center"),
    ("frete", "Frete", 170, "w"),
    ("transportadora", "Transportadora", 150, "w"),
    ("planilha", "Planilha", 120, "center"),
]


class ComissaoPageMixin:
    def _build_comissao_page(self):
        page = criar_pagina(self.content)

        header = criar_header(
            page,
            "Comissao",
            "Acompanhe pedidos fechados e previsao de comissao por mes.",
        )
        header.pack(fill="x", pady=(0, 10))

        filtros = criar_card(page, "Filtros")
        filtros.pack(fill="x", pady=(0, 10))

        row = ctk.CTkFrame(filtros, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=(12, 12))

        ctk.CTkLabel(row, text="Mes:", width=40, anchor="w").pack(side="left")
        meses_values = [f"{codigo} - {nome}" for codigo, nome in _MESES]
        self._com_mes = ctk.CTkComboBox(row, values=meses_values, width=140, state="readonly")
        self._com_mes.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(row, text="Ano:", width=40, anchor="w").pack(side="left")
        anos = self.db.relatorio_comissao_anos()
        ano_atual = datetime.now().year
        if ano_atual not in anos:
            anos = [ano_atual] + anos
        anos = [str(ano) for ano in sorted(set(anos), reverse=True)] or [str(ano_atual)]
        self._com_ano = ctk.CTkComboBox(row, values=anos, width=90, state="readonly")
        self._com_ano.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(row, text="Vendedor:", width=70, anchor="w").pack(side="left")
        vendedores = ["Todos"] + self.db.relatorio_vendedores_distintos()
        self._com_vendedor = ctk.CTkComboBox(row, values=vendedores, width=160, state="readonly")
        self._com_vendedor.pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            row,
            text="Buscar",
            width=110,
            fg_color=cfg.COR_VERDE_SEC,
            hover_color=cfg.COR_VERDE_SEC_HOVER,
            command=self._comissao_carregar,
        ).pack(side="right")

        row_edit = ctk.CTkFrame(filtros, fg_color="transparent")
        row_edit.pack(fill="x", padx=15, pady=(0, 12))

        ctk.CTkLabel(
            row_edit,
            text="Comissao do pedido selecionado (%):",
            width=210,
            anchor="w",
        ).pack(side="left")
        self._com_percentual = ctk.CTkEntry(row_edit, width=90, placeholder_text="3")
        self._com_percentual.pack(side="left", padx=(0, 10))
        self._com_percentual.bind("<Return>", lambda _e: self._comissao_salvar_percentual())

        ctk.CTkButton(
            row_edit,
            text="Salvar %",
            width=110,
            fg_color=cfg.COR_PRIMARIA,
            hover_color=cfg.COR_PRIMARIA_HOVER,
            command=self._comissao_salvar_percentual,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            row_edit,
            text="Limpar %",
            width=110,
            fg_color=cfg.COR_LARANJA,
            hover_color=cfg.COR_LARANJA_HOVER,
            command=self._comissao_limpar_percentual,
        ).pack(side="left")

        note = ctk.CTkLabel(
            filtros,
            text=(
                "Selecione um pedido na grade para informar a comissao daquele pedido. "
                "O filtro considera a data em que a cotacao virou pedido."
            ),
            font=cfg.FONTE_PEQUENA,
            text_color=cfg.COR_TEXTO_MUTED,
        )
        note.pack(anchor="w", padx=15, pady=(0, 12))

        resumo = ctk.CTkFrame(page, fg_color="transparent")
        resumo.pack(fill="x", pady=(0, 10))
        self._com_resumo_pedidos = self._comissao_card(resumo, "Pedidos no Mes", cfg.COR_INFO)
        self._com_resumo_valor = self._comissao_card(resumo, "Valor Total", cfg.COR_PRIMARIA)
        self._com_resumo_comissionados = self._comissao_card(resumo, "Pedidos c/ %", cfg.COR_LARANJA)
        self._com_resumo_total = self._comissao_card(resumo, "Comissao Total", cfg.COR_VERDE_SEC)

        tabela_card = criar_card(page, "Pedidos do Periodo")
        tabela_card.pack(fill="both", expand=True)

        toolbar = ctk.CTkFrame(tabela_card, fg_color="transparent")
        toolbar.pack(fill="x", padx=15, pady=(10, 4))
        self._com_tree, table = criar_treeview(
            tabela_card,
            _COLUNAS_COMISSAO,
            height=14,
            sort_callback=self._sort_treeview,
            xscroll=True,
        )
        self._com_tree.bind("<<TreeviewSelect>>", lambda _e: self._comissao_on_select())
        ctk.CTkButton(
            toolbar,
            text="Filtro por coluna",
            width=130,
            fg_color=cfg.COR_ROXO,
            hover_color=cfg.COR_ROXO_HOVER,
            command=lambda: self._abrir_filtro_grid(
                self._com_tree,
                _COLUNAS_COMISSAO,
                "Filtrar pedidos para comissao",
            ),
        ).pack(side="right")
        table.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        mes_atual = datetime.now().strftime("%m")
        for codigo, nome in _MESES:
            if codigo == mes_atual:
                self._com_mes.set(f"{codigo} - {nome}")
                break
        self._com_ano.set(str(ano_atual))
        self._com_vendedor.set("Todos")
        self._comissao_carregar()

    def _comissao_card(self, parent, titulo, cor):
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=cfg.CORNER_RADIUS_CARD,
            border_width=2,
            border_color=cor,
        )
        card.pack(side="left", fill="x", expand=True, padx=3)
        ctk.CTkLabel(
            card,
            text=titulo,
            font=cfg.FONTE_MINI,
            text_color=cfg.COR_TEXTO_MUTED,
        ).pack(padx=10, pady=(8, 0))
        valor = ctk.CTkLabel(
            card,
            text="-",
            font=cfg.FONTE_NORMAL_BOLD,
            text_color=cor,
        )
        valor.pack(padx=10, pady=(0, 8))
        return valor

    def _comissao_percentual_fracao(self):
        valor = parse_float(self._com_percentual.get().strip(), default=0.0)
        if valor < 0:
            raise ValueError("O percentual de comissao nao pode ser negativo.")
        return valor / 100.0

    def _comissao_percentual_item(self, pedido):
        return float(pedido.get("comissao_percentual", 0) or 0)

    def _comissao_valor_item(self, pedido):
        return float(pedido.get("valor_total", 0) or 0) * (self._comissao_percentual_item(pedido) / 100.0)

    def _comissao_pedido_selecionado_id(self):
        sel = self._com_tree.selection()
        if not sel:
            return None
        try:
            return int(sel[0])
        except (TypeError, ValueError):
            return None

    def _comissao_on_select(self):
        pedido_id = self._comissao_pedido_selecionado_id()
        if not pedido_id:
            return
        pedido = getattr(self, "_com_pedidos_map", {}).get(pedido_id)
        if not pedido:
            return
        percentual = self._comissao_percentual_item(pedido)
        self._com_percentual.delete(0, "end")
        if percentual:
            self._com_percentual.insert(0, f"{percentual:.2f}".replace(".", ","))

    def _comissao_salvar_percentual(self):
        pedido_id = self._comissao_pedido_selecionado_id()
        if not pedido_id:
            messagebox.showwarning("Aviso", "Selecione um pedido na grade para salvar a comissao.")
            return
        percentual = parse_float(self._com_percentual.get().strip(), default=0.0)
        if percentual < 0:
            messagebox.showwarning("Aviso", "O percentual de comissao nao pode ser negativo.")
            return
        try:
            self.db.atualizar_comissao_percentual(pedido_id, percentual)
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao salvar a comissao do pedido:\n{e}")
            return
        self._comissao_carregar(selecionar_id=pedido_id)

    def _comissao_limpar_percentual(self):
        pedido_id = self._comissao_pedido_selecionado_id()
        if not pedido_id:
            messagebox.showwarning("Aviso", "Selecione um pedido na grade para limpar a comissao.")
            return
        self._com_percentual.delete(0, "end")
        try:
            self.db.atualizar_comissao_percentual(pedido_id, 0)
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao limpar a comissao do pedido:\n{e}")
            return
        self._comissao_carregar(selecionar_id=pedido_id)

    def _comissao_carregar(self, selecionar_id=None):
        try:
            mes = int(self._com_mes.get().split(" - ")[0])
            ano = int(self._com_ano.get().strip())
        except Exception:
            messagebox.showwarning("Aviso", "Selecione mes e ano validos para calcular a comissao.")
            return

        if selecionar_id is None:
            self._com_percentual.delete(0, "end")

        vendedor = self._com_vendedor.get().strip()
        if vendedor == "Todos":
            vendedor = None

        try:
            pedidos = self.db.relatorio_comissao_pedidos(ano, mes, vendedor=vendedor)
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao carregar pedidos para comissao:\n{e}")
            return

        self._com_pedidos_map = {int(p["id"]): p for p in pedidos}
        total_valor = sum(float(p.get("valor_total", 0) or 0) for p in pedidos)
        total_comissao = sum(self._comissao_valor_item(p) for p in pedidos)
        pedidos_com_comissao = sum(1 for p in pedidos if self._comissao_percentual_item(p) > 0)

        self._com_resumo_pedidos.configure(text=str(len(pedidos)))
        self._com_resumo_valor.configure(text=fmt_money(total_valor))
        self._com_resumo_comissionados.configure(text=f"{pedidos_com_comissao}/{len(pedidos)}")
        self._com_resumo_total.configure(text=fmt_money(total_comissao))

        preencher_tree_simples(
            self._com_tree,
            pedidos,
            colunas_fn=lambda pedido: (
                pedido.get("numero", ""),
                formatar_data(pedido.get("data_pedido")),
                pedido.get("razao_social", ""),
                pedido.get("vendedor", "") or "",
                pedido.get("cidade", "") or "",
                pedido.get("uf", "") or "",
                fmt_money(float(pedido.get("valor_total", 0) or 0)),
                f"{self._comissao_percentual_item(pedido):.2f}".replace(".", ",") + "%",
                fmt_money(self._comissao_valor_item(pedido)),
                pedido.get("cnpj", ""),
                pedido.get("telefone", ""),
                pedido.get("cond_pagamento", "") or "",
                pedido.get("prazo_entrega", "") or "",
                pedido.get("frete", "") or "",
                pedido.get("transportadora", "") or "",
                pedido.get("planilha", "") or "",
            ),
            iid_fn=lambda pedido: pedido.get("id"),
        )
        if selecionar_id is not None and str(selecionar_id) in self._com_tree.get_children():
            self._com_tree.selection_set(str(selecionar_id))
            self._com_tree.focus(str(selecionar_id))
            self._com_tree.see(str(selecionar_id))
