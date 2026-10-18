# -*- coding: utf-8 -*-
"""Area e linhas de itens."""
import logging

from export import _lazy
from export.excel_styles import (
    _get_style_from_template,
    _get_style_with_num_format,
    _style_with_right_border,
)

log = logging.getLogger(__name__)


# ── Helpers de _preparar_area_itens ─────────────────────────────────────────

def _detectar_merges(tpl_sheet, item_first, item_last):
    """Detecta padrões de merge para linhas de item e pós-item.

    Retorna (item_row_merges, post_item_merges).
    """
    item_row_merges = {}
    post_item_merges = {}

    for rlo, rhi, clo, chi in tpl_sheet.merged_cells:
        if item_first is not None and rlo <= item_first < rhi:
            for c in range(clo, chi):
                item_row_merges[c] = (clo, chi - 1)
        if item_last is not None and rlo > item_last:
            for r in range(rlo, rhi):
                post_item_merges.setdefault(r, []).append((clo, chi - 1))

    return item_row_merges, post_item_merges


def _remover_merges_pos_itens(ws, item_last):
    """Remove merges herdados do xl_copy na área pós-itens."""
    try:
        old_merges = ws._Worksheet__merged_ranges
        ws._Worksheet__merged_ranges = [
            m for m in old_merges if m[1] <= item_last
        ]
    except AttributeError:
        log.debug("Não foi possível acessar __merged_ranges do worksheet", exc_info=True)


def _copiar_altura_linhas(tpl_sheet, ws, item_first, item_last, extra_rows):
    """Copia a altura da linha de item do template para linhas extras."""
    try:
        rowinfo = tpl_sheet.rowinfo_map.get(item_first)
        if rowinfo and rowinfo.height:
            for r in range(item_last + 1, item_last + 1 + extra_rows):
                ws.row(r).height = rowinfo.height
                ws.row(r).height_mismatch = True
    except (AttributeError, TypeError):
        log.debug("Falha ao copiar altura de linha para linhas extras", exc_info=True)


def _deslocar_conteudo_pos_itens(rb, ws, tpl_sheet, layout, extra_rows,
                                  post_item_merges, item_row_merges, ncols, nrows):
    """Desloca conteúdo pós-itens para baixo e limpa linhas extras."""
    item_last = layout["item_last_row"]
    xlrd = _lazy.xlrd

    # Deslocar de baixo para cima
    for r in range(nrows - 1, item_last, -1):
        new_r = r + extra_rows
        merges_nesta_linha = post_item_merges.get(r, [])
        cols_em_merge = set()

        for clo, chi in merges_nesta_linha:
            try:
                val = tpl_sheet.cell_value(r, clo)
                st = _get_style_from_template(rb, r, clo)
                ws.write_merge(new_r, new_r, clo, chi, val, st)
                for c in range(clo, chi + 1):
                    cols_em_merge.add(c)
                if chi > clo:
                    ws.write(new_r, chi, "", _get_style_from_template(rb, r, chi))
            except (IndexError, AttributeError):
                log.warning("Falha ao deslocar merge pós-itens row %d -> %d, cols %d-%d",
                            r, new_r, clo, chi, exc_info=True)

        for c in range(ncols):
            if c in cols_em_merge:
                continue
            try:
                val = tpl_sheet.cell_value(r, c)
                ctype = tpl_sheet.cell_type(r, c)
                st = _get_style_from_template(rb, r, c)
                ws.write(new_r, c, "" if ctype == xlrd.XL_CELL_EMPTY else val, st)
            except (IndexError, AttributeError):
                log.warning("Falha ao deslocar célula pós-itens (%d, %d) -> (%d, %d)",
                            r, c, new_r, c, exc_info=True)

    # Limpar linhas que serão usadas por itens extras
    for r in range(item_last + 1, item_last + 1 + extra_rows):
        cols_escritas = set()
        for c_start, (clo, chi) in sorted(
            {m[0]: m for m in item_row_merges.values()}.items()
        ):
            st = _get_style_from_template(rb, item_last, clo)
            ws.write_merge(r, r, clo, chi, "", st)
            for c in range(clo, chi + 1):
                cols_escritas.add(c)
        for c in range(ncols):
            if c not in cols_escritas:
                ws.write(r, c, "", _get_style_from_template(rb, item_last, c))


