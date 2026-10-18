# -*- coding: utf-8 -*-
"""Componentes reutilizáveis de UI — elimina duplicação entre páginas."""

import tkinter as tk
from tkinter import ttk, messagebox

import customtkinter as ctk

import config as cfg


# ─── Cores padrão para treeviews ──────────────────────────────────────────────

TREE_TAGS_BASE = {
    "odd": {"background": "#ffffff"},
    "even": {"background": "#e3f2fd"},
}

TREE_TAGS_COTACAO_ITENS = {
    **TREE_TAGS_BASE,
    "com_desconto_odd": {"background": "#d4edda"},
    "com_desconto_even": {"background": "#c3e6cb"},
    "com_acrescimo_odd": {"background": "#fff3cd"},
    "com_acrescimo_even": {"background": "#ffe69c"},
}

TREE_TAGS_HISTORICO = {
    "pendente_odd": {"background": "#f5f5f5"},
    "pendente_even": {"background": "#eceff1"},
    "concluida_odd": {"background": "#f5f5f5"},
    "concluida_even": {"background": "#eceff1"},
    "pedido_odd": {"background": "#d4edda"},
    "pedido_even": {"background": "#c3e6cb"},
    "cancelada_odd": {"background": "#f8d7da"},
    "cancelada_even": {"background": "#f5c6cb"},
}


def _aplicar_estilo_treeview():
    """Aplica estilo customizado aos cabeçalhos do Treeview (chamado uma vez)."""
    style = ttk.Style()
    style.theme_use("clam")
    style.configure(
        "Treeview.Heading",
        background="#e2e6ea",
        foreground="#333333",
        font=("Segoe UI", 10, "bold"),
        relief="flat",
        padding=(4, 2),
    )
    style.map(
        "Treeview.Heading",
        background=[("active", "#d5dbe0")],
    )
    style.configure(
        "Treeview",
        font=("Segoe UI", 11),
        rowheight=28,
        fieldbackground="white",
    )
    style.map(
        "Treeview",
        background=[("selected", "#cce5ff")],
        foreground=[("selected", "#004085")],
    )


_estilo_aplicado = False


def _kill_class_mousewheel():
    """Remove o binding de MouseWheel da CLASSE Treeview e Listbox.

    Tk processa eventos nesta ordem: bind_all → class binding → instance binding.
    O class binding do Treeview rola ele automaticamente e NÃO pode ser
    bloqueado por bind_all. A única solução é removê-lo por completo
    e controlar o scroll manualmente via bind_all.
    Chamado uma única vez no primeiro ScrollablePageShell criado.
    """
    for cls_name in ("Treeview", "Listbox"):
        try:
            # bindtags de classe — remove <MouseWheel> da classe inteira
            bindings = tk._default_root.bind_class(cls_name, "<MouseWheel>")
            if bindings:
                tk._default_root.unbind_class(cls_name, "<MouseWheel>")
        except (AttributeError, tk.TclError):
            pass


_mousewheel_cleaned = False


