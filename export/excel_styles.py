# -*- coding: utf-8 -*-
"""Estilos xlwt copiados do template Excel."""

import logging

from export import _lazy

log = logging.getLogger(__name__)

class _XlwtShim:
    """Delega para _lazy.xlwt após _ensure_excel."""

    def __getattr__(self, name):
        _lazy._ensure_excel()
        return getattr(_lazy.xlwt, name)


xlwt = _XlwtShim()

def _get_style_from_template(rb, row, col):
    """Lê o estilo (bordas, fonte, alinhamento, cores, sublinhado, fundo) de uma célula do template."""
    ws = rb.sheet_by_index(0)
    style = xlwt.XFStyle()

    try:
        xf_idx = ws.cell_xf_index(row, col)
        xf = rb.xf_list[xf_idx]

        # Bordas
        borders = xlwt.Borders()
        borders.top = xf.border.top_line_style
        borders.bottom = xf.border.bottom_line_style
        borders.left = xf.border.left_line_style
        borders.right = xf.border.right_line_style
        borders.top_colour = xf.border.top_colour_index
        borders.bottom_colour = xf.border.bottom_colour_index
        borders.left_colour = xf.border.left_colour_index
        borders.right_colour = xf.border.right_colour_index
        style.borders = borders

        # Fonte (incluindo cor e sublinhado)
        src_font = rb.font_list[xf.font_index]
        font = xlwt.Font()
        font.bold = src_font.bold
        font.height = src_font.height
        font.name = src_font.name
        font.italic = src_font.italic
        font.colour_index = src_font.colour_index
        font.underline = src_font.underline_type != 0
        style.font = font

        # Alinhamento
        align = xlwt.Alignment()
        align.horz = xf.alignment.hor_align
        align.vert = xf.alignment.vert_align
        align.wrap = xf.alignment.text_wrapped
        style.alignment = align

        # Padrão / cor de fundo
        pattern = xlwt.Pattern()
        pattern.pattern = xf.background.fill_pattern
        pattern.pattern_fore_colour = xf.background.pattern_colour_index
        pattern.pattern_back_colour = xf.background.background_colour_index
        style.pattern = pattern
    except (IndexError, KeyError, AttributeError):
        log.debug("Falha ao ler estilo do template em (%d, %d)", row, col, exc_info=True)

    return style


def _get_style_with_num_format(rb, row, col, num_format='R$ #,##0.00'):
    """Pega o estilo do template e adiciona formato numérico.
    Preserva o formato original se já for numérico (contábil, moeda, etc.)."""
    style = _get_style_from_template(rb, row, col)
    ws = rb.sheet_by_index(0)
    xf = rb.xf_list[ws.cell_xf_index(row, col)]
    fmt = rb.format_map.get(xf.format_key)
    if fmt and fmt.format_str and fmt.format_str not in ("General", "general", "@"):
        style.num_format_str = fmt.format_str
    else:
        style.num_format_str = num_format
    return style


def _style_with_right_border(rb, row, col):
    """Retorna o estilo do template para (row, col) com borda direita."""
    s = _get_style_from_template(rb, row, col)
    s.borders.right = 2
    return s

