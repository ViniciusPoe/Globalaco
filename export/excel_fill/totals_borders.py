# -*- coding: utf-8 -*-
"""Totais, bordas e correcao de merges."""
import logging

from export.excel_styles import (
    _get_style_from_template,
    _get_style_with_num_format,
    _style_with_right_border,
)

log = logging.getLogger(__name__)

def _escrever_totais(rb, ws, layout, total_geral, extra_rows, post_item_merges, _shifted, ncols):
    """Escreve o total geral e reescreve rótulos/merges do TOTAL na posição deslocada."""
    total_row = _shifted(layout.get("total_row"))
    total_col = layout.get("total_col")
    src_total_row = layout.get("total_row")
    tpl_sheet_items = rb.sheet_by_index(0)

    if total_row is not None and total_col is not None:
        # Verificar se total_col faz parte de um merge no template
        total_merge = None
        if extra_rows > 0:
            merges_total = post_item_merges.get(src_total_row, [])
            for clo, chi in merges_total:
                if total_col in range(clo, chi + 1):
                    total_merge = (clo, chi)
                    break

        if total_merge:
            clo, chi = total_merge
            st = _get_style_with_num_format(rb, src_total_row, clo)
            try:
                ws.write_merge(total_row, total_row, clo, chi, total_geral, st)
                if chi > clo:
                    last_st = _get_style_from_template(rb, src_total_row, chi)
                    last_st.num_format_str = st.num_format_str
                    ws.write(total_row, chi, "", last_st)
            except Exception:
                log.warning("Falha ao escrever total geral (merge) em row %d", total_row, exc_info=True)
        else:
            try:
                ws.write(total_row, total_col, total_geral,
                         _get_style_with_num_format(rb, src_total_row, total_col))
            except Exception:
                log.warning("Falha ao escrever total geral em (%d, %d)", total_row, total_col, exc_info=True)

        # Reescrever rótulo e merges do TOTAL na posição deslocada
        if extra_rows > 0 and src_total_row is not None:
            merges_total = post_item_merges.get(src_total_row, [])
            cols_escritas = set()
            if total_merge:
                for c in range(total_merge[0], total_merge[1] + 1):
                    cols_escritas.add(c)
            else:
                cols_escritas.add(total_col)
            for clo, chi in merges_total:
                if any(c in cols_escritas for c in range(clo, chi + 1)):
                    continue  # Já escrevemos este merge
                try:
                    val = tpl_sheet_items.cell_value(src_total_row, clo)
                    st = _get_style_from_template(rb, src_total_row, clo)
                    ws.write_merge(total_row, total_row, clo, chi, val, st)
                    for c in range(clo, chi + 1):
                        cols_escritas.add(c)
                    if chi > clo:
                        last_st = _get_style_from_template(rb, src_total_row, chi)
                        ws.write(total_row, chi, "", last_st)
                except Exception:
                    log.warning("Falha ao reescrever merge do TOTAL em row %d, cols %d-%d", total_row, clo, chi, exc_info=True)
            # Reescrever células não-mescladas (rótulo TOTAL, bordas, etc.)
            for c in range(ncols):
                if c in cols_escritas:
                    continue
                try:
                    val = tpl_sheet_items.cell_value(src_total_row, c)
                    st = _get_style_from_template(rb, src_total_row, c)
                    has_border = st.borders.top or st.borders.bottom or st.borders.left or st.borders.right
                    if val or has_border:
                        ws.write(total_row, c, val if val else "", st)
                except Exception:
                    log.warning("Falha ao reescrever célula do TOTAL em (%d, %d)", total_row, c, exc_info=True)

    return total_row


def _escrever_condicoes_pos_itens(rb, ws, layout, dados, _shifted):
    """Escreve condições de fornecimento na área após os itens (deslocada)."""
    cond_fields = layout.get("cond_fields", {})
    cond_valor_map = {
        "cond_pagamento": dados.get("cond_pagamento", ""),
        "prazo_entrega": dados.get("prazo_entrega", ""),
        "frete": dados.get("frete", ""),
        "transportadora": dados.get("transportadora", ""),
        "contato_nome": dados.get("contato_nome", ""),
        "fone_transportadora": dados.get("fone_transportadora", ""),
        "vendedor": (dados.get("vendedor_nome") or "").upper(),
        "email_condicoes": dados.get("email", dados.get("celular", "")),
    }

    for campo, pos in cond_fields.items():
        r, c = pos
        r = _shifted(r)
        valor = cond_valor_map.get(campo, "")
        if valor is None:
            valor = ""
        src_r = pos[0]
        try:
            ws.write(r, c, valor, _get_style_from_template(rb, src_r, c))
        except Exception:
            log.warning("Falha ao escrever condição '%s' em (%d, %d)", campo, r, c, exc_info=True)


