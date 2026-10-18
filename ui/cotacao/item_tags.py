# -*- coding: utf-8 -*-
"""Tags visuais da tree de itens (desconto / acréscimo / zebra)."""

from utils import fmt_money


def tag_desconto_item(item: dict) -> tuple:
    """Retorna ('com_desconto',), ('com_acrescimo',) ou ()."""
    base = item.get("base_preco_unitario")
    preco = item.get("preco_unitario", 0)
    if base is not None and preco < base - 0.001:
        return ("com_desconto",)
    if base is not None and preco > base + 0.001:
        return ("com_acrescimo",)
    return ()


def row_tags_for_item(item: dict, idx: int) -> tuple:
    """Tags ttk.Treeview: even/odd + estado de preço."""
    row_tag = "even" if (idx % 2 == 0) else "odd"
    desc_tag = tag_desconto_item(item)
    if desc_tag and desc_tag[0] == "com_desconto":
        return (f"com_desconto_{row_tag}",)
    if desc_tag and desc_tag[0] == "com_acrescimo":
        return (f"com_acrescimo_{row_tag}",)
    return (row_tag,)


def tree_row_values(item: dict) -> tuple:
    """Valores de uma linha da tabela de itens."""
    return (
        item["item_numero"],
        f"{item['quantidade']:.2f}".replace(".", ","),
        item["unidade"],
        item["descricao"],
        item.get("fornecedor", ""),
        fmt_money(item["preco_unitario"]),
        fmt_money(item["preco_total"]),
    )
