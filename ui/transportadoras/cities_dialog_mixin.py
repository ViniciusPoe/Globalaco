# -*- coding: utf-8 -*-
"""Janela de cidades atendidas da transportadora."""

from tkinter import messagebox

import customtkinter as ctk

import config as cfg
from database.transportadoras_repo import normalizar_lista_cidades
from ui.components import (
    criar_botoes,
    criar_campo,
    criar_dialog,
    criar_treeview,
    obter_selecionado_tree,
    preencher_tree_simples,
)


class TransportadorasCitiesDialogMixin:
    def _abrir_janela_cidades_transportadora(
        self,
        parent,
        transportadora_id,
        transportadora_nome,
    ):
        win = criar_dialog(parent, f"Cidades - {transportadora_nome}", 680, 520)

        header = ctk.CTkFrame(win, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        header.pack(fill="x", padx=20, pady=(20, 10))
        ctk.CTkLabel(
            header,
            text=f"Cidades de {transportadora_nome}",
            font=cfg.FONTE_SUBTITULO_G,
        ).pack(anchor="w", padx=15, pady=10)

        add_frame = ctk.CTkFrame(win, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        add_frame.pack(fill="x", padx=20, pady=(0, 10))

        row = ctk.CTkFrame(add_frame, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=10)
        cidade_entry = criar_campo(
            row,
            "Cidade:",
            width=340,
            placeholder="Ex.: Fortaleza",
            label_width=60,
        )

        grid_frame = ctk.CTkFrame(win, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        grid_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        colunas = [
            ("id", "ID", 60, "center"),
            ("cidade", "Cidade", 420, "w"),
        ]
        city_tree, table = criar_treeview(grid_frame, colunas, height=12)

        filtro_row = ctk.CTkFrame(grid_frame, fg_color="transparent")
        filtro_row.pack(fill="x", padx=15, pady=(8, 4))
        ctk.CTkButton(
            filtro_row,
            text="Filtro por coluna",
            width=130,
            fg_color=cfg.COR_ROXO,
            hover_color=cfg.COR_ROXO_HOVER,
            command=lambda: self._abrir_filtro_grid(
                city_tree,
                colunas,
                "Filtrar cidades",
            ),
        ).pack(side="right")
        table.pack(fill="both", expand=True, padx=15, pady=(0, 10))

        def carregar():
            cidades = self.db.listar_cidades_transportadora_rows(transportadora_id)
            preencher_tree_simples(
                city_tree,
                cidades,
                colunas_fn=lambda item: (
                    item["id"],
                    item.get("cidade", "") or "",
                ),
            )
            self._transp_carregar_lista()

        def adicionar():
            cidades = normalizar_lista_cidades([cidade_entry.get()])
            if not cidades:
                messagebox.showwarning("Aviso", "Digite a cidade.")
                return
            try:
                self.db.adicionar_cidade_transportadora(transportadora_id, cidades[0])
            except ValueError as e:
                messagebox.showwarning("Aviso", str(e))
                return
            except Exception as e:
                messagebox.showerror("Erro", f"Falha ao adicionar cidade:\n{e}")
                return
            cidade_entry.delete(0, "end")
            carregar()

        def editar():
            cidade_id = obter_selecionado_tree(city_tree)
            if cidade_id is None:
                messagebox.showwarning("Aviso", "Selecione uma cidade para editar.")
                return
            selection = city_tree.selection()
            values = city_tree.item(selection[0], "values")

            edit_win = criar_dialog(win, "Editar Cidade", 420, 180)
            ctk.CTkLabel(
                edit_win,
                text="Cidade:",
                font=cfg.FONTE_LABEL,
            ).pack(anchor="w", padx=20, pady=(20, 5))
            edit_entry = ctk.CTkEntry(edit_win, width=370)
            edit_entry.pack(padx=20)
            edit_entry.insert(0, values[1])

            def salvar():
                cidades = normalizar_lista_cidades([edit_entry.get()])
                if not cidades:
                    messagebox.showwarning("Aviso", "Cidade não pode ficar vazia.")
                    return
                self.db.atualizar_cidade_transportadora(cidade_id, cidades[0])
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
            cidade_id = obter_selecionado_tree(city_tree)
            if cidade_id is None:
                messagebox.showwarning("Aviso", "Selecione uma cidade para remover.")
                return
            if not messagebox.askyesno(
                "Confirmação",
                "Deseja remover esta cidade?",
            ):
                return
            self.db.remover_cidade_transportadora(cidade_id)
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
