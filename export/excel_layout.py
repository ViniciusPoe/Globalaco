# -*- coding: utf-8 -*-
"""Varredura do template .xls (posição de campos)."""

import logging
import re

log = logging.getLogger(__name__)


def _build_merge_map(ws):
    """
    Constrói um dicionário (row, col) -> (rlo, rhi, clo, chi) com os limites
    de cada intervalo mesclado ao qual a célula pertence.
    Células que não fazem parte de nenhum merge não aparecem no dict.
    """
    merge_map = {}
    for rlo, rhi, clo, chi in ws.merged_cells:
        for r in range(rlo, rhi):
            for c in range(clo, chi):
                merge_map[(r, c)] = (rlo, rhi, clo, chi)
    return merge_map


def _cell_text(ws, row, col):
    """Retorna o texto string de uma célula (strip), ou '' para outros tipos."""
    try:
        val = ws.cell_value(row, col)
        if isinstance(val, str):
            return val.strip()
    except (IndexError, TypeError, AttributeError):
        log.debug("Falha ao ler texto da célula (%d, %d)", row, col, exc_info=True)
    return ""


# ── Sub-scanners ─────────────────────────────────────────────────────────

def _scan_items_header(ws, nrows, ncols):
    """Localiza a linha do cabeçalho de itens ('ITEM' ou 'It' na col 0)."""
    for r in range(nrows):
        txt = _cell_text(ws, r, 0)
        if txt.lower() in ("item", "it", "it."):
            return r

    # Fallback: procurar por "QUANT" ou "DESC" em qualquer coluna
    for r in range(nrows):
        for c in range(ncols):
            txt = _cell_text(ws, r, c)
            if txt.lower() in ("quant", "quantidade", "qtd", "qt"):
                return r
    return None


def _scan_price_columns(ws, items_header_row, ncols):
    """Identifica colunas de preço, total, descrição e prazo no cabeçalho."""
    price_col = None
    total_col = None
    desc_col = 3  # padrão
    prazo_col = None

    for c in range(ncols):
        txt = _cell_text(ws, items_header_row, c).upper()
        if not txt:
            continue
        if ("PRECO" in txt.replace("Ç", "C").replace("Ã", "A") or
                "PRE" in txt.replace("Ç", "C")):
            if "TOTAL" in txt:
                total_col = c
            elif price_col is None:
                price_col = c
        elif txt in ("DESC", "DESCRIÇÃO", "DESCRICAO", "ESPECIFICAÇÃO"):
            desc_col = c
        elif txt == "PRAZO":
            prazo_col = c

    # Se só encontrou um dos dois, tenta pelo vizinho
    if price_col is not None and total_col is None:
        for c in range(price_col + 1, ncols):
            txt = _cell_text(ws, items_header_row, c).upper()
            if txt and ("TOTAL" in txt or "PREC" in txt.replace("Ç", "C")):
                total_col = c
                break

    if price_col is None and total_col is not None:
        for c in range(total_col - 1, -1, -1):
            txt = _cell_text(ws, items_header_row, c).upper()
            if txt and ("PREC" in txt.replace("Ç", "C") or "UNI" in txt):
                price_col = c
                break

    return price_col, total_col, desc_col, prazo_col


def _scan_total_row(ws, items_header_row, nrows, ncols, total_col):
    """Localiza a linha do total geral."""
    total_row = None

    for r in range(items_header_row + 1, nrows):
        for c in range(1, ncols):
            txt = _cell_text(ws, r, c).upper()
            if txt in ("TOTAL", "TOTAL:", "TOTAL GERAL"):
                total_row = r
                if total_col is None:
                    total_col = c + 1
                break
        if total_row is not None:
            break

    # Fallback: TOTAL na col 0
    if total_row is None:
        for r in range(items_header_row + 1, nrows):
            txt = _cell_text(ws, r, 0).upper()
            if "TOTAL" in txt:
                total_row = r
                if total_col is None:
                    total_col = 1
                break

    return total_row, total_col


def _calc_item_rows(ws, items_header_row, total_row, nrows):
    """Calcula primeira e última linha de dados de itens."""
    item_first = items_header_row + 1
    if total_row is not None:
        return item_first, total_row - 1

    item_last = item_first
    for r in range(item_first, nrows):
        txt_col0 = _cell_text(ws, r, 0).lower()
        if txt_col0 and not txt_col0.replace(".", "").replace(",", "").strip().isdigit():
            stop_keywords = [
                "vendedor", "depto", "cond", "fone", "total",
                "material", "orçamento", "orcamento",
            ]
            if any(kw in txt_col0 for kw in stop_keywords):
                break
        item_last = r
    return item_first, item_last


