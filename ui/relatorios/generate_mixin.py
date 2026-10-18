# -*- coding: utf-8 -*-
"""Monta o relatorio (resumo + graficos) a partir dos filtros."""

from collections import Counter
from datetime import datetime

import customtkinter as ctk

import config as cfg


class RelatoriosGenerateMixin:
    @staticmethod
    def _rel_normalizar_status(status):
        status_norm = (status or "").strip().lower()
        if status_norm in {"", "concluida", "rascunho"}:
            return "pendente"
        return status_norm

    def _rel_gerar(self):
        for w in self._rel_content.winfo_children():
            w.destroy()
        self._rel_canvas_widgets.clear()

        data_ini, data_fim, vendedor, planilha, cliente, agrupamento = self._rel_coletar_filtros()
        cotacoes = self.db.relatorio_cotacoes(
            data_ini, data_fim, vendedor, planilha, cliente,
        )
        self._rel_cotacoes = cotacoes

        if not cotacoes:
            ctk.CTkLabel(
                self._rel_content,
                text="Nenhuma cotacao encontrada com os filtros selecionados.",
                font=cfg.FONTE_NORMAL,
                text_color=cfg.COR_TEXTO_MUTED,
            ).pack(pady=40)
            return

        stats = self._rel_computar_stats(cotacoes)
        self._rel_stats = stats

        self._rel_build_resumo_from_stats(cotacoes, stats)
        self._rel_build_charts(stats, agrupamento=agrupamento)

    def _rel_build_charts(self, stats, agrupamento="mensal"):
        charts_frame = ctk.CTkFrame(self._rel_content, fg_color="transparent")
        charts_frame.pack(fill="x", padx=0, pady=(10, 0))
        charts_frame.columnconfigure(0, weight=1)
        charts_frame.columnconfigure(1, weight=1)

        self._rel_chart_pizza(
            charts_frame,
            "Cotacoes por Status",
            stats["status_count"],
            row=0,
            col=0,
            colors={
                "pendente": "#9aa0a6",
                "pedido": cfg.COR_VERDE_SEC,
                "cancelada": cfg.COR_PERIGO,
            },
        )

        top_clientes = dict(stats["clientes_count"].most_common(8))
        self._rel_chart_barras_h(
            charts_frame,
            "Top Clientes (mais cotacoes)",
            top_clientes,
            row=0,
            col=1,
            color=cfg.COR_INFO,
        )

        self._rel_chart_barras(
            charts_frame,
            "Cotacoes por Vendedor",
            stats["vend_count"],
            row=1,
            col=0,
            color=cfg.COR_PRIMARIA,
        )

        self._rel_chart_barras(
            charts_frame,
            "Cotacoes por Planilha",
            stats["plan_count"],
            row=1,
            col=1,
            color=cfg.COR_ROXO,
        )

        top_pedidos = dict(stats["clientes_pedido"].most_common(8))
        if top_pedidos:
            self._rel_chart_barras_h(
                charts_frame,
                "Top Clientes (mais pedidos fechados)",
                top_pedidos,
                row=2,
                col=0,
                color=cfg.COR_VERDE_SEC,
            )
            empty = ctk.CTkFrame(charts_frame, fg_color="transparent")
            empty.grid(row=2, column=1, sticky="nsew", padx=5, pady=5)

        linha_data = stats["dias_sorted"] if agrupamento == "diario" else stats["meses_sorted"]
        linha_titulo = "Cotacoes por Dia" if agrupamento == "diario" else "Cotacoes por Mes"
        if linha_data:
            self._rel_chart_linha(
                charts_frame,
                linha_titulo,
                linha_data,
                row=3,
                col=0,
                colspan=2,
            )

    @staticmethod
    def _rel_computar_stats(cotacoes):
        """Processa todos os dados em uma unica passagem."""
        status_count = Counter()
        clientes_count = Counter()
        vend_count = Counter()
        plan_count = Counter()
        clientes_pedido = Counter()
        dias = {}
        meses = {}
        valor_total = 0.0
        pedidos = 0
        pendentes = 0
        canceladas = 0

        for c in cotacoes:
            status = RelatoriosGenerateMixin._rel_normalizar_status(c.get("status"))
            status_count[status] += 1

            if status == "pedido":
                pedidos += 1
            elif status == "pendente":
                pendentes += 1
            elif status == "cancelada":
                canceladas += 1

            valor_cotacao = float(c.get("valor_total", 0) or 0)
            valor_total += valor_cotacao

            razao = (c.get("razao_social") or "").strip() or "Nao informado"
            clientes_count[razao] += 1
            if status == "pedido":
                clientes_pedido[razao] += 1

            vend_count[c.get("vendedor") or "Nao informado"] += 1
            plan_count[c.get("planilha") or "Nao informada"] += 1

            created = c.get("created_at")
            if created:
                try:
                    dt = (
                        created
                        if not isinstance(created, str)
                        else datetime.strptime(created.split(" ")[0], "%Y-%m-%d")
                    )
                    chave_dia = dt.strftime("%d/%m/%Y")
                    chave = dt.strftime("%m/%Y")
                    dias[chave_dia] = dias.get(chave_dia, 0) + 1
                    meses[chave] = meses.get(chave, 0) + 1
                except (ValueError, TypeError, AttributeError):
                    pass

        dias_sorted = dict(
            sorted(dias.items(), key=lambda x: datetime.strptime(x[0], "%d/%m/%Y")),
        ) if dias else {}
        meses_sorted = dict(
            sorted(meses.items(), key=lambda x: datetime.strptime(x[0], "%m/%Y")),
        ) if meses else {}

        return {
            "status_count": status_count,
            "clientes_count": clientes_count,
            "vend_count": vend_count,
            "plan_count": plan_count,
            "clientes_pedido": clientes_pedido,
            "dias_sorted": dias_sorted,
            "meses_sorted": meses_sorted,
            "valor_total": valor_total,
            "pedidos": pedidos,
            "pendentes": pendentes,
            "canceladas": canceladas,
        }
