# -*- coding: utf-8 -*-
"""Embute figuras matplotlib na árvore CTk."""

import customtkinter as ctk

import config as cfg
from ui.relatorios.constants import CHART_PALETTE
from ui.relatorios import lazy_loaders


class RelatoriosChartsMixin:
    def _rel_embed_chart(self, parent, fig, row, col, colspan=1):
        frame = ctk.CTkFrame(parent, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        frame.grid(
            row=row, column=col, columnspan=colspan, sticky="nsew", padx=5, pady=5,
        )
        parent.rowconfigure(row, weight=0)
        canvas = lazy_loaders.FigureCanvasTkAgg(fig, master=frame)
        canvas.draw()
        widget = canvas.get_tk_widget()
        widget.pack(fill="both", expand=True, padx=5, pady=5)
        self._rel_canvas_widgets.append(canvas)

    def _rel_chart_pizza(self, parent, titulo, data, row, col, colors=None):
        if not data:
            return
        fig = lazy_loaders.Figure(figsize=(4.5, 3.2), dpi=100, facecolor="white")
        ax = fig.add_subplot(111)
        labels = list(data.keys())
        values = list(data.values())
        if colors:
            c = [colors.get(l, "#adb5bd") for l in labels]
        else:
            c = CHART_PALETTE[: len(labels)]
        labels_fmt = [f"{l.capitalize()}\n({v})" for l, v in zip(labels, values)]
        ax.pie(
            values,
            labels=labels_fmt,
            colors=c,
            autopct="%1.0f%%",
            startangle=90,
            textprops={"fontsize": 8},
        )
        ax.set_title(titulo, fontsize=11, fontweight="bold", pad=10)
        fig.tight_layout()
        self._rel_embed_chart(parent, fig, row, col)

    def _rel_chart_barras(self, parent, titulo, data, row, col, color=None):
        if not data:
            return
        if color is None:
            color = cfg.COR_INFO
        fig = lazy_loaders.Figure(figsize=(4.5, 3.2), dpi=100, facecolor="white")
        ax = fig.add_subplot(111)
        labels = list(data.keys())
        values = list(data.values())
        bars = ax.bar(range(len(labels)), values, color=color, width=0.6)
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(
            [self._rel_truncar(l, 12) for l in labels],
            fontsize=7,
            rotation=30,
            ha="right",
        )
        ax.set_title(titulo, fontsize=11, fontweight="bold", pad=10)
        ax.set_ylabel("Qtd", fontsize=8)
        for bar, v in zip(bars, values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.2,
                str(v),
                ha="center",
                va="bottom",
                fontsize=8,
                fontweight="bold",
            )
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()
        self._rel_embed_chart(parent, fig, row, col)

    def _rel_chart_barras_h(self, parent, titulo, data, row, col, color=None):
        if not data:
            return
        if color is None:
            color = cfg.COR_INFO
        fig = lazy_loaders.Figure(figsize=(4.5, 3.2), dpi=100, facecolor="white")
        ax = fig.add_subplot(111)
        labels = [self._rel_truncar(l, 25) for l in list(data.keys())]
        values = list(data.values())
        y_pos = range(len(labels))
        bars = ax.barh(y_pos, values, color=color, height=0.6)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, fontsize=7)
        ax.set_title(titulo, fontsize=11, fontweight="bold", pad=10)
        ax.invert_yaxis()
        for bar, v in zip(bars, values):
            ax.text(
                bar.get_width() + 0.1,
                bar.get_y() + bar.get_height() / 2,
                str(v),
                ha="left",
                va="center",
                fontsize=8,
                fontweight="bold",
            )
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()
        self._rel_embed_chart(parent, fig, row, col)

    def _rel_chart_linha(self, parent, titulo, data, row, col, colspan=1):
        if not data:
            return
        fig = lazy_loaders.Figure(figsize=(9.5, 3), dpi=100, facecolor="white")
        ax = fig.add_subplot(111)
        labels = list(data.keys())
        values = list(data.values())
        ax.plot(
            labels, values, color=cfg.COR_PRIMARIA, marker="o", linewidth=2, markersize=5,
        )
        ax.fill_between(range(len(labels)), values, alpha=0.1, color=cfg.COR_PRIMARIA)
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, fontsize=8, rotation=30, ha="right")
        ax.set_title(titulo, fontsize=11, fontweight="bold", pad=10)
        ax.set_ylabel("Qtd", fontsize=8)
        for i, v in enumerate(values):
            ax.text(i, v + 0.3, str(v), ha="center", fontsize=8, fontweight="bold")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()
        self._rel_embed_chart(parent, fig, row, col, colspan)
