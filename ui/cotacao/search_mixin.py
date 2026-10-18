# -*- coding: utf-8 -*-
"""Autocomplete de produto e troca de representante na tree."""

import tkinter as tk
from tkinter import messagebox

import config as cfg
from ui.components import ScrollablePageShell
from utils import clear_entries, fmt_money, set_entry


class CotacaoSearchMixin:
    _search_after_id = None

    def _on_product_search(self, event=None):
        # Debounce: cancela busca anterior e agenda nova em 250ms
        if self._search_after_id is not None:
            self.after_cancel(self._search_after_id)
        self._search_after_id = self.after(250, self._executar_busca_produto)

    def _executar_busca_produto(self):
        self._search_after_id = None
        termo = self.prod_search.get().strip()
        if not termo:
            self.autocomplete_frame.grid_remove()
            ScrollablePageShell._clear_priority(self.autocomplete_listbox)
            return
        raw = self.db.buscar_produtos(termo)
        prioritario = getattr(self, "fornecedor_prioritario_cb", None)
        prioritario_val = (prioritario.get() or "").strip() if prioritario else ""
        by_key = {}
        for p in raw:
            key = (
                p.get("nome_produto", "").strip(),
                (p.get("bitola") or "").strip(),
            )
            if key not in by_key:
                by_key[key] = []
            by_key[key].append(p)
        self.autocomplete_data = []
        for key, lista in by_key.items():
            preferido = next(
                (
                    x
                    for x in lista
                    if (x.get("fornecedor") or "").strip() == prioritario_val
                ),
                lista[0] if lista else None,
            )
            if preferido:
                self.autocomplete_data.append(preferido)
        self.autocomplete_listbox.delete(0, "end")
        for p in self.autocomplete_data:
            desc = f"{p['nome_produto']} {p.get('bitola', '')}".strip()
            self.autocomplete_listbox.insert(
                "end",
                f"{desc} | {fmt_money(p['preco_unitario'])} | {p['unidade']}",
            )
        if self.autocomplete_data:
            self.autocomplete_frame.grid()
            ScrollablePageShell._set_priority(self.autocomplete_listbox)
        else:
            self.autocomplete_frame.grid_remove()
            ScrollablePageShell._clear_priority(self.autocomplete_listbox)

    def _on_autocomplete_select(self, event=None):
        sel = self.autocomplete_listbox.curselection()
        if not sel:
            return
        p = self.autocomplete_data[sel[0]]
        desc = f"{p['nome_produto']} {p.get('bitola', '')}".strip()
        set_entry(self.prod_search, desc)
        self.prod_unit.set(p["unidade"])
        set_entry(self.prod_price, f"{p['preco_unitario']:.2f}".replace(".", ","))
        self._autocomplete_fornecedor = (p.get("fornecedor") or "").strip()
        self._autocomplete_nome_produto = p.get("nome_produto", "").strip()
        self._autocomplete_bitola = (p.get("bitola") or "").strip()
        self._fornecedor_alternativas = self.db.buscar_fornecedores_produto(
            self._autocomplete_nome_produto,
            self._autocomplete_bitola,
        )
        forn_nomes = [
            (alt.get("fornecedor") or "").strip() or "(sem fornecedor)"
            for alt in self._fornecedor_alternativas
        ]
        self.prod_fornecedor_cb.configure(values=forn_nomes if forn_nomes else [""])
        self.prod_fornecedor_cb.set(
            self._autocomplete_fornecedor
            or (forn_nomes[0] if forn_nomes else "")
        )
        self.autocomplete_frame.grid_remove()
        ScrollablePageShell._clear_priority(self.autocomplete_listbox)

    def _on_autocomplete_hover(self, event):
        if not self.autocomplete_listbox.size():
            return
        index = self.autocomplete_listbox.nearest(event.y)
        if index < 0:
            return
        self.autocomplete_listbox.selection_clear(0, "end")
        self.autocomplete_listbox.selection_set(index)

    def _on_fornecedor_change(self, escolha):
        alternativas = getattr(self, "_fornecedor_alternativas", [])
        if not alternativas:
            return
        escolha_limpa = escolha.strip()
        for alt in alternativas:
            forn = (alt.get("fornecedor") or "").strip() or "(sem fornecedor)"
            if forn == escolha_limpa:
                novo_preco = alt.get("preco_unitario", 0)
                set_entry(self.prod_price, f"{novo_preco:.2f}".replace(".", ","))
                self._autocomplete_fornecedor = (
                    alt.get("fornecedor") or ""
                ).strip()
                break

    def _on_tree_double_click(self, event):
        region = self.items_tree.identify_region(event.x, event.y)
        if region != "cell":
            return
        col_id = self.items_tree.identify_column(event.x)
        if col_id != "#5":
            return
        row_id = self.items_tree.identify_row(event.y)
        if not row_id:
            return
        idx = self.items_tree.index(row_id)
        if idx < 0 or idx >= len(self.cotacao_itens):
            return
        item = self.cotacao_itens[idx]
        nome_prod = item.get("nome_produto", "").strip()
        bitola = item.get("bitola", "").strip()
        if not nome_prod:
            return
        alternativas = self.db.buscar_fornecedores_produto(nome_prod, bitola)
        if len(alternativas) <= 1:
            messagebox.showinfo(
                "Representante",
                "Não há outros representantes cadastrados para este produto.",
            )
            return
        popup = tk.Toplevel(self)
        popup.title("Trocar Fornecedor")
        popup.geometry("350x200")
        popup.resizable(False, False)
        popup.transient(self)
        popup.grab_set()
        tk.Label(
            popup,
            text=f"Representantes para:\n{nome_prod} {bitola}".strip(),
            font=cfg.FONTE_HELPER,
            wraplength=320,
            justify="left",
        ).pack(padx=10, pady=(10, 5))
        frame = tk.Frame(popup)
        frame.pack(fill="both", expand=True, padx=10, pady=5)
        lb = tk.Listbox(frame, font=cfg.FONTE_MINI)
        lb.pack(fill="both", expand=True)
        ScrollablePageShell.registrar_scroll_interno(lb)
        for alt in alternativas:
            forn = (alt.get("fornecedor") or "").strip() or "(sem fornecedor)"
            preco = alt.get("preco_unitario", 0)
            lb.insert("end", f"{forn}  —  {fmt_money(preco)}")
        forn_atual = (item.get("fornecedor") or "").strip()
        for i, alt in enumerate(alternativas):
            if (alt.get("fornecedor") or "").strip() == forn_atual:
                lb.selection_set(i)
                lb.see(i)
                break

        def confirmar():
            sel = lb.curselection()
            if not sel:
                popup.destroy()
                return
            escolhido = alternativas[sel[0]]
            novo_forn = (escolhido.get("fornecedor") or "").strip()
            novo_preco = escolhido.get("preco_unitario", 0)
            item["fornecedor"] = novo_forn
            item["preco_unitario"] = novo_preco
            item["base_preco_unitario"] = novo_preco
            item["preco_total"] = round(item["quantidade"] * novo_preco, 2)
            self._atualizar_tree_itens()
            popup.destroy()

        tk.Button(
            popup,
            text="Confirmar",
            command=confirmar,
            font=cfg.FONTE_MINI,
            bg=cfg.COR_SUCESSO,
            fg="white",
        ).pack(pady=(0, 10))
