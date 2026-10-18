# -*- coding: utf-8 -*-
"""Diálogo de seleção de vendedor e modelo de planilha ao iniciar."""

import os
from tkinter import messagebox

import customtkinter as ctk

import config as cfg
from config import PLANILHA_PADRAO, TEMPLATES_DIR, VENDEDOR_PADRAO


def carregar_contexto_disponivel(db):
    """Carrega vendedores e planilhas disponíveis no banco."""
    vendedores_rows = db.listar_vendedores()
    planilhas_rows = db.listar_planilhas_modelo()
    vendedores_nomes = [v["nome"] for v in vendedores_rows]
    vendedores_dict = {v["nome"]: v for v in vendedores_rows}
    planilhas_nomes = [p["nome"] for p in planilhas_rows]
    planilhas_dict = {p["nome"]: p["arquivo_xls"] for p in planilhas_rows}
    return vendedores_nomes, vendedores_dict, planilhas_nomes, planilhas_dict


def aplicar_contexto_sessao(
    app,
    vendedor,
    planilha,
    vendedores_dict,
    planilhas_dict,
    *,
    parent=None,
):
    """Aplica vendedor e planilha na sessão atual do sistema."""
    vendedor = (vendedor or "").strip()
    planilha = (planilha or "").strip()
    if not vendedor or vendedor not in vendedores_dict:
        messagebox.showwarning(
            "Aviso",
            "Selecione um vendedor válido.",
            parent=parent,
        )
        return False
    if not planilha or planilha not in planilhas_dict:
        messagebox.showwarning(
            "Aviso",
            "Selecione um modelo de planilha válido.",
            parent=parent,
        )
        return False

    app.vendedor_atual = vendedor
    vend_row = vendedores_dict.get(vendedor, {})
    app.vendedor_info = {
        "telefone_exibicao": vend_row.get("telefone_exibicao", ""),
        "email": vend_row.get("email", ""),
        "whatsapp": vend_row.get("whatsapp", ""),
    }
    app.planilha_nome = planilha

    filename = planilhas_dict[planilha]
    path = os.path.join(TEMPLATES_DIR, filename)
    if not os.path.exists(path):
        messagebox.showwarning(
            "Modelo não encontrado",
            f"Não encontrei o arquivo do modelo '{filename}'.\n"
            f"Será usado o modelo padrão do sistema.",
            parent=parent,
        )
        app.template_planilha_path = None
    else:
        app.template_planilha_path = path

    if hasattr(app, "_atualizar_contexto_status"):
        app._atualizar_contexto_status()
    return True


def selecionar_contexto_inicial(app):
    """Mostra diálogo inicial para escolher vendedor e modelo de planilha.

    Preenche app.vendedor_atual, app.vendedor_info e app.template_planilha_path.
    Seta app._startup_cancelled = True se o usuário fechar a janela.
    """
    db = app.db

    try:
        vendedores_nomes, vendedores_dict, planilhas_nomes, planilhas_dict = (
            carregar_contexto_disponivel(db)
        )
    except Exception as e:
        messagebox.showerror(
            "Erro de Banco de Dados",
            f"Não foi possível carregar dados iniciais:\n{e}",
        )
        app._startup_cancelled = True
        return

    win = ctk.CTkToplevel(app)
    win.title("Configurar sessão")
    win.geometry("520x320")
    win.grab_set()
    win.resizable(False, False)

    ctk.CTkLabel(
        win,
        text="Antes de começar, escolha o vendedor\nque fará a cotação e o modelo de planilha.",
        font=cfg.FONTE_SIDEBAR_LOGO,
        justify="center",
    ).pack(anchor="center", padx=20, pady=(20, 10))

    body = ctk.CTkFrame(win, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
    body.pack(fill="both", expand=True, padx=20, pady=(0, 15))

    row1 = ctk.CTkFrame(body, fg_color="transparent")
    row1.pack(fill="x", padx=20, pady=(18, 10))
    ctk.CTkLabel(
        row1,
        text="Vendedor(a):",
        width=150,
        anchor="w",
        font=cfg.FONTE_FORM_LABEL,
    ).pack(side="left")
    vendedor_cb = ctk.CTkComboBox(
        row1, values=vendedores_nomes, state="readonly", width=260, height=36,
    )
    vendedor_cb.pack(side="left", fill="x", expand=True)
    if VENDEDOR_PADRAO in vendedores_dict:
        vendedor_cb.set(VENDEDOR_PADRAO)
    elif vendedores_nomes:
        vendedor_cb.set(vendedores_nomes[0])

    row2 = ctk.CTkFrame(body, fg_color="transparent")
    row2.pack(fill="x", padx=20, pady=(8, 20))
    ctk.CTkLabel(
        row2,
        text="Planilha (molde):",
        width=150,
        anchor="w",
        font=cfg.FONTE_FORM_LABEL,
    ).pack(side="left")
    planilha_cb = ctk.CTkComboBox(
        row2, values=planilhas_nomes, state="readonly", width=260, height=36,
    )
    planilha_cb.pack(side="left", fill="x", expand=True)
    if PLANILHA_PADRAO in planilhas_dict:
        planilha_cb.set(PLANILHA_PADRAO)
    elif planilhas_nomes:
        planilha_cb.set(planilhas_nomes[0])

    ctk.CTkLabel(
        body,
        text="Os arquivos .xls dos modelos devem estar\nna pasta 'templates/' do sistema.",
        font=cfg.FONTE_PEQUENA,
        text_color=cfg.COR_TEXTO_MUTED,
        justify="left",
    ).pack(anchor="w", padx=15, pady=(0, 5))

    def confirmar():
        if aplicar_contexto_sessao(
            app,
            vendedor_cb.get(),
            planilha_cb.get(),
            vendedores_dict,
            planilhas_dict,
            parent=win,
        ):
            win.destroy()

    btn_row = ctk.CTkFrame(win, fg_color="transparent")
    btn_row.pack(fill="x", padx=20, pady=(0, 18))
    ctk.CTkButton(
        btn_row,
        text="Confirmar",
        width=160,
        height=40,
        font=cfg.FONTE_SUBTITULO_P,
        fg_color=cfg.COR_SUCESSO,
        hover_color=cfg.COR_SUCESSO_HOVER,
        command=confirmar,
    ).pack(side="right")

    def fechar_app():
        app._startup_cancelled = True
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", fechar_app)
    app.wait_window(win)