def _scan_cotacao_number(ws, nrows, ncols, merge_map):
    """Localiza posição do número de cotação no template."""
    inline_re = re.compile(
        r"((?:^N[ºo°]?\s*[:\.]\s*)"
        r"|(?:COTA[ÇC][AÃ]O\s*:\s*))\d",
        re.IGNORECASE,
    )
    label_re = re.compile(
        r"N[ºo°]\s*COTA|COTA[ÇC][AÃ]O\s*:",
        re.IGNORECASE,
    )

    for r in range(min(10, nrows)):
        for c in range(ncols):
            txt = _cell_text(ws, r, c)
            if not txt:
                continue
            # Caso 1: prefixo + dígitos na mesma célula (inline)
            m = inline_re.search(txt)
            if m:
                return r, c, txt[:m.end() - 1], True
            # Caso 2: rótulo sem número (valor na próxima célula ou merge)
            if label_re.search(txt):
                merge_info = merge_map.get((r, c))
                val_col = merge_info[3] if merge_info else c + 1
                if val_col < ncols:
                    return r, val_col, "", False
    return None, None, "", False


def _scan_date(ws, nrows, ncols, merge_map):
    """Localiza posição da data no template."""
    from export import _lazy
    _lazy._ensure_excel()
    xlrd = _lazy.xlrd

    date_labels = ("data:", "data", "emissão:", "emissao:", "emiss", "emissão")

    for r in range(min(12, nrows)):
        for c in range(ncols):
            txt = _cell_text(ws, r, c).lower()
            if not txt:
                continue
            # Rótulo de data
            if any(txt == lbl or txt.startswith(lbl) for lbl in date_labels):
                merge_info = merge_map.get((r, c))
                if merge_info:
                    val_col = merge_info[3]
                    if val_col >= ncols:
                        val_col = c + 1
                else:
                    val_col = c + 1
                return r, val_col, False
            # Data por extenso (mês)
            txt_up = txt.upper()
            if re.search(
                r"\b(JANEIRO|FEVEREIRO|MAR[ÇC]O|ABRIL|MAIO|JUNHO|JULHO|AGOSTO|"
                r"SETEMBRO|OUTUBRO|NOVEMBRO|DEZEMBRO)\b", txt_up,
            ):
                return r, c, True
            # Serial de data
            try:
                cv = ws.cell(r, c)
                if cv.ctype == xlrd.XL_CELL_DATE:
                    return r, c, False
            except (IndexError, AttributeError):
                log.debug("Falha ao verificar tipo de célula de data em (%d, %d)",
                          r, c, exc_info=True)

    # Busca secundária: serial de data no cabeçalho
    for r in range(min(10, nrows)):
        for c in range(ncols):
            try:
                cv = ws.cell(r, c)
                if cv.ctype == xlrd.XL_CELL_DATE:
                    return r, c, False
            except (IndexError, AttributeError):
                log.debug("Falha ao verificar serial de data em (%d, %d)",
                          r, c, exc_info=True)

    return None, None, False


def _match_label(txt_lower, labels):
    """Retorna a chave se txt_lower bate com algum label (normalizado)."""
    normalized = txt_lower.rstrip(":. ")
    for prefix, key in labels:
        if normalized == prefix or normalized.startswith(prefix + " "):
            return key
    return None


# Mapeamento de rótulos → chave no dict de saída
_CLIENT_LABELS = [
    ("cliente", "razao_social"),
    ("cnpj", "cnpj"),
    ("endereço", "endereco"),
    ("endereco", "endereco"),
    ("end", "endereco"),
    ("cidade", "cidade"),
    ("cid", "cidade"),
    ("i.e.", "inscricao_estadual"),
    ("i.e", "inscricao_estadual"),
    ("ie", "inscricao_estadual"),
    ("bairro", "bairro"),
    ("fone", "telefone"),
    ("fax", "fax"),
    ("cep", "cep"),
    ("ao sr(a)", "contato_nome"),
    ("e-mail", "email_cliente"),
    ("email", "email_cliente"),
]

