# -*- coding: utf-8 -*-
"""Dialog generico de observacoes com aba de lembretes."""

import logging
from datetime import datetime
from tkinter import messagebox

import customtkinter as ctk

import config as cfg
from ui.components import (
    criar_card,
    criar_treeview,
    obter_selecionado_tree,
    preencher_tree_simples,
)
from ui.historico.helpers import formatar_datetime

log = logging.getLogger(__name__)

COLUNAS_OBSERVACOES = [
    ("id", "ID", 40, "center"),
    ("data_hora", "Data / Hora", 150, "center"),
    ("texto", "Observacao", 520, "w"),
]

COLUNAS_LEMBRETES = [
    ("id", "ID", 40, "center"),
    ("data_lembrete", "Data / Hora", 150, "center"),
    ("titulo", "Descricao", 380, "w"),
    ("status", "Status", 100, "center"),
]


def _mask_data(entry):
    """Auto-formata DD/MM/AAAA enquanto digita."""
    def _on_key(event):
        if event.keysym in ("BackSpace", "Delete", "Left", "Right", "Tab"):
            return
        raw = entry.get().replace("/", "")
        if not raw.isdigit():
            raw = "".join(c for c in raw if c.isdigit())
        raw = raw[:8]
        formatted = ""
        for i, c in enumerate(raw):
            if i == 2 or i == 4:
                formatted += "/"
            formatted += c
        entry.delete(0, "end")
        entry.insert(0, formatted)
    entry.bind("<KeyRelease>", _on_key)


def _mask_hora(entry):
    """Auto-formata HH:MM enquanto digita."""
    def _on_key(event):
        if event.keysym in ("BackSpace", "Delete", "Left", "Right", "Tab"):
            return
        raw = entry.get().replace(":", "")
        if not raw.isdigit():
            raw = "".join(c for c in raw if c.isdigit())
        raw = raw[:4]
        formatted = ""
        for i, c in enumerate(raw):
            if i == 2:
                formatted += ":"
            formatted += c
        entry.delete(0, "end")
        entry.insert(0, formatted)
    entry.bind("<KeyRelease>", _on_key)