# ── Função principal ────────────────────────────────────────────────────────

def _preparar_area_itens(rb, wb, ws, layout, itens, ncols, nrows):
    """Prepara a área de itens: calcula linhas extras, desloca conteúdo pós-itens.

    Retorna (extra_rows, item_row_merges, post_item_merges, _shifted_func).
    """
    _lazy._ensure_excel()
    tpl_sheet = rb.sheet_by_index(0)
    item_first = layout.get("item_first_row")
    item_last = layout.get("item_last_row")

    # Calcular linhas extras
    extra_rows = 0
    if item_first is not None and item_last is not None:
        max_itens_tpl = item_last - item_first + 1
        if len(itens) > max_itens_tpl:
            extra_rows = len(itens) - max_itens_tpl

    # Detectar merges
    item_row_merges, post_item_merges = _detectar_merges(tpl_sheet, item_first, item_last)

    # Preparar área se há linhas extras
    if extra_rows > 0 and item_last is not None:
        _remover_merges_pos_itens(ws, item_last)
        _copiar_altura_linhas(tpl_sheet, ws, item_first, item_last, extra_rows)
        _deslocar_conteudo_pos_itens(
            rb, ws, tpl_sheet, layout, extra_rows,
            post_item_merges, item_row_merges, ncols, nrows,
        )

    def _shifted(row_ref):
        if row_ref is not None and item_last is not None and row_ref > item_last:
            return row_ref + extra_rows
        return row_ref

    return extra_rows, item_row_merges, post_item_merges, _shifted


# ── Helpers de _escrever_itens ──────────────────────────────────────────────

def _write_item_cell(ws, rb, row, col, value, src_row):
    """Escreve uma célula de item com estilo do template."""
    ws.write(row, col, value, _get_style_from_template(rb, src_row, col))


def _write_item_descricao(ws, rb, row, desc_col, descricao, src_row,
                           is_extra, item_row_merges):
    """Escreve descrição do item, com merge e wrap text se necessário."""
    st = _get_style_from_template(rb, src_row, desc_col)
    # Habilitar wrap text para que descrições longas fiquem visíveis
    st.alignment.wrap = 1
    if is_extra and desc_col in item_row_merges:
        clo, chi = item_row_merges[desc_col]
        ws.write_merge(row, row, clo, chi, descricao, st)
    else:
        ws.write(row, desc_col, descricao, st)


def _write_item_total(ws, rb, row, item_total_col, preco_total, src_row,
                       is_extra, item_row_merges, has_wide_cols, ncols):
    """Escreve preço total do item, com merge e borda se necessário."""
    if has_wide_cols and item_total_col == ncols - 2:
        st = _style_with_right_border(rb, src_row, item_total_col)
        st.num_format_str = 'R$ #,##0.00'
    else:
        st = _get_style_with_num_format(rb, src_row, item_total_col)
    if is_extra and item_total_col in item_row_merges:
        clo, chi = item_row_merges[item_total_col]
        ws.write_merge(row, row, clo, chi, preco_total, st)
    else:
        ws.write(row, item_total_col, preco_total, st)