def _aplicar_borda_direita(rb, ws, layout, extra_rows, has_wide_cols, ncols, nrows):
    """Aplica borda lateral direita na última coluna (templates com 14+ colunas)."""
    if not has_wide_cols:
        return

    item_last = layout.get("item_last_row")
    border_col = ncols - 1
    tpl_sheet = rb.sheet_by_index(0)
    total_rows_output = nrows + extra_rows
    for row in range(total_rows_output):
        if border_col >= ncols:
            continue
        # Determinar a linha de origem no template para pegar o estilo
        if item_last is not None and row > item_last and row <= item_last + extra_rows:
            src_row = item_last
        elif item_last is not None and row > item_last + extra_rows:
            src_row = row - extra_rows
        else:
            src_row = row
        if src_row >= nrows:
            src_row = nrows - 1
        try:
            val = tpl_sheet.cell_value(src_row, border_col)
            st = _style_with_right_border(rb, src_row, border_col)
            ws.write(row, border_col, val if row == src_row else "", st)
        except Exception:
            log.warning("Falha ao aplicar borda direita em (%d, %d)", row, border_col, exc_info=True)


def _corrigir_bordas_merges(rb, ws, layout, extra_rows, _shifted, extra_written_rows):
    """Corrige bordas de células mescladas que NÃO foram escritas.

    xlutils.copy pode corromper bordas de merged cells.
    """
    tpl_sheet = rb.sheet_by_index(0)
    item_first = layout.get("item_first_row")
    total_row = _shifted(layout.get("total_row"))

    # Determinar as linhas que foram escritas pelo nosso código
    written_rows = set()
    if "date_row" in layout:
        written_rows.add(layout["date_row"])
    if "cotacao_row" in layout:
        written_rows.add(layout["cotacao_row"])
    for pos in layout.get("client_fields", {}).values():
        written_rows.add(pos[0])
    for pos in layout.get("cond_fields", {}).values():
        written_rows.add(_shifted(pos[0]))
    if item_first is not None and layout.get("item_last_row") is not None:
        for r in range(item_first, layout["item_last_row"] + 1):
            written_rows.add(r)
    if total_row is not None:
        written_rows.add(total_row)
    written_rows.update(extra_written_rows)

    for rlo, rhi, clo, chi in tpl_sheet.merged_cells:
        # Deslocar merges que estão abaixo da área de itens original
        new_rlo = _shifted(rlo)
        new_rhi_exc = _shifted(rhi - 1) + 1  # rhi é exclusivo

        # Pular merges que caem na zona de itens (originais ou extras)
        # Usar item_last_row_original para incluir linhas de itens limpas
        item_last_for_range = layout.get("item_last_row_original", layout.get("item_last_row"))
        if item_first is not None and item_last_for_range is not None:
            item_range = set(range(item_first, item_last_for_range + 1))
            if set(range(new_rlo, new_rhi_exc)) & item_range:
                continue

        # Pular merges que sobrepõem linhas escritas
        merge_rows = set(range(new_rlo, new_rhi_exc))
        if merge_rows & written_rows:
            continue
        try:
            xf_first = rb.xf_list[tpl_sheet.cell_xf_index(rlo, clo)]
            xf_last_col = rb.xf_list[tpl_sheet.cell_xf_index(rlo, chi - 1)]
            xf_last_row = rb.xf_list[tpl_sheet.cell_xf_index(rhi - 1, clo)]

            st = _get_style_from_template(rb, rlo, clo)
            st.borders.left = xf_first.border.left_line_style
            st.borders.right = xf_last_col.border.right_line_style
            st.borders.top = xf_first.border.top_line_style
            st.borders.bottom = xf_last_row.border.bottom_line_style

            val = tpl_sheet.cell_value(rlo, clo)
            ws.write_merge(new_rlo, new_rhi_exc - 1, clo, chi - 1, val, st)
        except Exception:
            log.warning("Falha ao corrigir bordas de merge em rows %d-%d, cols %d-%d", new_rlo, new_rhi_exc - 1, clo, chi - 1, exc_info=True)