_COND_LABELS = [
    ("cond. pagto", "cond_pagamento"),
    ("cond.pagto", "cond_pagamento"),
    ("cond. pgto", "cond_pagamento"),
    ("cond.pgto", "cond_pagamento"),
    ("faturamento", "cond_pagamento"),
    ("entrega", "prazo_entrega"),
    ("prazo de entrega", "prazo_entrega"),
    ("frete", "frete"),
    ("comprador", "contato_nome"),
    ("transportadora", "transportadora"),
    ("fone transp", "fone_transportadora"),
    ("fone transportadora", "fone_transportadora"),
    ("e-mail", "email_condicoes"),
    ("email", "email_condicoes"),
    ("vendedor", "vendedor"),
]


def _scan_label_fields(ws, ncols, merge_map, labels, row_start, row_end):
    """Varre uma região procurando rótulos conhecidos e suas colunas de valor."""
    fields = {}
    for r in range(row_start, row_end):
        for c in range(ncols):
            txt = _cell_text(ws, r, c)
            if not txt:
                continue
            key = _match_label(txt.lower(), labels)
            if key and key not in fields:
                merge_label = merge_map.get((r, c))
                val_col = merge_label[3] if merge_label else c + 1
                if val_col < ncols:
                    fields[key] = (r, val_col)
    return fields


# ── Função principal ─────────────────────────────────────────────────────

def _scan_layout(rb):
    """
    Varre o template e devolve um dict com as posições de todos os campos
    relevantes para preenchimento da cotação.

    Campos retornados (todos opcionais, ausentes se não encontrados):
      items_header_row, item_first_row, item_last_row,
      item_desc_col, item_price_col, item_total_col,
      total_row, total_col,
      cotacao_row, cotacao_col, cotacao_prefix, cotacao_inline,
      date_row, date_col, date_text_mode,
      client_fields, cond_fields, ncols, nrows
    """
    from export import _lazy
    _lazy._ensure_excel()

    ws = rb.sheet_by_index(0)
    nrows = ws.nrows
    ncols = ws.ncols
    merge_map = _build_merge_map(ws)

    layout = {
        "nrows": nrows,
        "ncols": ncols,
        "client_fields": {},
        "cond_fields": {},
        "cotacao_inline": False,
        "cotacao_prefix": "",
        "date_text_mode": False,
    }

    # 1. Cabeçalho de itens
    items_header_row = _scan_items_header(ws, nrows, ncols)
    if items_header_row is None:
        return layout
    layout["items_header_row"] = items_header_row

    # 2. Colunas de preço e descrição
    price_col, total_col, desc_col, prazo_col = _scan_price_columns(
        ws, items_header_row, ncols,
    )
    layout["item_desc_col"] = desc_col
    layout["item_price_col"] = price_col
    layout["item_total_col"] = total_col
    if prazo_col is not None:
        layout["item_prazo_col"] = prazo_col

    # 3. Linha do total geral
    total_row, total_col = _scan_total_row(
        ws, items_header_row, nrows, ncols, total_col,
    )
    layout["total_row"] = total_row
    layout["total_col"] = total_col
    layout["item_price_col"] = price_col
    layout["item_total_col"] = total_col

    # 4. Intervalo de linhas de itens
    item_first, item_last = _calc_item_rows(ws, items_header_row, total_row, nrows)
    layout["item_first_row"] = item_first
    layout["item_last_row"] = item_last

    # 5. Número de cotação
    cot_row, cot_col, cot_prefix, cot_inline = _scan_cotacao_number(
        ws, nrows, ncols, merge_map,
    )
    if cot_row is not None:
        layout["cotacao_row"] = cot_row
        layout["cotacao_col"] = cot_col
        layout["cotacao_prefix"] = cot_prefix
        layout["cotacao_inline"] = cot_inline

    # 6. Data
    d_row, d_col, d_text_mode = _scan_date(ws, nrows, ncols, merge_map)
    if d_row is not None:
        layout["date_row"] = d_row
        layout["date_col"] = d_col
        layout["date_text_mode"] = d_text_mode

    # 7. Campos do cliente (entre linha 5 e cabeçalho de itens)
    layout["client_fields"] = _scan_label_fields(
        ws, ncols, merge_map, _CLIENT_LABELS, 5, items_header_row,
    )

    # 8. Campos de condições de fornecimento (após total até fim)
    cond_start = total_row + 1 if total_row is not None else items_header_row + 1
    layout["cond_fields"] = _scan_label_fields(
        ws, ncols, merge_map, _COND_LABELS, cond_start, nrows - 5,
    )

    return layout
