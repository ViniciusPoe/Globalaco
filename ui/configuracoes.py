# -*- coding: utf-8 -*-
"""Mixin da tela de Configurações."""

import logging
from tkinter import messagebox

import customtkinter as ctk

import config as cfg
from ui.startup_dialog import aplicar_contexto_sessao, carregar_contexto_disponivel
from utils import clear_entries

log = logging.getLogger(__name__)


class ConfiguracoesPageMixin:
    """Métodos da tela de configurações."""

    def _abrir_configuracoes(self):
        win = ctk.CTkToplevel(self)
        win.title("Configurações")
        win.geometry("920x720")
        win.transient(self)

        main_f = ctk.CTkScrollableFrame(win, fg_color=cfg.COR_FUNDO)
        main_f.pack(fill="both", expand=True, padx=20, pady=20)

        try:
            vendedores_nomes, vendedores_dict, planilhas_nomes, planilhas_dict = (
                carregar_contexto_disponivel(self.db)
            )
        except Exception as e:
            log.error("Falha ao carregar contexto da sessão: %s", e)
            messagebox.showerror(
                "Erro",
                f"Falha ao carregar vendedores/planilhas:\n{e}",
                parent=win,
            )
            return

        contexto_card = ctk.CTkFrame(
            main_f,
            fg_color="white",
            corner_radius=cfg.CORNER_RADIUS_CARD,
            border_width=1,
            border_color=cfg.COR_BORDA,
        )
        contexto_card.pack(fill="x", padx=15, pady=(15, 15))
        ctk.CTkLabel(
            contexto_card,
            text="Sessão atual do sistema",
            font=cfg.FONTE_SUBTITULO,
        ).pack(anchor="w", padx=15, pady=(15, 4))
        ctk.CTkLabel(
            contexto_card,
            text="Troque o vendedor e a planilha atual sem fechar o sistema.",
            font=cfg.FONTE_MINI,
            text_color=cfg.COR_TEXTO_MUTED,
        ).pack(anchor="w", padx=15, pady=(0, 10))

        sessao_row = ctk.CTkFrame(contexto_card, fg_color="transparent")
        sessao_row.pack(fill="x", padx=15, pady=(0, 10))
        ctk.CTkLabel(
            sessao_row, text="Vendedor(a):", width=110, anchor="w",
        ).pack(side="left")
        vendedor_cb = ctk.CTkComboBox(
            sessao_row,
            values=vendedores_nomes,
            state="readonly",
            width=250,
        )
        vendedor_cb.pack(side="left", padx=(0, 20))
        if getattr(self, "vendedor_atual", "") in vendedores_dict:
            vendedor_cb.set(self.vendedor_atual)
        elif vendedores_nomes:
            vendedor_cb.set(vendedores_nomes[0])

        ctk.CTkLabel(
            sessao_row, text="Planilha:", width=80, anchor="w",
        ).pack(side="left")
        planilha_cb = ctk.CTkComboBox(
            sessao_row,
            values=planilhas_nomes,
            state="readonly",
            width=250,
        )
        planilha_cb.pack(side="left")
        if getattr(self, "planilha_nome", "") in planilhas_dict:
            planilha_cb.set(self.planilha_nome)
        elif planilhas_nomes:
            planilha_cb.set(planilhas_nomes[0])

        sessao_info = ctk.CTkLabel(
            contexto_card,
            text=(
                f"Atual: {getattr(self, 'vendedor_atual', '') or 'N/A'} | "
                f"{getattr(self, 'planilha_nome', '') or 'N/A'}"
            ),
            font=cfg.FONTE_PEQUENA,
            text_color=cfg.COR_INFO,
        )
        sessao_info.pack(anchor="w", padx=15, pady=(0, 8))

        def _aplicar_contexto():
            if aplicar_contexto_sessao(
                self,
                vendedor_cb.get(),
                planilha_cb.get(),
                vendedores_dict,
                planilhas_dict,
                parent=win,
            ):
                sessao_info.configure(
                    text=f"Atual: {self.vendedor_atual or 'N/A'} | {self.planilha_nome or 'N/A'}",
                )
                messagebox.showinfo(
                    "Sessão atualizada",
                    "Vendedor e planilha atual foram atualizados.",
                    parent=win,
                )

        sessao_actions = ctk.CTkFrame(contexto_card, fg_color="transparent")
        sessao_actions.pack(fill="x", padx=15, pady=(0, 15))
        ctk.CTkButton(
            sessao_actions,
            text="Aplicar sessão atual",
            fg_color=cfg.COR_SUCESSO,
            hover_color=cfg.COR_SUCESSO_HOVER,
            command=_aplicar_contexto,
        ).pack(side="right")

        ctk.CTkLabel(
            main_f,
            text="Nomenclaturas para importação",
            font=cfg.FONTE_SUBTITULO,
        ).pack(anchor="w", padx=15, pady=(15, 5))
        ctk.CTkLabel(
            main_f,
            text=(
                "Termos que podem aparecer na importação e como reconhecê-los "
                "(ex.: nipel -> niple, joelho -> cotovelo)."
            ),
            font=cfg.FONTE_MINI,
            text_color=cfg.COR_TEXTO_MUTED,
        ).pack(anchor="w", padx=15, pady=(0, 10))

        list_f = ctk.CTkScrollableFrame(
            main_f,
            fg_color="white",
            corner_radius=cfg.CORNER_RADIUS_CARD,
            height=340,
        )
        list_f.pack(fill="x", padx=15, pady=(0, 10))
        list_f.columnconfigure(0, weight=1)
        list_f.columnconfigure(1, weight=1)
        list_f.columnconfigure(2, weight=1)

        def carregar_lista():
            for w in list_f.winfo_children():
                w.destroy()
            try:
                nomenclaturas = self.db.listar_nomenclaturas()
            except Exception as e:
                log.error("Falha ao listar nomenclaturas: %s", e)
                messagebox.showerror(
                    "Erro",
                    f"Falha ao carregar nomenclaturas:\n{e}",
                    parent=win,
                )
                return
            for i, n in enumerate(nomenclaturas):
                termo = n.get("termo", "")
                reconhecer = n.get("reconhecer_como", "")
                ctk.CTkLabel(
                    list_f, text=termo, anchor="w",
                ).grid(row=i, column=0, sticky="ew", padx=5, pady=3)
                ctk.CTkLabel(
                    list_f, text="->", anchor="w",
                ).grid(row=i, column=1, padx=2, pady=3)
                ctk.CTkLabel(
                    list_f, text=reconhecer, anchor="w",
                ).grid(row=i, column=2, sticky="ew", padx=5, pady=3)
                ctk.CTkButton(
                    list_f,
                    text="Remover",
                    width=80,
                    fg_color=cfg.COR_PERIGO,
                    hover_color=cfg.COR_PERIGO_HOVER,
                    command=lambda t=termo: _remover(t),
                ).grid(row=i, column=3, padx=5, pady=3)

        def _remover(termo):
            try:
                self.db.remover_nomenclatura(termo)
            except Exception as e:
                log.error("Falha ao remover nomenclatura: %s", e)
                messagebox.showerror(
                    "Erro",
                    f"Falha ao remover nomenclatura:\n{e}",
                    parent=win,
                )
                return
            carregar_lista()

        def _adicionar():
            a = add_termo.get().strip()
            b = add_reconhecer.get().strip()
            if not a or not b:
                messagebox.showwarning(
                    "Aviso",
                    "Preencha os dois campos.",
                    parent=win,
                )
                return
            try:
                self.db.adicionar_nomenclatura(a, b)
            except Exception as e:
                log.error("Falha ao adicionar nomenclatura: %s", e)
                messagebox.showerror(
                    "Erro",
                    f"Falha ao adicionar nomenclatura:\n{e}",
                    parent=win,
                )
                return
            clear_entries(add_termo, add_reconhecer)
            carregar_lista()

        add_row = ctk.CTkFrame(
            main_f,
            fg_color="white",
            corner_radius=cfg.CORNER_RADIUS_CARD,
            border_width=1,
            border_color=cfg.COR_BORDA,
        )
        add_row.pack(fill="x", padx=15, pady=(0, 15))
        ctk.CTkLabel(
            add_row, text="Nova nomenclatura", font=cfg.FONTE_PEQUENA_BOLD,
        ).pack(anchor="w", padx=15, pady=(12, 8))
        row_inner = ctk.CTkFrame(add_row, fg_color="transparent")
        row_inner.pack(fill="x", padx=15, pady=(0, 12))
        ctk.CTkLabel(
            row_inner, text="Termo:", width=80, anchor="w",
        ).pack(side="left", padx=(0, 5))
        add_termo = ctk.CTkEntry(
            row_inner, width=120, placeholder_text="ex: nipel",
        )
        add_termo.pack(side="left", padx=(0, 15))
        ctk.CTkLabel(
            row_inner, text="Reconhecer como:", width=120, anchor="w",
        ).pack(side="left", padx=(15, 5))
        add_reconhecer = ctk.CTkEntry(
            row_inner, width=120, placeholder_text="ex: niple",
        )
        add_reconhecer.pack(side="left", padx=(0, 10))
        ctk.CTkButton(
            row_inner,
            text="Adicionar",
            fg_color=cfg.COR_SUCESSO,
            hover_color=cfg.COR_SUCESSO_HOVER,
            command=_adicionar,
        ).pack(side="left")
        carregar_lista()
