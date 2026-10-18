# -*- coding: utf-8 -*-
"""Cards de resumo numérico."""

import customtkinter as ctk

import config as cfg
from utils import fmt_money


class RelatoriosResumoMixin:
    def _rel_build_resumo_from_stats(self, cotacoes, stats):
        resumo = ctk.CTkFrame(self._rel_content, fg_color="transparent")
        resumo.pack(fill="x", padx=0, pady=(0, 5))

        total = len(cotacoes)
        top_cliente = stats["clientes_count"].most_common(1)[0] if stats["clientes_count"] else ("N/A", 0)
        top_cliente_pedido = stats["clientes_pedido"].most_common(1)[0] if stats["clientes_pedido"] else ("N/A", 0)
        top_vendedor = stats["vend_count"].most_common(1)[0] if stats["vend_count"] else ("N/A", 0)
        top_planilha = stats["plan_count"].most_common(1)[0] if stats["plan_count"] else ("N/A", 0)

        cards_data = [
            ("Total Cotações", str(total), cfg.COR_INFO),
            ("Valor Total", fmt_money(stats["valor_total"]), cfg.COR_CYAN),
            ("Pedidos Fechados", str(stats["pedidos"]), cfg.COR_VERDE_SEC),
            ("Reprovadas", str(stats.get("canceladas", 0)), cfg.COR_PERIGO),
            ("Pendentes", str(stats["pendentes"]), cfg.COR_AVISO),
            (
                "Top Cotações",
                f"{self._rel_truncar(top_cliente[0], 18)}\n({top_cliente[1]}x)",
                cfg.COR_PRIMARIA,
            ),
            (
                "Top Pedidos",
                f"{self._rel_truncar(top_cliente_pedido[0], 18)}\n"
                f"({top_cliente_pedido[1]}x)",
                "#20c997",
            ),
            ("Top Vendedor", f"{top_vendedor[0]}\n({top_vendedor[1]}x)", cfg.COR_ROXO),
            (
                "Top Planilha",
                f"{self._rel_truncar(top_planilha[0], 18)}\n({top_planilha[1]}x)",
                cfg.COR_LARANJA,
            ),
        ]

        for titulo, valor, cor in cards_data:
            card = ctk.CTkFrame(
                resumo,
                fg_color="white",
                corner_radius=cfg.CORNER_RADIUS_CARD,
                border_width=2,
                border_color=cor,
            )
            card.pack(side="left", fill="x", expand=True, padx=3)
            ctk.CTkLabel(
                card, text=titulo, font=cfg.FONTE_MINI, text_color=cfg.COR_TEXTO_MUTED,
            ).pack(padx=10, pady=(8, 0))
            ctk.CTkLabel(
                card, text=valor, font=cfg.FONTE_NORMAL_BOLD, text_color=cor,
            ).pack(padx=10, pady=(0, 8))

    def _rel_build_resumo(self, cotacoes):
        stats = self._rel_computar_stats(cotacoes)
        self._rel_build_resumo_from_stats(cotacoes, stats)

    def _rel_truncar(self, txt, max_len):
        if not txt:
            return "N/A"
        return txt[:max_len] + "..." if len(txt) > max_len else txt