class ScrollablePageShell(ctk.CTkFrame):
    """Viewport com scroll e mousewheel controlado.

    REGRA: apenas UM scroll ativo por vez, NUNCA dois juntos.

    Prioridade (de baixa para alta):
      1. Scroll principal (página) — padrão.
      2. Grid (Treeview) — ativado ao SELECIONAR um item (clique que fica azul).
         Volta para principal ao clicar fora.
      3. Filtro/autocomplete — prioridade MÁXIMA enquanto visível.
         Para todos os outros scrolls. Volta ao sumir.

    Posição do mouse NÃO importa em nenhum caso.
    """

    # O único widget que recebe scroll agora (None = página principal)
    _active_inner: tk.Widget | None = None
    # Widget prioritário (autocomplete/filtro) — se visível, sobrepõe tudo
    _priority_widget: tk.Widget | None = None
    _instance: "ScrollablePageShell | None" = None
    # Todos os widgets registrados como inner (Treeviews/Listboxes)
    _registered_inners: list = []

    def __init__(self, parent, *, padx=20, pady=20):
        super().__init__(parent, fg_color=cfg.COR_FUNDO, corner_radius=0)
        ScrollablePageShell._instance = self
        self._padx = padx
        self._pady = pady
        self._sync_job = None

        # Remove mousewheel nativo de Treeview/Listbox (uma vez)
        global _mousewheel_cleaned
        if not _mousewheel_cleaned:
            self.after_idle(_kill_class_mousewheel)
            _mousewheel_cleaned = True

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._canvas = tk.Canvas(
            self,
            background=cfg.COR_FUNDO,
            highlightthickness=0,
            borderwidth=0,
        )
        self._canvas.grid(row=0, column=0, sticky="nsew")

        self._v_scroll = ttk.Scrollbar(
            self, orient="vertical", command=self._canvas.yview,
        )
        self._v_scroll.grid(row=0, column=1, sticky="ns")

        self._canvas.configure(
            yscrollcommand=self._v_scroll.set,
        )

        self.page = ctk.CTkFrame(self._canvas, fg_color=cfg.COR_FUNDO, corner_radius=0)
        self._window_id = self._canvas.create_window(
            (self._padx, self._pady),
            window=self.page,
            anchor="nw",
        )

        self.page.bind("<Configure>", self._schedule_sync, add="+")
        self._canvas.bind("<Configure>", self._schedule_sync, add="+")

        # Handler ÚNICO de mousewheel para toda a aplicação
        self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Clique em qualquer lugar → se não for em grid registrada, desseleciona
        self._canvas.bind_all("<Button-1>", self._on_global_click, add="+")

        self.after_idle(self._sync_layout)

    # ── Handler único de mousewheel ───────────────────────────────────────

    def _on_mousewheel(self, event):
        """Um único handler. Decide quem rola. Nunca dois ao mesmo tempo."""
        delta = int(-1 * (event.delta / 120))

        # Prioridade máxima: filtro/autocomplete visível
        pw = ScrollablePageShell._priority_widget
        if pw is not None:
            try:
                if pw.winfo_exists() and pw.winfo_ismapped():
                    pw.yview_scroll(delta, "units")
                    return "break"
            except (tk.TclError, AttributeError):
                pass
            ScrollablePageShell._priority_widget = None

        # Prioridade média: grid com item selecionado
        inner = ScrollablePageShell._active_inner
        if inner is not None:
            try:
                if inner.winfo_exists() and inner.winfo_ismapped():
                    inner.yview_scroll(delta, "units")
                    return "break"
            except (tk.TclError, AttributeError):
                pass
            ScrollablePageShell._active_inner = None

        # Padrão: scroll da página
        self._canvas.yview_scroll(delta, "units")
        return "break"

    # ── Registro de widgets ───────────────────────────────────────────────

    @classmethod
    def registrar_scroll_interno(cls, widget):
        """Grid/Treeview: selecionou item → scroll vai para ela.
        Clique fora → volta para scroll principal.
        """
        cls._registered_inners.append(widget)

        def _activate_after_click(_event=None, w=widget):
            try:
                w.after_idle(lambda ww=w: cls._activate_inner(ww))
            except (tk.TclError, AttributeError):
                pass

        if isinstance(widget, ttk.Treeview):
            widget.bind("<<TreeviewSelect>>",
                        lambda e, w=widget: cls._activate_inner(w), add="+")
            widget.bind("<ButtonRelease-1>", _activate_after_click, add="+")
        elif isinstance(widget, tk.Listbox):
            widget.bind("<<ListboxSelect>>",
                        lambda e, w=widget: cls._activate_inner(w), add="+")
            widget.bind("<ButtonRelease-1>", _activate_after_click, add="+")

        def _on_destroy(e, w=widget):
            if cls._active_inner is w:
                cls._active_inner = None
            if w in cls._registered_inners:
                cls._registered_inners.remove(w)

        def _on_unmap(e, w=widget):
            if cls._active_inner is w:
                cls._active_inner = None

        widget.bind("<Unmap>", _on_unmap, add="+")
        widget.bind("<Destroy>", _on_destroy, add="+")

    @classmethod
    def registrar_scroll_prioritario(cls, widget):
        """Filtro/autocomplete: visível → prioridade MÁXIMA, para tudo.
        Sumiu → volta ao estado anterior.
        """
        widget.bind("<Map>",
                    lambda e, w=widget: cls._set_priority(w), add="+")
        widget.bind("<Unmap>",
                    lambda e, w=widget: cls._clear_priority(w), add="+")
        widget.bind("<Destroy>",
                    lambda e, w=widget: cls._clear_priority(w), add="+")

    _deactivating = False  # Flag para evitar loop TreeviewSelect → activate

    @classmethod
    def _activate_inner(cls, widget):
        if cls._deactivating:
            return  # Ignora evento disparado por selection_remove
        # Só ativa se o widget realmente tem seleção
        if isinstance(widget, ttk.Treeview):
            try:
                if not widget.selection():
                    return
            except tk.TclError:
                return
        cls._active_inner = widget

    @classmethod
    def _deactivate_inner(cls):
        """Desativa inner e desseleciona qualquer Treeview ativa."""
        old = cls._active_inner
        cls._active_inner = None
        if old is not None and isinstance(old, ttk.Treeview):
            cls._deactivating = True
            try:
                sel = old.selection()
                if sel:
                    old.selection_remove(*sel)
            except (tk.TclError, AttributeError):
                pass
            finally:
                cls._deactivating = False

    def _on_global_click(self, event):
        """Clique global: se não foi em widget registrado, desseleciona grid."""
        clicked = event.widget
        # Verifica se o clique foi no widget registrado ou descendente dele
        for w in ScrollablePageShell._registered_inners:
            try:
                if not w.winfo_exists():
                    continue
                # Clicou na própria grid
                if clicked is w:
                    return
                # Clicou em widget filho da grid (scrollbar, etc)
                wid_str = str(w)
                clicked_str = str(clicked)
                if clicked_str.startswith(wid_str):
                    return
            except (tk.TclError, AttributeError):
                pass
        # Clicou fora de qualquer grid → desseleciona
        if ScrollablePageShell._active_inner is not None:
            ScrollablePageShell._deactivate_inner()

    @classmethod
    def _set_priority(cls, widget):
        cls._priority_widget = widget

    @classmethod
    def _clear_priority(cls, widget):
        if cls._priority_widget is widget:
            cls._priority_widget = None

    # ── Sync de layout ────────────────────────────────────────────────────

    def _schedule_sync(self, event=None):
        if self._sync_job is None:
            self._sync_job = self.after_idle(self._sync_layout)

    def _sync_layout(self):
        self._sync_job = None
        self.update_idletasks()

        viewport_width = max(0, self._canvas.winfo_width() - (self._padx * 2))
        viewport_height = max(0, self._canvas.winfo_height() - (self._pady * 2))
        content_height = self.page.winfo_reqheight()

        # Largura sempre = viewport (responsivo, sem scroll horizontal)
        self._canvas.itemconfigure(
            self._window_id,
            width=viewport_width,
            height=max(viewport_height, content_height),
        )
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))


