# -*- coding: utf-8 -*-
"""Diálogos auxiliares da importação."""

import logging
from tkinter import messagebox

import customtkinter as ctk

import config as cfg
from config import UNIDADES
from utils import parse_float_strict

log = logging.getLogger(__name__)


class ImportacaoDialogMixin:
    def _dialog_cadastrar_produto_rapido(
        self,
        nome_sugerido,
        bitola_sugerida,
        grau=None,
    ):
        self._cadastro_rapido_result = None

        win = ctk.CTkToplevel(self)
        win.title("Cadastrar produto")
        win.geometry("420x260")
        win.transient(self)
        win.grab_set()

        frame = ctk.CTkFrame(win, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(frame, text="Nome do produto:", anchor="w").pack(
            fill="x",
            padx=15,
            pady=(15, 2),
        )
        nome_entry = ctk.CTkEntry(frame, width=360)
        nome_entry.pack(fill="x", padx=15, pady=(0, 10))
        nome_entry.insert(0, (nome_sugerido or "").strip())
        if grau:
            nome_entry.insert("end", f" {grau}°")

        ctk.CTkLabel(frame, text="Bitola (opcional):", anchor="w").pack(
            fill="x",
            padx=15,
            pady=(5, 2),
        )
        bitola_entry = ctk.CTkEntry(frame, width=120)
        bitola_entry.pack(fill="x", padx=15, pady=(0, 10))
        bitola_entry.insert(0, bitola_sugerida or "")

        ctk.CTkLabel(frame, text="Unidade:", anchor="w").pack(
            fill="x",
            padx=15,
            pady=(5, 2),
        )
        unidade_cb = ctk.CTkComboBox(frame, values=UNIDADES, width=80)
        unidade_cb.pack(anchor="w", padx=15, pady=(0, 10))
        unidade_cb.set("UN")

        ctk.CTkLabel(frame, text="Preço unitário:", anchor="w").pack(
            fill="x",
            padx=15,
            pady=(5, 2),
        )
        preco_entry = ctk.CTkEntry(frame, width=120, placeholder_text="0,00")
        preco_entry.pack(anchor="w", padx=15, pady=(0, 15))

        def salvar():
            nome = nome_entry.get().strip()
            if not nome:
                messagebox.showwarning(
                    "Aviso",
                    "Informe o nome do produto.",
                    parent=win,
                )
                return

            bitola = bitola_entry.get().strip()
            unidade = unidade_cb.get() or "UN"
            try:
                preco = parse_float_strict(preco_entry.get())
            except ValueError:
                messagebox.showwarning("Aviso", "Preço inválido.", parent=win)
                return

            try:
                pid = self.db.adicionar_produto(nome, bitola, unidade, preco)
                self._cadastro_rapido_result = self.db.obter_produto(pid)
            except Exception as e:
                log.exception("Falha ao cadastrar produto rápido")
                messagebox.showerror(
                    "Erro",
                    f"Falha ao cadastrar produto:\n{e}",
                    parent=win,
                )
                return
            win.destroy()

        btn_row = ctk.CTkFrame(frame, fg_color="transparent")
        btn_row.pack(fill="x", padx=15, pady=(5, 15))
        ctk.CTkButton(
            btn_row,
            text="Salvar",
            fg_color=cfg.COR_SUCESSO,
            hover_color=cfg.COR_SUCESSO_HOVER,
            command=salvar,
        ).pack(side="left", padx=(0, 10))
        ctk.CTkButton(
            btn_row,
            text="Cancelar",
            fg_color=cfg.COR_SECUNDARIA,
            hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=win.destroy,
        ).pack(side="left")

        win.wait_window()
        return self._cadastro_rapido_result
