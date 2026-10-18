# -*- coding: utf-8 -*-
"""Seleção de categoria: popup com treeview navegável."""

from __future__ import annotations

import logging
import tkinter as tk
from tkinter import ttk, messagebox

import customtkinter as ctk

import config as cfg
from ui.components import ScrollablePageShell

log = logging.getLogger(__name__)


class ProdutosCategoriaPickerMixin:
    def _prod_aplicar_categoria_do_produto(self, produto: dict):
        if not hasattr(self, "_prod_cat_display"):
            return
        cid = produto.get("categoria_id")
        if cid:
            self.prod_categoria_id = int(cid)
            try:
                path = self.db.categoria_produto_caminho(int(cid)) or str(cid)
            except Exception as e:
                log.error("Falha ao obter caminho da categoria %s: %s", cid, e)
                path = str(cid)
            self._prod_cat_display.configure(text=path)
        else:
            self._prod_cat_limpar()

    def _build_prod_categoria_bloco_step1(self):
        ctk.CTkLabel(
            self.prod_step1, text="Categoria:", anchor="w",
        ).grid(row=2, column=0, sticky="nw", pady=(8, 0))

        box = ctk.CTkFrame(self.prod_step1, fg_color="transparent")
        box.grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=(8, 0))

        self.prod_categoria_id = None

        # Display da categoria selecionada
        display_frame = ctk.CTkFrame(
            box, fg_color=cfg.COR_FUNDO_ELEVADO,
            corner_radius=cfg.CORNER_RADIUS_SM,
            border_width=1, border_color=cfg.COR_BORDA,
        )
        display_frame.pack(fill="x")

        self._prod_cat_display = ctk.CTkLabel(
            display_frame, text="Nenhuma categoria selecionada",
            font=cfg.FONTE_PEQUENA, text_color=cfg.COR_TEXTO_MUTED,
            anchor="w",
        )
        self._prod_cat_display.pack(side="left", padx=12, pady=8, fill="x", expand=True)

        ctk.CTkButton(
            display_frame, text="Selecionar", width=90,
            fg_color=cfg.COR_INFO, hover_color=cfg.COR_INFO_HOVER,
            font=cfg.FONTE_PEQUENA,
            command=self._prod_cat_abrir_popup,
        ).pack(side="right", padx=(0, 4), pady=4)

        ctk.CTkButton(
            display_frame, text="✕", width=32,
            fg_color=cfg.COR_SECUNDARIA, hover_color=cfg.COR_SECUNDARIA_HOVER,
            font=cfg.FONTE_PEQUENA,
            command=self._prod_cat_limpar,
        ).pack(side="right", padx=(0, 4), pady=4)

    def _prod_cat_limpar(self):
        self.prod_categoria_id = None
        if hasattr(self, "_prod_cat_display"):
            self._prod_cat_display.configure(
                text="Nenhuma categoria selecionada",
                text_color=cfg.COR_TEXTO_MUTED,
            )

    def _prod_cat_abrir_popup(self):
        """Abre popup com treeview das categorias para seleção."""
        win = ctk.CTkToplevel(self)
        win.title("Selecionar Categoria")
        win.geometry("480x420")
        win.transient(self)
        win.grab_set()
        win.resizable(False, False)

        # Header
        header = ctk.CTkFrame(win, fg_color="white", corner_radius=0)
        header.pack(fill="x")
        ctk.CTkLabel(
            header, text="Selecione a categoria",
            font=cfg.FONTE_SUBTITULO,
        ).pack(padx=16, pady=12, anchor="w")
        ctk.CTkLabel(
            header, text="Apenas categorias finais (sem subcategorias) podem ser selecionadas",
            font=cfg.FONTE_MINI, text_color=cfg.COR_TEXTO_MUTED,
        ).pack(padx=16, pady=(0, 10), anchor="w")

        # Treeview
        tree_frame = ctk.CTkFrame(win, fg_color="transparent")
        tree_frame.pack(fill="both", expand=True, padx=16, pady=(10, 0))

        tree = ttk.Treeview(tree_frame, show="tree", height=14, selectmode="browse")
        tree.column("#0", width=420, minwidth=200)
        sb = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        ScrollablePageShell.registrar_scroll_interno(tree)

        # Tag para categorias folha (selecionáveis) vs pai
        tree.tag_configure("folha", foreground="#1a1a2e")
        tree.tag_configure("pai", foreground="#888888")

        # Preencher árvore — carrega tudo em 1 query e monta em memória
        cat_ids = {}  # iid -> cat_id
        try:
            todas = self.db.listar_todas_categorias_produto()
        except Exception as e:
            log.error("Falha ao listar categorias: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar categorias:\n{e}", parent=win)
            todas = []

        # Agrupar por parent_id e detectar quais têm filhos
        por_parent: dict = {}
        tem_filhos_set: set = set()
        for c in todas:
            pid = c.get("parent_id")
            por_parent.setdefault(pid, []).append(c)
            if pid is not None:
                tem_filhos_set.add(pid)

        def preencher(parent_iid, parent_key):
            for ch in por_parent.get(parent_key, []):
                cid = int(ch["id"])
                nome = ch.get("nome", "")
                tem_filhos = cid in tem_filhos_set
                tag = "pai" if tem_filhos else "folha"
                prefix = "📂  " if tem_filhos else "📄  "
                iid = tree.insert(
                    parent_iid, "end", text=f"{prefix}{nome}",
                    tags=(tag,), open=True,
                )
                cat_ids[iid] = cid
                if tem_filhos:
                    preencher(iid, cid)

        preencher("", None)

        # Highlight da categoria atualmente selecionada
        if self.prod_categoria_id:
            for iid, cid in cat_ids.items():
                if cid == self.prod_categoria_id:
                    tree.selection_set(iid)
                    tree.see(iid)
                    break

        # Seleção label
        sel_label = ctk.CTkLabel(
            win, text="", font=cfg.FONTE_PEQUENA, text_color=cfg.COR_INFO,
        )
        sel_label.pack(padx=16, pady=(8, 0), anchor="w")

        def on_select(event=None):
            sel = tree.selection()
            if not sel:
                sel_label.configure(text="")
                return
            iid = sel[0]
            cid = cat_ids.get(iid)
            try:
                is_leaf = cid and not self.db.categoria_produto_tem_filhos(cid)
            except Exception as e:
                log.error("Falha ao verificar subcategorias de %s: %s", cid, e)
                is_leaf = False
            if is_leaf:
                try:
                    path = self.db.categoria_produto_caminho(cid)
                except Exception as e:
                    log.error("Falha ao obter caminho da categoria %s: %s", cid, e)
                    path = str(cid)
                sel_label.configure(text=f"Selecionada: {path}")
            else:
                sel_label.configure(
                    text="⚠ Esta categoria tem subcategorias — selecione uma final",
                    text_color=cfg.COR_AVISO,
                )

        tree.bind("<<TreeviewSelect>>", on_select)

        # Botões
        btn_row = ctk.CTkFrame(win, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=(8, 16))

        def confirmar():
            sel = tree.selection()
            if not sel:
                win.destroy()
                return
            cid = cat_ids.get(sel[0])
            try:
                has_children = cid and self.db.categoria_produto_tem_filhos(cid)
            except Exception as e:
                log.error("Falha ao verificar subcategorias de %s: %s", cid, e)
                messagebox.showerror("Erro", f"Falha ao verificar categoria:\n{e}", parent=win)
                return
            if has_children:
                messagebox.showwarning(
                    "Categoria",
                    "Escolha uma subcategoria final (esta tem subdivisões).",
                    parent=win,
                )
                return
            if cid:
                self.prod_categoria_id = int(cid)
                try:
                    path = self.db.categoria_produto_caminho(cid)
                except Exception as e:
                    log.error("Falha ao obter caminho da categoria %s: %s", cid, e)
                    path = str(cid)
                self._prod_cat_display.configure(
                    text=path, text_color="#1a1a2e",
                )
            win.destroy()

        def limpar_e_fechar():
            self._prod_cat_limpar()
            win.destroy()

        ctk.CTkButton(
            btn_row, text="Confirmar", width=120,
            fg_color=cfg.COR_SUCESSO, hover_color=cfg.COR_SUCESSO_HOVER,
            command=confirmar,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            btn_row, text="Sem categoria", width=120,
            fg_color=cfg.COR_SECUNDARIA, hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=limpar_e_fechar,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            btn_row, text="Cancelar", width=100,
            fg_color=cfg.COR_SECUNDARIA, hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=win.destroy,
        ).pack(side="right")

        # Double-click para confirmar folha
        def on_double(event=None):
            sel = tree.selection()
            if sel:
                cid = cat_ids.get(sel[0])
                try:
                    is_leaf = cid and not self.db.categoria_produto_tem_filhos(cid)
                except Exception as e:
                    log.error("Falha ao verificar subcategorias de %s: %s", cid, e)
                    is_leaf = False
                if is_leaf:
                    confirmar()

        tree.bind("<Double-1>", on_double)

    def _prod_rebuild_categoria_ui_picker(self):
        """Compatibilidade — não precisa mais reconstruir menu."""
        pass
