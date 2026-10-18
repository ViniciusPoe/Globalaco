# -*- coding: utf-8 -*-
"""Mixin com helpers de ordenação e cores alternadas para Treeviews."""

from config import BITOLAS


class TreeviewHelpersMixin:
    """Adiciona ordenação por coluna e recoloração de linhas alternadas."""

    def _sort_treeview(self, tree, col, numeric=False):
        """Ordena um Treeview clicando no cabeçalho, alternando crescente/decrescente."""
        state = self._tree_sort_state.setdefault(tree, {})
        reverse = not state.get(col, False)
        state[col] = reverse

        # Atualizar indicadores ▲/▼ nos headings
        col_texts = getattr(tree, "_col_texts", {})
        for c in tree["columns"]:
            base = col_texts.get(c, tree.heading(c, "text").split(" ▲")[0].split(" ▼")[0])
            if c == col:
                arrow = " ▼" if reverse else " ▲"
                tree.heading(c, text=base + arrow)
            else:
                tree.heading(c, text=base)

        def to_number(value: str):
            try:
                txt = str(value).strip()
                txt = txt.replace("R$", "").strip()
                txt = txt.replace("%", "").strip()
                txt = txt.replace(".", "").replace(",", ".")
                return float(txt)
            except (ValueError, TypeError):
                return 0.0

        def bitola_order(value: str):
            v = value.strip()
            try:
                return BITOLAS.index(v)
            except ValueError:
                return len(BITOLAS)

        items = []
        for iid in tree.get_children(""):
            val = tree.set(iid, col)
            if col == "bitola":
                key = bitola_order(val)
            elif numeric:
                key = to_number(val)
            else:
                key = str(val)
            items.append((key, iid))

        items.sort(reverse=reverse)

        for index, (_, iid) in enumerate(items):
            tree.move(iid, "", index)
        self._reaplicar_cores_alternadas(tree)

    def _reaplicar_cores_alternadas(self, tree):
        """Reaplica cores alternadas pela ordem visual atual do tree."""
        children = tree.get_children("")
        for idx, iid in enumerate(children):
            row_tag = "even" if (idx % 2 == 0) else "odd"
            if tree is getattr(self, "items_tree", None):
                current = tree.item(iid, "tags")
                if current and any("com_desconto" in str(t) for t in current):
                    tag = f"com_desconto_{row_tag}"
                elif current and any("com_acrescimo" in str(t) for t in current):
                    tag = f"com_acrescimo_{row_tag}"
                else:
                    tag = row_tag
                tree.item(iid, tags=(tag,))
            elif tree is getattr(self, "hist_tree", None):
                current = tree.item(iid, "tags")
                base = "pendente"
                if current:
                    t = str(current[0])
                    if "pedido" in t:
                        base = "pedido"
                    elif "cancelada" in t:
                        base = "cancelada"
                tree.item(iid, tags=(f"{base}_{row_tag}",))
            else:
                tree.item(iid, tags=(row_tag,))
