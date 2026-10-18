# -*- coding: utf-8 -*-
"""Montagem do passo 2 (preços por bitola)."""

from tkinter import messagebox

import customtkinter as ctk

import config as cfg
from config import BITOLAS


class ProdutosPrecosMixin:
    def _preparar_passo_precos(self, preco_inicial=None, bitola_preco_map=None):
        nome = (
            self.prod_nome_entry.get().strip()
            if hasattr(self, "prod_nome_entry")
            else ""
        )
        if not nome:
            messagebox.showwarning("Aviso", "Informe o nome do produto.")
            return
        if bitola_preco_map is not None:
            selecionadas = sorted(
                bitola_preco_map.keys(),
                key=lambda b: BITOLAS.index(b) if b in BITOLAS else len(BITOLAS),
            )
        else:
            selecionadas = []
            for cb in self.prod_bitola_checks:
                if cb.get():
                    selecionadas.append(cb.cget("text"))
            if getattr(self, "prod_sem_bitola_cb", None) and self.prod_sem_bitola_cb.get():
                selecionadas.append("")
        if not selecionadas:
            messagebox.showwarning(
                "Aviso",
                "Selecione ao menos uma bitola ou 'Sem bitola'.",
            )
            return
        reducao_simples = (
            getattr(self, "prod_reducao_simples_check", None)
            and self.prod_reducao_simples_check.get()
        )
        if reducao_simples and len(selecionadas) == 2:
            idx0 = BITOLAS.index(selecionadas[0]) if selecionadas[0] in BITOLAS else -1
            idx1 = BITOLAS.index(selecionadas[1]) if selecionadas[1] in BITOLAS else -1
            maior = selecionadas[0] if idx0 > idx1 else selecionadas[1]
            menor = selecionadas[1] if idx0 > idx1 else selecionadas[0]
            selecionadas = [maior]
            self._reducao_simples_menor = menor
        for w in self.prod_step2.winfo_children():
            w.destroy()
        self.prod_preco_entries = {}
        titulo_precos = (
            "Defina o preço unitário para cada bitola selecionada:"
            if self.prod_mode != "multi"
            else "Atualize o preço unitário de cada bitola selecionada:"
        )
        if reducao_simples:
            titulo_precos = f"Defina o preço da bitola maior ({selecionadas[0]}):"
        ctk.CTkLabel(
            self.prod_step2, text=titulo_precos, anchor="w",
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        for i, bitola in enumerate(selecionadas, start=1):
            label_bitola = "(sem bitola)" if bitola == "" else bitola
            ctk.CTkLabel(
                self.prod_step2, text=label_bitola, width=80, anchor="w",
            ).grid(row=i, column=0, sticky="w", pady=3)
            entry = ctk.CTkEntry(self.prod_step2, width=120, placeholder_text="0,00")
            if bitola_preco_map is not None:
                preco_val = bitola_preco_map.get(bitola, 0.0)
                entry.insert(0, f"{preco_val:.2f}".replace(".", ","))
            elif preco_inicial is not None and len(selecionadas) == 1:
                entry.insert(0, f"{preco_inicial:.2f}".replace(".", ","))
            entry.grid(row=i, column=1, sticky="w", pady=3, padx=(10, 0))
            self.prod_preco_entries[bitola] = entry
        if self.prod_mode == "multi":
            btn_text = "Salvar alterações de produtos"
        elif self.prod_mode == "editar":
            btn_text = "Salvar alterações"
        else:
            btn_text = "Salvar produtos"
        ctk.CTkButton(
            self.prod_step2,
            text=btn_text,
            fg_color=cfg.COR_SUCESSO,
            hover_color=cfg.COR_SUCESSO_HOVER,
            command=self._salvar_produtos,
        ).grid(
            row=len(selecionadas) + 1,
            column=0,
            columnspan=2,
            pady=(10, 0),
            sticky="e",
        )