def abrir_dialog_observacoes(
    parent,
    entity_id,
    entity_label,
    entity_detail,
    db_listar_fn,
    db_adicionar_fn,
    db_remover_fn,
    filtro_callback,
    db=None,
    entidade_tipo="",
    entity_name="",
):
    win = ctk.CTkToplevel(parent)
    win.title(f"Observacoes e Lembretes - {entity_label}")
    win.geometry("820x600")
    win.minsize(700, 500)
    win.grab_set()

    # --- Header ---
    top = ctk.CTkFrame(win, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
    top.pack(fill="x", padx=20, pady=(20, 10))
    ctk.CTkLabel(
        top, text=entity_label, font=cfg.FONTE_SUBTITULO_DIALOG,
    ).pack(anchor="w", padx=15, pady=12)
    if entity_detail:
        ctk.CTkLabel(
            top, text=entity_detail, font=cfg.FONTE_PEQUENA,
        ).pack(anchor="w", padx=15, pady=(0, 4))
    ctk.CTkLabel(
        top,
        text="Registro interno. Nao entra na planilha da cotacao.",
        font=cfg.FONTE_PEQUENA,
        text_color="gray45",
    ).pack(anchor="w", padx=15, pady=(0, 12))

    # --- Tabs ---
    tabview = ctk.CTkTabview(win, fg_color=cfg.COR_FUNDO)
    tabview.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    tab_obs = tabview.add("Observacoes")
    tab_lemb = tabview.add("Lembretes")

    # =====================================================================
    # ABA OBSERVACOES
    # =====================================================================
    obs_frame = criar_card(tab_obs, "Observacoes")
    obs_frame.pack(fill="both", expand=True)

    obs_tree, obs_table = criar_treeview(obs_frame, COLUNAS_OBSERVACOES, height=10)
    obs_f = ctk.CTkFrame(obs_frame, fg_color="transparent")
    obs_f.pack(fill="x", padx=15, pady=(10, 4))
    ctk.CTkButton(
        obs_f, text="Filtro por coluna", width=130,
        fg_color=cfg.COR_ROXO, hover_color=cfg.COR_ROXO_HOVER,
        command=lambda: filtro_callback(obs_tree, COLUNAS_OBSERVACOES, "Filtrar observacoes"),
    ).pack(side="right")
    obs_table.pack(fill="both", expand=True, padx=15, pady=(0, 5))

    def carregar_obs():
        try:
            observacoes = db_listar_fn(entity_id)
        except Exception as e:
            log.error("Falha ao listar observacoes: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar observacoes:\n{e}")
            return
        preencher_tree_simples(
            obs_tree,
            observacoes,
            colunas_fn=lambda obs: (
                obs["id"],
                formatar_datetime(obs.get("created_at")),
                obs.get("texto", ""),
            ),
        )

    carregar_obs()

    # Input observacao
    obs_input = ctk.CTkFrame(obs_frame, fg_color="transparent")
    obs_input.pack(fill="x", padx=15, pady=(5, 14))

    obs_entry = ctk.CTkEntry(
        obs_input, placeholder_text="Digite a observacao aqui...",
        font=cfg.FONTE_PEQUENA, height=36,
    )
    obs_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

    def adicionar_obs():
        texto = obs_entry.get().strip()
        if not texto:
            messagebox.showwarning("Aviso", "Digite uma observacao antes de adicionar.")
            return
        try:
            db_adicionar_fn(entity_id, texto)
        except Exception as e:
            log.error("Falha ao adicionar observacao: %s", e)
            messagebox.showerror("Erro", f"Falha ao adicionar observacao:\n{e}")
            return
        obs_entry.delete(0, "end")
        carregar_obs()

    def remover_obs():
        obs_id = obter_selecionado_tree(obs_tree)
        if obs_id is None:
            messagebox.showwarning("Aviso", "Selecione uma observacao para remover.")
            return
        if not messagebox.askyesno("Confirmacao", "Deseja remover esta observacao?"):
            return
        try:
            db_remover_fn(obs_id)
        except Exception as e:
            log.error("Falha ao remover observacao: %s", e)
            messagebox.showerror("Erro", f"Falha ao remover observacao:\n{e}")
            return
        carregar_obs()

    obs_entry.bind("<Return>", lambda e: adicionar_obs())

    ctk.CTkButton(
        obs_input, text="Adicionar", width=100,
        fg_color=cfg.COR_VERDE_SEC, hover_color=cfg.COR_VERDE_SEC_HOVER,
        command=adicionar_obs,
    ).pack(side="left", padx=(0, 5))
    ctk.CTkButton(
        obs_input, text="Remover", width=100,
        fg_color=cfg.COR_PERIGO, hover_color=cfg.COR_PERIGO_HOVER,
        command=remover_obs,
    ).pack(side="left")

    # =====================================================================
    # ABA LEMBRETES
    # =====================================================================
    if not db or not entidade_tipo:
        return win

    lemb_frame = criar_card(tab_lemb, "Lembretes agendados")
    lemb_frame.pack(fill="both", expand=True)

    lemb_tree, lemb_table = criar_treeview(lemb_frame, COLUNAS_LEMBRETES, height=10)
    lemb_f = ctk.CTkFrame(lemb_frame, fg_color="transparent")
    lemb_f.pack(fill="x", padx=15, pady=(10, 4))
    ctk.CTkButton(
        lemb_f, text="Filtro por coluna", width=130,
        fg_color=cfg.COR_ROXO, hover_color=cfg.COR_ROXO_HOVER,
        command=lambda: filtro_callback(lemb_tree, COLUNAS_LEMBRETES, "Filtrar lembretes"),
    ).pack(side="right")
    lemb_table.pack(fill="both", expand=True, padx=15, pady=(0, 5))

    def _status_lembrete(lb):
        if lb.get("notificado"):
            return "Notificado"
        dt = lb.get("data_lembrete")
        if dt:
            try:
                if isinstance(dt, str):
                    dt = datetime.strptime(dt, "%Y-%m-%d %H:%M:%S")
                if dt < datetime.now():
                    return "Vencido"
            except (ValueError, AttributeError):
                pass
        return "Pendente"

    def carregar_lembretes():
        try:
            lembretes = db.listar_lembretes_entidade(entidade_tipo, entity_id)
        except Exception as e:
            log.error("Falha ao listar lembretes: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar lembretes:\n{e}")
            return
        preencher_tree_simples(
            lemb_tree,
            lembretes,
            colunas_fn=lambda lb: (
                lb["id"],
                formatar_datetime(lb.get("data_lembrete")),
                lb.get("titulo", ""),
                _status_lembrete(lb),
            ),
        )

    carregar_lembretes()

    # Input lembrete
    lemb_input = ctk.CTkFrame(lemb_frame, fg_color="transparent")
    lemb_input.pack(fill="x", padx=15, pady=(5, 6))

    lemb_desc = ctk.CTkEntry(
        lemb_input, placeholder_text="Descricao do lembrete...",
        font=cfg.FONTE_PEQUENA, height=36,
    )
    lemb_desc.pack(side="left", fill="x", expand=True, padx=(0, 10))

    lemb_dt_frame = ctk.CTkFrame(lemb_frame, fg_color="transparent")
    lemb_dt_frame.pack(fill="x", padx=15, pady=(0, 14))

    ctk.CTkLabel(
        lemb_dt_frame, text="Data:", width=40, anchor="w",
        font=cfg.FONTE_PEQUENA,
    ).pack(side="left")
    lemb_data_entry = ctk.CTkEntry(
        lemb_dt_frame, width=110, placeholder_text="DD/MM/AAAA",
        font=cfg.FONTE_PEQUENA, height=30,
    )
    lemb_data_entry.pack(side="left", padx=(0, 10))

    ctk.CTkLabel(
        lemb_dt_frame, text="Hora:", width=40, anchor="w",
        font=cfg.FONTE_PEQUENA,
    ).pack(side="left")
    lemb_hora_entry = ctk.CTkEntry(
        lemb_dt_frame, width=70, placeholder_text="HH:MM",
        font=cfg.FONTE_PEQUENA, height=30,
    )
    lemb_hora_entry.pack(side="left", padx=(0, 16))

    _mask_data(lemb_data_entry)
    _mask_hora(lemb_hora_entry)

    def adicionar_lembrete():
        titulo = lemb_desc.get().strip()
        if not titulo:
            messagebox.showwarning("Aviso", "Digite a descricao do lembrete.")
            return

        data_str = lemb_data_entry.get().strip()
        hora_str = lemb_hora_entry.get().strip()
        if not data_str:
            messagebox.showwarning("Aviso", "Informe a data do lembrete.")
            return
        if not hora_str:
            hora_str = "09:00"

        try:
            data_lembrete = datetime.strptime(f"{data_str} {hora_str}", "%d/%m/%Y %H:%M")
        except ValueError:
            messagebox.showwarning(
                "Aviso",
                "Data/hora invalida. Use DD/MM/AAAA e HH:MM.",
            )
            return

        if data_lembrete < datetime.now():
            messagebox.showwarning("Aviso", "A data do lembrete deve ser no futuro.")
            return

        # Verificar conflitos no mesmo horario
        dt_fmt = data_lembrete.strftime("%Y-%m-%d %H:%M:%S")
        try:
            conflitos = db.lembretes_no_mesmo_horario(dt_fmt)
        except Exception:
            conflitos = []

        if conflitos:
            nomes = []
            for c in conflitos:
                nomes.append(f"  - {c.get('titulo', '?')} ({c.get('entidade_tipo', '')})")
            lista = "\n".join(nomes)
            if not messagebox.askyesno(
                "Conflito de horario",
                f"Ja existem {len(conflitos)} lembrete(s) neste horario:\n\n"
                f"{lista}\n\n"
                f"Deseja agendar o lembrete mesmo assim?",
            ):
                return

        try:
            db.adicionar_lembrete(entidade_tipo, entity_id, entity_name, dt_fmt, titulo)
        except Exception as e:
            log.error("Falha ao criar lembrete: %s", e)
            messagebox.showerror("Erro", f"Falha ao criar lembrete:\n{e}")
            return

        messagebox.showinfo("Sucesso", "Lembrete agendado com sucesso.")
        lemb_desc.delete(0, "end")
        lemb_data_entry.delete(0, "end")
        lemb_hora_entry.delete(0, "end")
        carregar_lembretes()

    def remover_lembrete():
        lid = obter_selecionado_tree(lemb_tree)
        if lid is None:
            messagebox.showwarning("Aviso", "Selecione um lembrete para remover.")
            return
        if not messagebox.askyesno("Confirmacao", "Deseja remover este lembrete?"):
            return
        try:
            db.remover_lembrete(lid)
        except Exception as e:
            log.error("Falha ao remover lembrete: %s", e)
            messagebox.showerror("Erro", f"Falha ao remover lembrete:\n{e}")
            return
        carregar_lembretes()

    ctk.CTkButton(
        lemb_dt_frame, text="Agendar", width=100,
        fg_color=cfg.COR_VERDE_SEC, hover_color=cfg.COR_VERDE_SEC_HOVER,
        command=adicionar_lembrete,
    ).pack(side="left", padx=(0, 5))
    ctk.CTkButton(
        lemb_dt_frame, text="Remover", width=100,
        fg_color=cfg.COR_PERIGO, hover_color=cfg.COR_PERIGO_HOVER,
        command=remover_lembrete,
    ).pack(side="left")
    return win