def criar_treeview(parent, colunas, tags=None, height=14, selectmode="browse",
                   sort_callback=None, xscroll=False):
    """Cria um Treeview padronizado com scrollbar e tags de cores.

    Parâmetros:
        parent:   widget pai
        colunas:  lista de tuplas (id, texto, largura, anchor)
                  ex: [("id", "ID", 50, "center"), ("nome", "Nome", 200, "w")]
        tags:     dict de tag_name -> {background: cor} para tag_configure
                  Se None, usa TREE_TAGS_BASE (odd/even)
        height:   linhas visíveis
        selectmode: "browse" ou "extended"
        sort_callback: fn(tree, col, numeric) para ordenação por cabeçalho.
                       Se fornecido, colunas numéricas (largura < 120) ganham sort.

    Retorna: (tree, container_frame)
    """
    global _estilo_aplicado
    if not _estilo_aplicado:
        _aplicar_estilo_treeview()
        _estilo_aplicado = True

    container = ctk.CTkFrame(parent, fg_color="transparent")
    body = ctk.CTkFrame(container, fg_color="transparent")
    body.pack(fill="both", expand=True)

    tree = ttk.Treeview(body, columns=[c[0] for c in colunas],
                        show="headings", height=height, selectmode=selectmode)

    # Armazena textos originais dos headings para indicador de sort
    tree._col_texts = {}

    for col_id, texto, largura, anchor in colunas:
        tree._col_texts[col_id] = texto
        if sort_callback:
            numeric = anchor == "center" and col_id not in ("status", "unidade",
                                                             "unid", "vendedor",
                                                             "planilha", "cnpj",
                                                             "data", "data_pedido",
                                                             "telefone", "uf",
                                                             "cond_pagamento",
                                                             "prazo_entrega")
            tree.heading(
                col_id, text=texto,
                command=lambda c=col_id, n=numeric: sort_callback(tree, c, n),
            )
        else:
            tree.heading(col_id, text=texto)
        tree.column(col_id, width=largura, anchor=anchor, stretch=not xscroll)

    tag_map = tags or TREE_TAGS_BASE
    for tag_name, style in tag_map.items():
        tree.tag_configure(tag_name, **style)

    sb = ttk.Scrollbar(body, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")

    if xscroll:
        sbx = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
        tree.configure(xscrollcommand=sbx.set)
        sbx.pack(fill="x", pady=(4, 0))

    # Registra para receber mousewheel quando o cursor estiver sobre
    ScrollablePageShell.registrar_scroll_interno(tree)

    return tree, container


def criar_header(parent, titulo, subtitulo=None):
    """Cria um cabeçalho de página padronizado.

    Retorna o frame do header para adicionar widgets extras (ex: label de número).
    """
    header = ctk.CTkFrame(parent, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
    left = ctk.CTkFrame(header, fg_color="transparent")
    left.pack(side="left", padx=20, pady=12)
    ctk.CTkLabel(left, text=titulo, font=cfg.FONTE_TITULO).pack(anchor="w")
    if subtitulo:
        ctk.CTkLabel(
            left, text=subtitulo, font=cfg.FONTE_PEQUENA,
            text_color=cfg.COR_TEXTO_MUTED,
        ).pack(anchor="w", pady=(2, 0))
    return header


def criar_pagina(content_parent):
    """Cria o frame raiz de uma página com padding e cor padrão."""
    shell = ScrollablePageShell(
        content_parent,
        padx=cfg.PAD_PAGINA,
        pady=cfg.PAD_PAGINA,
    )
    shell.pack(fill="both", expand=True)
    page = shell.page
    page._scroll_shell = shell
    return page


def criar_card(parent, titulo=None):
    """Cria um card branco com título opcional."""
    card = ctk.CTkFrame(parent, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
    if titulo:
        ctk.CTkLabel(
            card, text=titulo,
            font=cfg.FONTE_SUBTITULO,
        ).pack(anchor="w", padx=20, pady=(15, 5))
    return card


def mostrar_form_sem_encolher_lista(
    form_container,
    *,
    lista_frame=None,
    page=None,
    pady=(0, 10),
    padx=None,
):
    """Mostra o formulario acima da lista sem encolher a grade."""
    pack_kwargs = {"fill": "x", "pady": pady}
    if padx is not None:
        pack_kwargs["padx"] = padx

    if lista_frame is not None:
        lista_frame.update_idletasks()
        altura = lista_frame.winfo_height()
        if altura > 1:
            lista_frame.configure(height=altura)
            lista_frame.pack_propagate(False)
        try:
            if form_container.winfo_manager() == "pack":
                form_container.pack_forget()
        except (AttributeError, tk.TclError):
            pass
        form_container.pack(before=lista_frame, **pack_kwargs)
    else:
        if not form_container.winfo_ismapped():
            form_container.pack(**pack_kwargs)

    shell = getattr(page, "_scroll_shell", None) if page is not None else None
    if shell is not None:
        shell._schedule_sync()


def ocultar_form_restaurando_lista(form_container, *, lista_frame=None, page=None):
    """Oculta o formulario e libera a lista para voltar a expandir."""
    try:
        if form_container.winfo_manager() == "pack":
            form_container.pack_forget()
    except (AttributeError, tk.TclError):
        pass

    if lista_frame is not None:
        try:
            lista_frame.pack_propagate(True)
        except (AttributeError, tk.TclError):
            pass

    shell = getattr(page, "_scroll_shell", None) if page is not None else None
    if shell is not None:
        shell._schedule_sync()


def criar_botoes(parent, botoes_config):
    """Cria uma barra de botões a partir de uma lista de configurações.

    botoes_config: lista de tuplas (texto, largura, cor_fg, cor_hover, comando)
                   ou None para inserir um separador visual entre grupos.
    Retorna o frame da barra.
    """
    row = ctk.CTkFrame(parent, fg_color="transparent")
    for item in botoes_config:
        if item is None:
            sep = ctk.CTkFrame(row, width=2, height=28, fg_color="#d0d0d0")
            sep.pack(side="left", padx=8, pady=4)
            continue
        text, width, fg, hover, cmd = item
        ctk.CTkButton(
            row, text=text, width=width,
            fg_color=fg, hover_color=hover, command=cmd,
        ).pack(side="left", padx=3)
    return row


def criar_campo(parent, label_text, width=None, placeholder=None, label_width=100):
    """Cria um par label + entry inline.

    Retorna o entry criado.
    """
    ctk.CTkLabel(parent, text=label_text, width=label_width, anchor="w").pack(
        side="left", padx=(0, 5),
    )
    entry = ctk.CTkEntry(
        parent,
        width=width or 200,
        placeholder_text=placeholder or "",
    )
    entry.pack(side="left", padx=(0, 10))
    return entry


def criar_dialog(parent, titulo, largura=420, altura=260):
    """Cria uma janela de diálogo modal padronizada.

    Retorna o Toplevel para adicionar conteúdo.
    """
    win = ctk.CTkToplevel(parent)
    win.title(titulo)
    win.geometry(f"{largura}x{altura}")
    win.grab_set()
    return win


def _atualizar_empty_state(tree, total_itens):
    """Mostra/esconde label de estado vazio sobre o treeview."""
    lbl = getattr(tree, "_empty_label", None)
    if total_itens > 0:
        if lbl:
            lbl.place_forget()
        return
    parent = tree.master  # container frame
    if not lbl:
        lbl = ctk.CTkLabel(
            parent, text="Nenhum item encontrado",
            font=cfg.FONTE_NORMAL, text_color=cfg.COR_TEXTO_MUTED,
        )
        tree._empty_label = lbl
    lbl.place(relx=0.5, rely=0.45, anchor="center")


def preencher_tree_simples(tree, dados, colunas_fn, tags_fn=None, iid_fn=None):
    """Limpa e preenche um treeview com dados.

    dados:       lista de dicts
    colunas_fn:  fn(item) -> tupla de valores para as colunas
    tags_fn:     fn(idx, item) -> tupla de tags. Se None, usa odd/even.
    """
    from ui.grid_column_filter import grid_filtro_preparar_recarga

    grid_filtro_preparar_recarga(tree)
    try:
        colunas_tree = tuple(tree.cget("columns"))
    except Exception:
        colunas_tree = ()
    mascarar_primeira_coluna_id = bool(colunas_tree) and str(colunas_tree[0]).lower() == "id"

    for idx, item in enumerate(dados):
        if tags_fn:
            tags = tags_fn(idx, item)
        else:
            tags = ("even" if idx % 2 == 0 else "odd",)
        values = tuple(colunas_fn(item))
        real_id = None
        if mascarar_primeira_coluna_id and values:
            try:
                real_id = int(values[0])
                values = (idx + 1, *values[1:])
            except (ValueError, TypeError):
                real_id = None
        kwargs = {
            "values": values,
            "tags": tags,
        }
        if iid_fn is not None:
            kwargs["iid"] = str(iid_fn(item))
        elif real_id is not None:
            kwargs["iid"] = str(real_id)
        tree.insert("", "end", **kwargs)
    _atualizar_empty_state(tree, len(dados))
    # Garantir que scroll começa do topo (evita primeira linha oculta)
    tree.yview_moveto(0)
    # Atualizar status bar se o app tiver o método
    try:
        app = tree.winfo_toplevel()
        if hasattr(app, "set_status"):
            n = len(dados)
            app.set_status(
                f"{n} {'item' if n == 1 else 'itens'}" if n else "Nenhum item",
            )
    except Exception:
        pass


def obter_selecionado_tree(tree, col_idx=0):
    """Retorna o valor da coluna col_idx do item selecionado, ou None."""
    sel = tree.selection()
    if not sel:
        return None
    try:
        return int(sel[0])
    except (ValueError, TypeError):
        pass
    values = tree.item(sel[0], "values")
    if not values:
        return None
    try:
        return int(values[col_idx])
    except (ValueError, IndexError):
        return None


# ─── Validação inline ───────────────────────────────────────────────────────

def marcar_campo_invalido(entry):
    """Marca visualmente um CTkEntry como inválido (borda vermelha)."""
    entry.configure(border_color=cfg.COR_PERIGO, border_width=2)


def limpar_campo_invalido(entry):
    """Remove a marcação de inválido de um CTkEntry."""
    entry.configure(border_color=("#979DA2", "#565B5E"), border_width=1)


def validar_campos_obrigatorios(campos):
    """Valida que todos os entries têm valor. Retorna True se OK.

    campos: lista de CTkEntry
    Marca os vazios com borda vermelha e limpa os preenchidos.
    """
    todos_ok = True
    for entry in campos:
        valor = entry.get().strip() if hasattr(entry, "get") else ""
        if not valor:
            marcar_campo_invalido(entry)
            todos_ok = False
        else:
            limpar_campo_invalido(entry)
    return todos_ok


# ─── Loading overlay ────────────────────────────────────────────────────────

class LoadingOverlay:
    """Overlay semi-transparente com mensagem de carregamento.

    Uso:
        overlay = LoadingOverlay(parent, "Exportando...")
        # ... operação ...
        overlay.destroy()
    """

    def __init__(self, parent, texto="Processando..."):
        self._frame = ctk.CTkFrame(
            parent, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD,
            border_width=1, border_color=cfg.COR_BORDA,
        )
        self._frame.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(
            self._frame, text="⏳", font=("Segoe UI", 28),
        ).pack(padx=30, pady=(20, 5))
        ctk.CTkLabel(
            self._frame, text=texto, font=cfg.FONTE_NORMAL,
            text_color=cfg.COR_TEXTO_MUTED,
        ).pack(padx=30, pady=(0, 20))
        self._frame.lift()
        parent.update_idletasks()

    def destroy(self):
        if self._frame.winfo_exists():
            self._frame.destroy()


# ─── Tooltip para Treeview ──────────────────────────────────────────────────

class TreeviewTooltip:
    """Tooltip que aparece ao passar o mouse sobre células de um treeview.

    Uso:
        TreeviewTooltip(tree, col_id="categoria", text_fn=fn)
        onde fn(row_values) -> str retorna o texto do tooltip.
    """

    def __init__(self, tree, col_id, text_fn):
        self._tree = tree
        self._col_id = col_id
        self._text_fn = text_fn
        self._tip = None
        self._last_iid = None
        tree.bind("<Motion>", self._on_motion)
        tree.bind("<Leave>", self._hide)

    def _on_motion(self, event):
        iid = self._tree.identify_row(event.y)
        col = self._tree.identify_column(event.x)
        # Mapear col (#1, #2, ...) para col_id
        try:
            col_idx = int(col.replace("#", "")) - 1
            cols = self._tree["columns"]
            if col_idx < 0 or col_idx >= len(cols):
                self._hide()
                return
            atual_col = cols[col_idx]
        except (ValueError, IndexError):
            self._hide()
            return

        if atual_col != self._col_id or not iid:
            self._hide()
            return

        if iid == self._last_iid:
            return

        values = self._tree.item(iid, "values")
        texto = self._text_fn(values) if values else ""
        if not texto:
            self._hide()
            return

        self._last_iid = iid
        self._hide()
        self._tip = tk.Toplevel(self._tree)
        self._tip.wm_overrideredirect(True)
        self._tip.wm_attributes("-topmost", True)
        lbl = tk.Label(
            self._tip, text=texto, background="#fffde7",
            foreground="#333", font=("Segoe UI", 10),
            relief="solid", borderwidth=1, padx=8, pady=4,
        )
        lbl.pack()
        x = self._tree.winfo_rootx() + event.x + 16
        y = self._tree.winfo_rooty() + event.y + 16
        self._tip.wm_geometry(f"+{x}+{y}")

    def _hide(self, event=None):
        self._last_iid = None
        if self._tip:
            self._tip.destroy()
            self._tip = None
