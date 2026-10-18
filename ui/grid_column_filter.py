# -*- coding: utf-8 -*-
"""Filtro por coluna com selecao multipla e busca por coluna."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

import config as cfg
from ui.components import ScrollablePageShell

_EMPTY_CELL = "\u0000\u0000_GRID_EMPTY_\u0000\u0000"
_TREE_STATE: dict[int, dict] = {}


def _norm_colunas(spec: list) -> list[tuple[str, str]]:
    out = []
    for item in spec:
        if item and len(item) >= 2:
            out.append((str(item[0]), str(item[1])))
    return out


def grid_filtro_notificar_dados_alterados(tree: ttk.Treeview) -> None:
    """Chamar quando a grade for recarregada."""
    _TREE_STATE.pop(id(tree), None)


def grid_filtro_preparar_recarga(tree: ttk.Treeview) -> None:
    """Limpa filtro ativo e remove todos os itens, inclusive os ocultos."""
    grid_filtro_limpar(tree)
    try:
        roots = list(tree.get_children(""))
        if roots:
            tree.delete(*roots)
    except tk.TclError:
        pass


def grid_filtro_vincular_destroy(tree: ttk.Treeview) -> None:
    """Limpa estado interno do widget ao destruir a tree."""
    tree.bind(
        "<Destroy>",
        lambda _evt, tid=id(tree): _TREE_STATE.pop(tid, None),
        add="+",
    )


def _state(tree: ttk.Treeview) -> dict:
    key = id(tree)
    if key not in _TREE_STATE:
        _TREE_STATE[key] = {
            "kind": "headings",
            "criteria": {},
            "flat_order": None,
            "tree_snap": None,
        }
    return _TREE_STATE[key]


def _flat_snapshot(tree: ttk.Treeview) -> list[str]:
    return list(tree.get_children(""))


def _cell_value_flat(tree: ttk.Treeview, iid: str, col: str) -> str:
    try:
        value = str(tree.set(iid, col)).strip()
    except tk.TclError:
        value = ""
    return _EMPTY_CELL if value == "" else value


def _headings_row_matches_sets(
    tree: ttk.Treeview,
    iid: str,
    criteria: dict[str, frozenset[str]],
) -> bool:
    for col, allowed in criteria.items():
        if not allowed:
            continue
        if _cell_value_flat(tree, iid, col) not in allowed:
            return False
    return True


def _flat_reattach_all(tree: ttk.Treeview, order: list[str]) -> None:
    for iid in list(tree.get_children("")):
        try:
            tree.detach(iid)
        except tk.TclError:
            pass
    for iid in order:
        if tree.exists(iid):
            try:
                tree.move(iid, "", "end")
            except tk.TclError:
                pass


def _flat_apply(tree: ttk.Treeview, criteria: dict[str, frozenset[str]]) -> None:
    st = _state(tree)
    st["kind"] = "headings"
    crit = {k: frozenset(v) for k, v in criteria.items() if v}
    st["criteria"] = {k: set(v) for k, v in crit.items()}
    order = st.get("flat_order")
    if order is None:
        order = _flat_snapshot(tree)
        st["flat_order"] = order
    _flat_reattach_all(tree, order)
    if not crit:
        return
    for iid in order:
        if not tree.exists(iid):
            continue
        if not _headings_row_matches_sets(tree, iid, crit):
            try:
                tree.detach(iid)
            except tk.TclError:
                pass


def _collect_distinct_flat(tree: ttk.Treeview, col_ids: list[str]) -> dict[str, list[str]]:
    st = _TREE_STATE.get(id(tree), {})
    all_iids = st.get("flat_order") or list(tree.get_children(""))
    per_col: dict[str, set[str]] = {col: set() for col in col_ids}
    for iid in all_iids:
        if not tree.exists(iid):
            continue
        for col in col_ids:
            per_col[col].add(_cell_value_flat(tree, iid, col))
    out: dict[str, list[str]] = {}
    for col in col_ids:
        out[col] = sorted(
            per_col[col],
            key=lambda value: (0 if value == _EMPTY_CELL else 1, value.lower()),
        )
    return out


def _tree_snapshot(tree: ttk.Treeview) -> list[tuple[str, str, int]]:
    snap: list[tuple[str, str, int]] = []

    def walk(parent: str) -> None:
        for iid in tree.get_children(parent):
            snap.append((iid, parent, tree.index(iid)))
            walk(iid)

    walk("")
    return snap


def _tree_restore(tree: ttk.Treeview, snap: list[tuple[str, str, int]]) -> None:
    for iid, _, _ in reversed(snap):
        if tree.exists(iid):
            try:
                tree.detach(iid)
            except tk.TclError:
                pass
    for iid, parent, idx in snap:
        if tree.exists(iid):
            try:
                tree.move(iid, parent, idx)
            except tk.TclError:
                pass


def _tree_nodes_postorder(tree: ttk.Treeview) -> list[str]:
    out: list[str] = []

    def walk(parent: str) -> None:
        for iid in tree.get_children(parent):
            walk(iid)
        if parent != "":
            out.append(parent)

    for root in tree.get_children(""):
        walk(root)
    return out


def _node_text_key(tree: ttk.Treeview, iid: str) -> str:
    text = (tree.item(iid, "text") or "").strip()
    return _EMPTY_CELL if text == "" else text


def _collect_distinct_tree(tree: ttk.Treeview) -> list[str]:
    found: set[str] = set()

    def walk(parent: str) -> None:
        for iid in tree.get_children(parent):
            found.add(_node_text_key(tree, iid))
            walk(iid)

    walk("")
    return sorted(
        found,
        key=lambda value: (0 if value == _EMPTY_CELL else 1, value.lower()),
    )


def _tree_apply_set_filter(tree: ttk.Treeview, selected: frozenset[str]) -> None:
    st = _state(tree)
    st["kind"] = "tree"
    st["criteria"] = set(selected)
    snap = st.get("tree_snap")
    if snap is None:
        snap = _tree_snapshot(tree)
        st["tree_snap"] = snap
    _tree_restore(tree, snap)
    if not selected:
        return

    nodes = _tree_nodes_postorder(tree)
    keep: dict[str, bool] = {}
    for iid in nodes:
        self_ok = _node_text_key(tree, iid) in selected
        child_ok = any(keep.get(child, False) for child in tree.get_children(iid))
        keep[iid] = self_ok or child_ok

    for iid in nodes:
        if not keep.get(iid, False) and tree.exists(iid):
            try:
                tree.detach(iid)
            except tk.TclError:
                pass


def grid_filtro_limpar(tree: ttk.Treeview) -> None:
    st = _TREE_STATE.get(id(tree))
    if not st:
        return
    if st.get("kind") == "tree":
        snap = st.get("tree_snap")
        if snap:
            _tree_restore(tree, snap)
    else:
        order = st.get("flat_order")
        if order:
            _flat_reattach_all(tree, order)
    _TREE_STATE.pop(id(tree), None)


def _display_val(value: str) -> str:
    if value == _EMPTY_CELL:
        return "(vazio)"
    if len(value) > 70:
        return value[:67] + "..."
    return value


def _search_text(value: str) -> str:
    if value == _EMPTY_CELL:
        return "vazio"
    return value


def _filtrar_valores_busca(valores: list[str], query: str) -> list[str]:
    q = (query or "").strip().casefold()
    if not q:
        return list(valores)
    return [value for value in valores if q in _search_text(value).casefold()]


def _match_unico_busca(valores: list[str], query: str) -> str | None:
    q = (query or "").strip()
    if not q:
        return None
    encontrados = _filtrar_valores_busca(valores, q)
    if not encontrados:
        return None
    q_norm = q.casefold()
    exatos = [value for value in encontrados if _search_text(value).casefold() == q_norm]
    if len(exatos) == 1:
        return exatos[0]
    if len(encontrados) == 1:
        return encontrados[0]
    return None


def _texto_status_busca(valores: list[str], query: str) -> str:
    query = (query or "").strip()
    if not query:
        return f"{len(valores)} opcoes"
    encontrados = _filtrar_valores_busca(valores, query)
    if not encontrados:
        return "Nenhum resultado"
    if len(encontrados) == 1:
        return _display_val(encontrados[0])
    return f"{len(encontrados)} resultados"


def _prev_criteria_sets(prev: dict) -> dict[str, set[str]]:
    raw = prev.get("criteria") or {}
    out: dict[str, set[str]] = {}
    for key, value in raw.items():
        if isinstance(value, (set, frozenset)):
            out[str(key)] = set(value)
        elif isinstance(value, str) and value:
            continue
    return out


def _mb_estilo_categoria(parent) -> tuple[tk.Menubutton, tk.Menu, tk.StringVar]:
    var = tk.StringVar(value="(todos)")
    mb = tk.Menubutton(
        parent,
        textvariable=var,
        relief=tk.FLAT,
        borderwidth=1,
        highlightthickness=1,
        highlightbackground="#c8c8c8",
        highlightcolor=cfg.COR_INFO,
        bg="#f8f9fa",
        activebackground="#e9ecef",
        font=cfg.FONTE_HELPER,
        padx=10,
        pady=5,
        anchor="w",
        width=36,
    )
    menu = tk.Menu(mb, tearoff=0)
    mb.config(menu=menu)
    return mb, menu, var


def _atualizar_resumo_select(
    summary_var: tk.StringVar,
    vars_list: list[tuple[str, tk.BooleanVar]],
) -> None:
    selected = [value for value, bool_var in vars_list if bool_var.get()]
    if not selected:
        summary_var.set("(todos)")
    elif len(selected) == 1:
        summary_var.set(_display_val(selected[0])[:42])
    else:
        summary_var.set(f"{len(selected)} selecionados")


def _montar_menu_coluna(
    menu: tk.Menu,
    valores: list[str],
    prev: set[str],
    summary_var: tk.StringVar,
):
    vars_list: list[tuple[str, tk.BooleanVar]] = []
    vars_map: dict[str, tk.BooleanVar] = {}

    for value in valores:
        bool_var = tk.BooleanVar(value=value in prev)
        vars_list.append((value, bool_var))
        vars_map[value] = bool_var

    def refresh() -> None:
        _atualizar_resumo_select(summary_var, vars_list)

    def rebuild(query: str = "") -> None:
        filtrados = _filtrar_valores_busca(valores, query)
        menu.delete(0, "end")

        def marcar_exibidos() -> None:
            alvo = filtrados if query.strip() else valores
            for value in alvo:
                vars_map[value].set(True)
            refresh()

        def limpar_coluna() -> None:
            for _, bool_var in vars_list:
                bool_var.set(False)
            refresh()

        menu.add_command(
            label="Marcar exibidos" if query.strip() else "Marcar todos",
            command=marcar_exibidos,
        )
        menu.add_command(label="Limpar coluna", command=limpar_coluna)
        menu.add_separator()

        if not filtrados:
            menu.add_command(
                label="Nenhum resultado para a busca atual",
                state="disabled",
            )
        else:
            for value in filtrados:
                menu.add_checkbutton(
                    label=_display_val(value),
                    variable=vars_map[value],
                    command=refresh,
                )
        refresh()

    rebuild("")
    return vars_list, rebuild


def _criar_bloco_filtro_coluna(
    parent,
    label: str,
    valores: list[str],
    prev: set[str],
) -> list[tuple[str, tk.BooleanVar]]:
    card = ctk.CTkFrame(parent, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
    card.pack(fill="x", pady=5)

    top = ctk.CTkFrame(card, fg_color="transparent")
    top.pack(fill="x", padx=12, pady=(8, 4))
    ctk.CTkLabel(
        top,
        text=f"{label}:",
        width=130,
        anchor="w",
        font=cfg.FONTE_LABEL_BOLD,
    ).pack(side="left", pady=4)

    if not valores:
        ctk.CTkLabel(
            top,
            text="(sem valores)",
            text_color="gray50",
        ).pack(side="left", pady=4)
        return []

    mb, menu, summary_var = _mb_estilo_categoria(top)
    mb.pack(side="left", padx=(0, 12), pady=2)
    vars_list, rebuild_menu = _montar_menu_coluna(
        menu,
        valores,
        prev,
        summary_var,
    )

    busca_row = ctk.CTkFrame(card, fg_color="transparent")
    busca_row.pack(fill="x", padx=12, pady=(0, 10))
    busca = ctk.CTkEntry(
        busca_row,
        width=220,
        placeholder_text=f"Pesquisar {label.lower()}...",
    )
    busca.pack(side="left", padx=(130, 8))

    status = ctk.CTkLabel(
        busca_row,
        text=_texto_status_busca(valores, ""),
        text_color="gray45",
        font=cfg.FONTE_HELPER,
        anchor="w",
    )
    status.pack(side="left", fill="x", expand=True)

    sugestoes_frame = ctk.CTkFrame(
        card,
        fg_color="white",
        corner_radius=cfg.CORNER_RADIUS_SM,
        border_width=1,
        border_color=cfg.COR_BORDA,
    )
    sugestoes_inner = ctk.CTkFrame(sugestoes_frame, fg_color="transparent")
    sugestoes_inner.pack(fill="both", expand=True, padx=2, pady=2)
    sugestoes_listbox = tk.Listbox(
        sugestoes_inner,
        height=5,
        font=cfg.FONTE_MINI,
        relief="flat",
        activestyle="none",
        selectbackground=cfg.COR_INFO,
        selectforeground="white",
        exportselection=False,
        cursor="hand2",
    )
    sugestoes_scroll = ttk.Scrollbar(
        sugestoes_inner,
        orient="vertical",
        command=sugestoes_listbox.yview,
    )
    sugestoes_listbox.configure(yscrollcommand=sugestoes_scroll.set)
    sugestoes_listbox.pack(side="left", fill="both", expand=True)
    sugestoes_scroll.pack(side="right", fill="y")
    sugestoes_frame.pack_forget()
    ScrollablePageShell.registrar_scroll_prioritario(sugestoes_listbox)
    sugestoes_data: list[str] = []

    def esconder_sugestoes() -> None:
        sugestoes_data.clear()
        sugestoes_listbox.delete(0, "end")
        sugestoes_frame.pack_forget()

    def mostrar_sugestoes(query: str) -> None:
        sugestoes_data.clear()
        sugestoes_listbox.delete(0, "end")
        if not query:
            esconder_sugestoes()
            return
        encontrados = _filtrar_valores_busca(valores, query)[:8]
        if not encontrados:
            esconder_sugestoes()
            return
        for value in encontrados:
            sugestoes_data.append(value)
            sugestoes_listbox.insert("end", _display_val(value))
        sugestoes_listbox.selection_clear(0, "end")
        sugestoes_listbox.selection_set(0)
        sugestoes_frame.pack(fill="x", padx=12, pady=(0, 10))

    def selecionar_valor(value: str) -> None:
        for _, bool_var in vars_list:
            bool_var.set(False)
        for item_value, bool_var in vars_list:
            if item_value == value:
                bool_var.set(True)
                break
        busca.delete(0, "end")
        busca.insert(0, _display_val(value))
        _atualizar_resumo_select(summary_var, vars_list)
        rebuild_menu(_search_text(value))
        status.configure(text=_display_val(value))
        esconder_sugestoes()

    def atualizar_busca(_evt=None) -> None:
        query = busca.get().strip()
        rebuild_menu(query)
        status.configure(text=_texto_status_busca(valores, query))
        mostrar_sugestoes(query)

    def usar_busca(_evt=None):
        query = busca.get().strip()
        escolhido = _match_unico_busca(valores, query)
        if escolhido is None:
            atualizar_busca()
            return "break"
        selecionar_valor(escolhido)
        return "break"

    def usar_sugestao_selecionada(_evt=None):
        if not sugestoes_data:
            return "break"
        sel = sugestoes_listbox.curselection()
        idx = sel[0] if sel else 0
        if 0 <= idx < len(sugestoes_data):
            selecionar_valor(sugestoes_data[idx])
        return "break"

    def focar_sugestoes(_evt=None):
        if not sugestoes_data:
            return "break"
        sugestoes_listbox.focus_set()
        sugestoes_listbox.selection_clear(0, "end")
        sugestoes_listbox.selection_set(0)
        return "break"

    def hover_sugestao(event):
        if not sugestoes_listbox.size():
            return
        idx = sugestoes_listbox.nearest(event.y)
        if idx < 0:
            return
        sugestoes_listbox.selection_clear(0, "end")
        sugestoes_listbox.selection_set(idx)

    ctk.CTkButton(
        busca_row,
        text="Usar busca",
        width=95,
        height=28,
        fg_color=cfg.COR_INFO,
        hover_color=cfg.COR_INFO_HOVER,
        font=cfg.FONTE_HELPER,
        command=usar_busca,
    ).pack(side="right")

    busca.bind("<KeyRelease>", atualizar_busca)
    busca.bind("<Return>", usar_busca)
    busca.bind("<Down>", focar_sugestoes)

    def limpar_busca(_evt=None):
        busca.delete(0, "end")
        atualizar_busca()
        return "break"

    busca.bind("<Escape>", limpar_busca)
    sugestoes_listbox.bind("<Motion>", hover_sugestao)
    sugestoes_listbox.bind("<ButtonRelease-1>", usar_sugestao_selecionada)
    sugestoes_listbox.bind("<Double-Button-1>", usar_sugestao_selecionada)
    sugestoes_listbox.bind("<Return>", usar_sugestao_selecionada)
    sugestoes_listbox.bind(
        "<Escape>",
        lambda _evt: (busca.focus_set(), esconder_sugestoes(), "break")[2],
    )
    return vars_list


def grid_filtro_abrir_dialogo(
    master,
    tree: ttk.Treeview,
    colunas_spec: list,
    titulo: str = "Filtro por coluna",
    *,
    kind: str = "headings",
) -> None:
    cols = _norm_colunas(colunas_spec)
    if kind == "tree":
        cols = [("#0", "Nome")]

    win = ctk.CTkToplevel(master)
    win.title(titulo)
    win.geometry("620x440")
    win.minsize(500, 320)
    try:
        win.transient(master.winfo_toplevel())
    except tk.TclError:
        pass
    win.grab_set()

    prev = _TREE_STATE.get(id(tree), {})
    prev_sel = _prev_criteria_sets(prev)

    body = ctk.CTkScrollableFrame(win, fg_color=cfg.COR_FUNDO)
    body.pack(fill="both", expand=True, padx=12, pady=12)

    col_vars: dict[str, list[tuple[str, tk.BooleanVar]]] = {}

    if kind == "tree":
        valores = _collect_distinct_tree(tree)
        if not valores:
            ctk.CTkLabel(
                body,
                text="Nao ha itens na arvore para filtrar.",
                text_color="gray50",
            ).pack(pady=20)
        else:
            col_vars["#0"] = _criar_bloco_filtro_coluna(
                body,
                "Nome",
                valores,
                prev_sel.get("#0", set()),
            )
    else:
        col_ids = [col_id for col_id, _ in cols]
        distinct = _collect_distinct_flat(tree, col_ids)
        for col_id, label in cols:
            col_vars[col_id] = _criar_bloco_filtro_coluna(
                body,
                label,
                distinct.get(col_id, []),
                prev_sel.get(col_id, set()),
            )

    hint = ctk.CTkLabel(
        win,
        text=(
            "Cada coluna aceita busca. Digite para filtrar os valores daquela coluna; "
            "pressione Enter ou use 'Usar busca' quando houver um resultado unico. "
            "Nada marcado nao filtra a coluna. Com varias colunas marcadas, vale E entre elas."
        ),
        font=cfg.FONTE_HELPER,
        text_color="gray45",
        wraplength=590,
    )
    hint.pack(anchor="w", padx=14, pady=(0, 8))

    footer = ctk.CTkFrame(win, fg_color="transparent")
    footer.pack(fill="x", padx=12, pady=(0, 12))

    def aplicar() -> None:
        if kind == "tree":
            lst = col_vars.get("#0", [])
            selected = frozenset(value for value, bool_var in lst if bool_var.get())
            grid_filtro_limpar(tree)
            if selected:
                _tree_apply_set_filter(tree, selected)
            else:
                grid_filtro_notificar_dados_alterados(tree)
        else:
            criteria: dict[str, frozenset[str]] = {}
            for col_id, lst in col_vars.items():
                selected = frozenset(value for value, bool_var in lst if bool_var.get())
                if selected:
                    criteria[col_id] = selected
            grid_filtro_limpar(tree)
            _flat_apply(tree, criteria)
        win.destroy()

    def limpar_tudo() -> None:
        grid_filtro_limpar(tree)
        grid_filtro_notificar_dados_alterados(tree)
        win.destroy()

    ctk.CTkButton(
        footer,
        text="Aplicar",
        width=100,
        fg_color=cfg.COR_SUCESSO,
        hover_color=cfg.COR_SUCESSO_HOVER,
        command=aplicar,
    ).pack(side="right", padx=(6, 0))
    ctk.CTkButton(
        footer,
        text="Limpar filtro",
        width=120,
        fg_color=cfg.COR_PERIGO,
        hover_color=cfg.COR_PERIGO_HOVER,
        command=limpar_tudo,
    ).pack(side="right", padx=(6, 0))
    ctk.CTkButton(
        footer,
        text="Fechar",
        width=90,
        fg_color=cfg.COR_SECUNDARIA,
        hover_color=cfg.COR_SECUNDARIA_HOVER,
        command=win.destroy,
    ).pack(side="right")


class TreeviewGridFilterMixin:
    """Mixin para App: abre o filtro de qualquer treeview."""

    def _abrir_filtro_grid(
        self,
        tree: ttk.Treeview,
        colunas_spec: list,
        titulo: str = "Filtro",
        *,
        kind: str = "headings",
    ) -> None:
        grid_filtro_abrir_dialogo(
            self,
            tree,
            colunas_spec,
            titulo=titulo,
            kind=kind,
        )
