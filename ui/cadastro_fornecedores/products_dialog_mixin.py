# -*- coding: utf-8 -*-
"""Janela de produtos vinculados ao fornecedor."""

from tkinter import messagebox

import customtkinter as ctk

import config as cfg
from ui.cadastro_fornecedores.constants import COLUNAS_PRODUTOS
from ui.components import (
    criar_botoes,
    criar_campo,
    criar_dialog,
    criar_treeview,
    obter_selecionado_tree,
    preencher_tree_simples,
)
from utils import clear_entries


class CadastroFornecedoresProductsDialogMixin:
    def _abrir_janela_produtos_fornecedor(self, parent, fornecedor_id, fornecedor_nome):
        win = criar_dialog(parent, f"Produtos - {fornecedor_nome}", 750, 550)

        header = ctk.CTkFrame(win, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        header.pack(fill="x", padx=20, pady=(20, 10))
        ctk.CTkLabel(
            header,
            text=f"Produtos de {fornecedor_nome}",
            font=cfg.FONTE_SUBTITULO_G,
        ).pack(anchor="w", padx=15, pady=10)

        add_frame = ctk.CTkFrame(win, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        add_frame.pack(fill="x", padx=20, pady=(0, 10))

        row = ctk.CTkFrame(add_frame, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=10)
        prod_desc = criar_campo(
            row,
            "Descrição:",
            width=420,
            placeholder="Descrição do produto",
            label_width=70,
        )

        grid_frame = ctk.CTkFrame(win, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        grid_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        prod_tree, table = criar_treeview(grid_frame, COLUNAS_PRODUTOS, height=12)
        pf = ctk.CTkFrame(grid_frame, fg_color="transparent")
        pf.pack(fill="x", padx=15, pady=(8, 4))
        ctk.CTkButton(
            pf,
            text="Filtro por coluna",
            width=130,
            fg_color=cfg.COR_ROXO,
            hover_color=cfg.COR_ROXO_HOVER,
            command=lambda: self._abrir_filtro_grid(
                prod_tree,
                COLUNAS_PRODUTOS,
                "Filtrar produtos",
            ),
        ).pack(side="right")
        table.pack(fill="both", expand=True, padx=15, pady=(0, 10))

        def carregar():
            produtos = self.db.listar_produtos_fornecedor(fornecedor_id)
            prod_tree.delete(*prod_tree.get_children())
            for idx, prod in enumerate(produtos, start=1):
                iid = str(prod["id"])
                prod_tree.insert("", "end", iid=iid, values=(idx, prod["descricao"]))

        def adicionar():
            descricao = prod_desc.get().strip()
            if not descricao:
                messagebox.showwarning("Aviso", "Digite a descrição do produto.")
                return
            self.db.adicionar_produto_fornecedor(fornecedor_id, descricao)
            clear_entries(prod_desc)
            carregar()

        def editar():
            produto_id = obter_selecionado_tree(prod_tree)
            if produto_id is None:
                messagebox.showwarning("Aviso", "Selecione um produto para editar.")
                return

            selection = prod_tree.selection()
            values = prod_tree.item(selection[0], "values")
            edit_win = criar_dialog(win, "Editar Produto", 420, 150)

            ctk.CTkLabel(edit_win, text="Descrição:", font=cfg.FONTE_LABEL).pack(
                anchor="w",
                padx=20,
                pady=(20, 5),
            )
            edit_desc = ctk.CTkEntry(edit_win, width=370)
            edit_desc.pack(padx=20)
            edit_desc.insert(0, values[1])

            def salvar():
                descricao = edit_desc.get().strip()
                if not descricao:
                    messagebox.showwarning(
                        "Aviso",
                        "Descrição não pode ficar vazia.",
                    )
                    return
                self.db.atualizar_produto_fornecedor(produto_id, descricao)
                edit_win.destroy()
                carregar()

            ctk.CTkButton(
                edit_win,
                text="Salvar",
                fg_color=cfg.COR_SUCESSO,
                hover_color=cfg.COR_SUCESSO_HOVER,
                command=salvar,
            ).pack(pady=15)

        def remover():
            produto_id = obter_selecionado_tree(prod_tree)
            if produto_id is None:
                messagebox.showwarning("Aviso", "Selecione um produto para remover.")
                return
            if not messagebox.askyesno(
                "Confirmação",
                "Deseja remover este produto?",
            ):
                return
            self.db.remover_produto_fornecedor(produto_id)
            carregar()

        btn_frame = criar_botoes(
            grid_frame,
            [
                ("Cadastrar", 110, cfg.COR_SUCESSO, cfg.COR_SUCESSO_HOVER, adicionar),
                ("Editar", 100, cfg.COR_LARANJA, cfg.COR_LARANJA_HOVER, editar),
                ("Remover", 100, cfg.COR_PERIGO, cfg.COR_PERIGO_HOVER, remover),
            ],
        )
        btn_frame.pack(fill="x", padx=15, pady=(0, 10))

        carregar()
