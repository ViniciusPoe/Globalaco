# -*- coding: utf-8 -*-
"""Janela principal: compõe mixins de cada tela do Global Aço."""

import logging
import customtkinter as ctk

log = logging.getLogger(__name__)

import config as cfg
from database import Database
from ui.startup_dialog import selecionar_contexto_inicial
from ui.grid_column_filter import TreeviewGridFilterMixin
from ui.treeview_helpers import TreeviewHelpersMixin
from ui.cadastro_fornecedores import CadastroFornecedoresPageMixin
from ui.cotacao import CotacaoPageMixin
from ui.fornecedores_page import RepresentantesPageMixin
from ui.historico import HistoricoPageMixin
from ui.importacao import ImportacaoPageMixin
from ui.produtos import ProdutosPageMixin
from ui.comissao import ComissaoPageMixin
from ui.relatorios import RelatoriosPageMixin
from ui.configuracoes import ConfiguracoesPageMixin
from ui.clientes import ClientesPageMixin
from ui.transportadoras import TransportadorasPageMixin
from ui.vendedores_planilhas import VendedoresPlanilhasPageMixin

ctk.set_appearance_mode(cfg.APPEARANCE_MODE)
ctk.set_default_color_theme(cfg.CTK_DEFAULT_THEME)


class App(
    TreeviewHelpersMixin,
    TreeviewGridFilterMixin,
    CotacaoPageMixin,
    ProdutosPageMixin,
    RepresentantesPageMixin,
    CadastroFornecedoresPageMixin,
    TransportadorasPageMixin,
    HistoricoPageMixin,
    ImportacaoPageMixin,
    RelatoriosPageMixin,
    ComissaoPageMixin,
    VendedoresPlanilhasPageMixin,
    ClientesPageMixin,
    ConfiguracoesPageMixin,
    ctk.CTk,
):
    """Janela principal do sistema de cotações."""

    def __init__(self):
        super().__init__()
        self._configure_window_shell()
        self.db = Database()
        self._init_runtime_state()
        self.db.remover_secao(cfg.SECAO_COTACAO_RASCUNHO)
        self._page_builders = self._make_page_builders()

        self._startup_cancelled = False
        selecionar_contexto_inicial(self)

        if self._startup_cancelled:
            self.destroy()
            return

        self._build_layout()
        self._atualizar_contexto_status()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._show_page("cotacao")
        self._iniciar_reminder_background()
        self._verificar_lembretes()

    def _configure_window_shell(self):
        self.title(cfg.WINDOW_TITLE)
        self.geometry(cfg.WINDOW_GEOMETRY)
        self.minsize(*cfg.WINDOW_MINSIZE)

    def _init_runtime_state(self):
        self._tree_sort_state = {}
        self.current_page = None
        self.cotacao_itens = []
        self.desconto_excecoes = set()
        self.acrescimo_excecoes = set()
        self.cotacao_editando_id = None
        self.editando_item_idx = None
        self.autocomplete_data = []
        self.prod_mode = "novo"
        self.prod_editing_id = None
        self.vendedor_atual = None
        self.vendedor_info = {}
        self.planilha_nome = None
        self.template_planilha_path = None

    def _make_page_builders(self):
        return {
            "cotacao": self._build_cotacao_page,
            "produtos": self._build_produtos_page,
            "representantes": self._build_representantes_page,
            "fornecedores": self._build_cadastro_fornecedores_page,
            "transportadoras": self._build_transportadoras_page,
            "clientes": self._build_clientes_page,
            "vendedores_planilhas": self._build_vendedores_planilhas_page,
            "importacao": self._build_importacao_page,
            "relatorios": self._build_relatorios_page,
            "comissao": self._build_comissao_page,
            "historico": self._build_historico_page,
        }

    # ─── Layout principal ────────────────────────────────────────────────────

    def _build_layout(self):
        self._build_sidebar()
        self._build_content_area()

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(
            self,
            width=cfg.SIDEBAR_WIDTH,
            corner_radius=0,
            fg_color=cfg.COR_SIDEBAR,
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(
            self.sidebar,
            text="GLOBAL AÇO",
            font=cfg.FONTE_SIDEBAR_LOGO,
            text_color=cfg.COR_PRIMARIA,
        ).pack(pady=(30, 5))
        ctk.CTkLabel(
            self.sidebar,
            text="Sistema de Cotações",
            font=cfg.FONTE_SIDEBAR_TAGLINE,
            text_color=cfg.COR_SIDEBAR_TAGLINE,
        ).pack(pady=(0, 30))

        self.nav_buttons = {}
        self._nav_indicators = {}
        nav_items = list(cfg.NAV_ITEMS) + [("comissao", "\U0001F4B0  Comissao")]
        for key, label in nav_items:
            row = ctk.CTkFrame(self.sidebar, fg_color="transparent", height=45)
            row.pack(fill="x", pady=2)
            row.pack_propagate(False)

            indicator = ctk.CTkFrame(
                row, width=4, height=32, corner_radius=2,
                fg_color="transparent",
            )
            indicator.place(x=4, rely=0.5, anchor="w")

            btn = ctk.CTkButton(
                row,
                text=label,
                font=cfg.FONTE_NORMAL,
                fg_color="transparent",
                text_color="white",
                hover_color=cfg.COR_SIDEBAR_HOVER,
                anchor="w",
                height=45,
                command=lambda k=key: self._show_page(k),
            )
            btn.pack(fill="both", expand=True, padx=(14, 15))
            self.nav_buttons[key] = btn
            self._nav_indicators[key] = indicator

        ctk.CTkButton(
            self.sidebar,
            text="⚙  Configurações",
            font=cfg.FONTE_PEQUENA,
            fg_color="transparent",
            text_color=cfg.COR_SIDEBAR_BOTAO_DISCRETO,
            hover_color=cfg.COR_SIDEBAR_HOVER,
            anchor="w",
            height=35,
            command=self._abrir_configuracoes,
        ).pack(side="bottom", fill="x", padx=15, pady=15)

    def _build_content_area(self):
        right = ctk.CTkFrame(self, fg_color=cfg.COR_FUNDO, corner_radius=0)
        right.pack(side="right", fill="both", expand=True)

        self.content = ctk.CTkFrame(right, fg_color=cfg.COR_FUNDO, corner_radius=0)
        self.content.pack(fill="both", expand=True)

        # Status bar
        self._statusbar = ctk.CTkFrame(
            right, height=28, fg_color="#e2e6ea", corner_radius=0,
        )
        self._statusbar.pack(fill="x", side="bottom")
        self._statusbar.pack_propagate(False)
        self._status_label = ctk.CTkLabel(
            self._statusbar, text="Pronto",
            font=cfg.FONTE_MINI, text_color="#555555",
        )
        self._status_label.pack(side="left", padx=12)
        self._status_right = ctk.CTkLabel(
            self._statusbar, text="",
            font=cfg.FONTE_MINI, text_color="#555555",
        )
        self._status_right.pack(side="right", padx=12)

    def set_status(self, texto, right_text=None):
        """Atualiza o texto da barra de status."""
        self._status_label.configure(text=texto)
        if right_text is not None:
            self._status_right.configure(text=right_text)

    def _atualizar_contexto_status(self):
        vendedor = (getattr(self, "vendedor_atual", "") or "N/A").strip()
        planilha = (getattr(self, "planilha_nome", "") or "N/A").strip()
        if not hasattr(self, "_status_right"):
            return
        self._status_right.configure(
            text=f"Vendedor: {vendedor} | Planilha: {planilha}",
        )

    # ─── Navegação entre páginas ─────────────────────────────────────────────

    def _show_page(self, name):
        if self.current_page == "cotacao":
            self._salvar_secao_cotacao()

        self._set_nav_highlight(name)
        self._clear_content()
        self._page_builders.get(name, self._build_historico_page)()
        self.current_page = name

    def _set_nav_highlight(self, active_key):
        for btn_key, btn in self.nav_buttons.items():
            selected = btn_key == active_key
            btn.configure(
                fg_color=cfg.COR_SIDEBAR_HOVER if selected else "transparent",
                font=("Segoe UI", 14, "bold") if selected else cfg.FONTE_NORMAL,
            )
            self._nav_indicators[btn_key].configure(
                fg_color=cfg.COR_SIDEBAR_ATIVO if selected else "transparent",
            )

    def _clear_content(self):
        for widget in self.content.winfo_children():
            widget.destroy()

    # ─── Lembretes ─────────────────────────────────────────────────────────

    def _verificar_lembretes(self):
        """Mantem o processo de lembretes em segundo plano ativo."""
        self._iniciar_reminder_background()
        self.after(300_000, self._verificar_lembretes)

    def _iniciar_reminder_background(self):
        """Lanca processo background persistente para lembretes."""
        import subprocess
        import sys
        import os

        checker = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "reminder_checker.py",
        )
        if not os.path.exists(checker):
            return

        python = sys.executable
        if python.endswith("python.exe"):
            pythonw = python.replace("python.exe", "pythonw.exe")
            if os.path.exists(pythonw):
                python = pythonw

        try:
            subprocess.Popen(
                [python, checker],
                creationflags=subprocess.DETACHED_PROCESS
                | subprocess.CREATE_NO_WINDOW,
                close_fds=True,
            )
        except Exception as e:
            log.warning("Falha ao iniciar reminder_checker em background: %s", e)

    # ─── Encerramento ────────────────────────────────────────────────────────

    def _on_close(self):
        if self.current_page == "cotacao":
            self._salvar_secao_cotacao()
        self.destroy()