def _escrever_itens(rb, ws, layout, itens, extra_rows, item_row_merges,
                     has_wide_cols, ncols):
    """Escreve as linhas de itens no worksheet.

    Retorna total_geral (soma dos preços totais).
    """
    total_geral = 0.0
    item_first = layout.get("item_first_row")
    item_last = layout.get("item_last_row")
    desc_col = layout.get("item_desc_col", 3)
    price_col = layout.get("item_price_col")
    item_total_col = layout.get("item_total_col")
    prazo_col = layout.get("item_prazo_col")

    if item_first is None or item_last is None:
        return total_geral

    style_ref_row = item_last

    # Calcular largura efetiva da coluna de descrição (em caracteres)
    tpl_sheet = rb.sheet_by_index(0)
    desc_width_chars = 0
    # Verificar se descrição usa merge
    desc_merge_end = desc_col
    for rlo, rhi, clo, chi in tpl_sheet.merged_cells:
        if clo == desc_col and item_first <= rlo <= item_last:
            desc_merge_end = chi - 1  # chi é exclusivo
            break
    # Somar larguras das colunas do merge
    for c in range(desc_col, desc_merge_end + 1):
        ci = tpl_sheet.colinfo_map.get(c)
        if ci:
            desc_width_chars += ci.width / 256
        else:
            desc_width_chars += 10  # largura padrão
    # Altura base da linha de item (do template)
    ri = tpl_sheet.rowinfo_map.get(item_first)
    base_row_height = ri.height if ri and ri.height else 300  # ~15pt padrão

    for i, item in enumerate(itens):
        row = item_first + i
        src_row = row if row <= item_last else style_ref_row
        is_extra = row > item_last

        preco_total = item.get("preco_total", 0) or 0
        if preco_total == 0:
            preco_total = (item.get("quantidade") or 0) * (item.get("preco_unitario") or 0)
        total_geral += preco_total

        try:
            _write_item_cell(ws, rb, row, 0, item.get("item_numero", i + 1), src_row)
            _write_item_cell(ws, rb, row, 1, item.get("quantidade", 0) or 0, src_row)
            _write_item_cell(ws, rb, row, 2, item.get("unidade", "UN") or "UN", src_row)
        except (IndexError, AttributeError):
            log.warning("Falha ao escrever campos base do item %d em row %d", i + 1, row, exc_info=True)

        descricao = item.get("descricao", "") or ""
        try:
            _write_item_descricao(ws, rb, row, desc_col,
                                   descricao,
                                   src_row, is_extra, item_row_merges)
        except (IndexError, AttributeError):
            log.warning("Falha ao escrever descrição do item %d em row %d", i + 1, row, exc_info=True)

        # Ajustar altura da linha se o texto da descrição precisar de wrap
        if descricao and desc_width_chars > 0:
            # Fator 0.85: textos em maiúsculas e com acentos ocupam mais largura
            effective_width = int(desc_width_chars * 0.85)
            if effective_width > 0:
                num_lines = max(1, -(-len(descricao) // effective_width))  # ceil division
                if num_lines > 1:
                    ws.row(row).height = base_row_height * num_lines
                    ws.row(row).height_mismatch = True

        if price_col is not None:
            try:
                ws.write(row, price_col, item.get("preco_unitario", 0) or 0,
                         _get_style_with_num_format(rb, src_row, price_col))
            except (IndexError, AttributeError):
                log.warning("Falha ao escrever preço unitário do item %d em row %d", i + 1, row, exc_info=True)

        if item_total_col is not None:
            try:
                _write_item_total(ws, rb, row, item_total_col, preco_total,
                                   src_row, is_extra, item_row_merges,
                                   has_wide_cols, ncols)
            except (IndexError, AttributeError):
                log.warning("Falha ao escrever preço total do item %d em row %d", i + 1, row, exc_info=True)

        if prazo_col is not None:
            try:
                _write_item_cell(ws, rb, row, prazo_col,
                                  item.get("prazo_entrega", "") or "", src_row)
            except (IndexError, AttributeError):
                log.warning("Falha ao escrever prazo do item %d em row %d", i + 1, row, exc_info=True)

    # Limpar linhas de itens não utilizadas (evita "0" soltos no template)
    max_itens_tpl = item_last - item_first + 1
    if len(itens) < max_itens_tpl:
        # Detectar merges nas linhas de item para limpar corretamente
        tpl_sheet = rb.sheet_by_index(0)
        item_merges_by_row = {}
        for rlo, rhi, clo, chi in tpl_sheet.merged_cells:
            if item_first <= rlo <= item_last:
                item_merges_by_row.setdefault(rlo, []).append((clo, chi - 1))

        for r in range(item_first + len(itens), item_last + 1):
            cols_escritas = set()
            # Limpar merged cells primeiro
            for clo, chi in item_merges_by_row.get(r, []):
                st = _get_style_from_template(rb, r, clo)
                ws.write_merge(r, r, clo, chi, "", st)
                for c in range(clo, chi + 1):
                    cols_escritas.add(c)
            # Limpar células individuais
            for c in range(ncols):
                if c not in cols_escritas:
                    ws.write(r, c, "", _get_style_from_template(rb, r, c))

    layout["item_last_row_original"] = item_last
    layout["item_last_row"] = item_first + len(itens) - 1
    return total_geral
