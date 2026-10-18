# -*- coding: utf-8 -*-
"""Ajustes especificos por template."""
import logging

from config import VENDEDOR_TELEFONE_PADRAO

from export.excel_fill._xlwt_shim import xlwt
from export.excel_fill.logo import _inserir_logos_multiplos
from export.excel_styles import (
    _get_style_from_template,
    _get_style_with_num_format,
)

log = logging.getLogger(__name__)


# ── Helpers compartilhados entre templates ──────────────────────────────────

def _make_blue_underline_font(name="Calibri", height=220, bold=False, colour=12):
    """Cria fonte azul sublinhada para emails."""
    f = xlwt.Font()
    f.name = name
    f.height = height
    f.colour_index = colour
    f.underline = True
    f.bold = bold
    return f


def _write_email_rich(ws, row, col, prefix, email, rb_row, rb_col, rb,
                      font_height=220, bold=False, colour=12):
    """Escreve email como rich text (prefixo normal + email azul sublinhado)."""
    style = _get_style_from_template(rb, rb_row, rb_col)
    font = _make_blue_underline_font(
        name=style.font.name or "Calibri",
        height=font_height, bold=bold, colour=colour,
    )
    ws.write_rich_text(row, col, [prefix, (email, font)], style)


def _write_vendedor_footer(ws, rb, dados, _shifted, footer_rows,
                           merge_cols=(0, 13)):
    """Escreve nome, telefone e email do vendedor no rodapé.

    footer_rows: dict com chaves 'nome', 'telefone', 'email' → row original.
    """
    c0, c1 = merge_cols
    vendedor_nome = (dados.get("vendedor_nome") or "").strip()
    vendedor_tel = (dados.get("vendedor_telefone") or "").strip()
    vendedor_email = (dados.get("vendedor_email") or "").strip()

    if vendedor_nome and "nome" in footer_rows:
        r = footer_rows["nome"]
        s = _get_style_from_template(rb, r, c0)
        sufixo = footer_rows.get("nome_sufixo", " - DEPTO. VENDAS")
        ws.write_merge(_shifted(r), _shifted(r), c0, c1,
                       vendedor_nome.upper() + sufixo, s)

    if vendedor_tel and "telefone" in footer_rows:
        r = footer_rows["telefone"]
        s = _get_style_from_template(rb, r, c0)
        prefix = footer_rows.get("telefone_prefix", "                Fone : ")
        ws.write_merge(_shifted(r), _shifted(r), c0, c1, prefix + vendedor_tel, s)

    if vendedor_email and "email" in footer_rows:
        r = footer_rows["email"]
        cfg = footer_rows.get("email_cfg", {})
        _write_email_rich(
            ws, _shifted(r), c0,
            cfg.get("prefix", "E-mail : "), vendedor_email,
            r, c0, rb,
            font_height=cfg.get("height", 220),
            bold=cfg.get("bold", False),
            colour=cfg.get("colour", 12),
        )


def _apply_n_border_corrections(ws, rb, _shifted, col, borders):
    """Aplica correções de borda na coluna N para lista de (row, right, left, top, bottom)."""
    for row, right, left, top, bottom in borders:
        s = _get_style_from_template(rb, row, col)
        s.borders.right = right
        s.borders.left = left
        s.borders.top = top
        s.borders.bottom = bottom
        ws.write(_shifted(row), col, "", s)

def _customizar_unitubos_prime(rb, wb, ws, layout, dados, tpl_basename, _shifted):
    """Customizações específicas para UNITUBOS e PRIME TUBOS."""
    COMPANY_NAMES = {
        "UNITUBOS": ("UNI Tubos Comercial Ltda", 440),
        "PRIME TUBOS": ("Prime Comércio de Tubos e Conexões Ltda", 320),
    }
    comp_name, comp_font_sz = COMPANY_NAMES[tpl_basename]

    name_style = xlwt.XFStyle()
    name_font = xlwt.Font()
    name_font.name = "Times New Roman"
    name_font.height = comp_font_sz
    name_font.bold = True
    name_style.font = name_font
    name_pat = xlwt.Pattern()
    name_pat.pattern = 1
    name_pat.pattern_fore_colour = 9
    name_style.pattern = name_pat
    ws.write(0, 3, comp_name, name_style)

    # Telefone deve ser negrito (rich text original se perde no copy)
    phone_style = xlwt.XFStyle()
    phone_font = xlwt.Font()
    phone_font.name = "Calibri"
    phone_font.height = 240
    phone_font.bold = True
    phone_style.font = phone_font
    phone_pat = xlwt.Pattern()
    phone_pat.pattern = 1
    phone_pat.pattern_fore_colour = 9
    phone_style.pattern = phone_pat
    phone_borders = xlwt.Borders()
    phone_borders.bottom = 6  # borda dupla inferior (mesma do template)
    phone_style.borders = phone_borders
    vendedor_tel = (dados.get("vendedor_telefone") or "").strip()
    phone_text = "Fone: " + (vendedor_tel or VENDEDOR_TELEFONE_PADRAO)
    ws.write(4, 3, phone_text, phone_style)


def _customizar_total_tubos(rb, ws, layout, dados, total_geral, _shifted):
    """Customizações específicas para TOTAL TUBOS."""
    # Telefone no cabeçalho (row 5, cols 4-9 merged) com telefone do vendedor
    vendedor_tel = (dados.get("vendedor_telefone") or "").strip()
    if vendedor_tel:
        phone_tt_style = _get_style_from_template(rb, 5, 4)
        ws.write_merge(5, 5, 4, 9, "Tel/Fax: " + vendedor_tel, phone_tt_style)

    # Borda dupla direita em J6 = (5, 9)
    j6_style = _get_style_from_template(rb, 5, 9)
    j6_style.borders.right = 6
    j6_style.borders.bottom = 6
    j6_style.borders.left = 0
    ws.write(5, 9, "", j6_style)

    # Borda inferior no TOTAL (row 19 deslocada)
    _tt_total = _shifted(19)
    # Col 7: "TOTAL:" com borda inferior
    _ts7 = _get_style_from_template(rb, 19, 7)
    _ts7.borders.bottom = 6
    _ts7.borders.bottom_colour = 64
    ws.write(_tt_total, 7, "TOTAL:", _ts7)
    # Cols 8-9: valor total (merge) com borda inferior
    _ts8 = _get_style_from_template(rb, 19, 8)
    _ts8.borders.bottom = 6
    _ts8.borders.bottom_colour = 64
    _ts8.num_format_str = 'R$ #,##0.00'
    ws.write_merge(_tt_total, _tt_total, 8, 9,
                   total_geral if total_geral else "", _ts8)
    # Borda direita + inferior na célula escrava (col 9)
    _ts9 = _get_style_from_template(rb, 19, 9)
    _ts9.borders.bottom = 6
    _ts9.borders.bottom_colour = 64
    ws.write(_tt_total, 9, "", _ts9)

    # Borda dupla direita em J25 = (24, 9)
    _tt_r24 = _shifted(24)
    j25_style = _get_style_from_template(rb, 24, 9)
    j25_style.borders.left = 0
    j25_style.borders.right = 6
    j25_style.borders.top = 6
    j25_style.borders.bottom = 6
    ws.write(_tt_r24, 9, "", j25_style)

    # Frete alinhado à esquerda (row 24, cols 2-4 merged)
    frete_val = dados.get("frete", "")
    if frete_val:
        frete_style = _get_style_from_template(rb, 24, 2)
        frete_style.alignment.horz = 1  # left align
        ws.write_merge(_tt_r24, _tt_r24, 2, 4, frete_val, frete_style)

def _customizar_ganges(rb, ws, layout, dados, _shifted):
    """Customizações específicas para GANGES."""
    _ganges_logos = [
        {"file": "logo_ganges","row": 2, "col": 0,  "scale_x": 0.85, "scale_y": 0.75, "x": 5,  "y": 10},
        {"file": "abnt",       "row": 3, "col": 12, "scale_x": 0.95, "scale_y": 0.95, "x": 0,  "y": 0},
        {"file": "asmt",       "row": _shifted(28), "col": 0, "scale_x": 0.80, "scale_y": 0.80, "x": 15, "y": 0},
        {"file": "din",        "row": _shifted(28), "col": 2, "scale_x": 0.85, "scale_y": 0.85, "x": 10, "y": 0},
        {"file": "logo_ganges","row": _shifted(28), "col": 11,"scale_x": 0.80, "scale_y": 0.70, "x": 0,  "y": 0},
    ]
    _inserir_logos_multiplos(ws, _ganges_logos)

    # Header: telefone (row 3) e email (row 4)
    vendedor_tel = (dados.get("vendedor_telefone") or "").strip()
    vendedor_email = (dados.get("vendedor_email") or "").strip()
    if vendedor_tel:
        s = _get_style_from_template(rb, 3, 0)
        ws.write_merge(3, 3, 0, 13, "FONE: " + vendedor_tel, s)
    if vendedor_email:
        _write_email_rich(ws, 4, 0, "     E-mail: ", vendedor_email, 4, 0, rb)

    # Footer: nome, telefone, email
    _write_vendedor_footer(ws, rb, dados, _shifted, {
        "nome": 28, "nome_sufixo": "  - DEPTO. VENDAS",
        "telefone": 29,
        "email": 30, "email_cfg": {"colour": 30, "bold": True},
    })

    _apply_n_border_corrections(ws, rb, _shifted, 13, [
        (1,  2, 0, 0, 0),
        (2,  2, 0, 0, 0),
        (3,  2, 0, 0, 0),
        (4,  2, 0, 0, 0),
        (6,  2, 0, 1, 1),
        (23, 1, 0, 1, 1),
        (24, 1, 0, 1, 1),
        (25, 1, 0, 1, 1),
        (28, 1, 0, 0, 0),
        (29, 1, 0, 0, 0),
    ])


def _customizar_acos_iguatemi(rb, ws, layout, dados, _shifted):
    """Customizações específicas para ACOS IGUATEMI."""
    _iguatemi_logos = [
        {"file": "abnt",  "row": 2,            "col": 12, "scale_x": 1.30, "scale_y": 1.30, "x": 0,  "y": 0},
        {"file": "asmt",  "row": _shifted(28), "col": 0,  "scale_x": 1.10, "scale_y": 1.10, "x": 5,  "y": 0},
        {"file": "din",   "row": _shifted(28), "col": 2,  "scale_x": 1.10, "scale_y": 1.10, "x": 0,  "y": 0},
        {"file": "abnt",  "row": _shifted(28), "col": 12, "scale_x": 1.00, "scale_y": 1.00, "x": 0,  "y": 0},
    ]
    _inserir_logos_multiplos(ws, _iguatemi_logos)

    # Header: telefone (row 3) e email (row 4)
    vendedor_tel = (dados.get("vendedor_telefone") or "").strip()
    vendedor_email = (dados.get("vendedor_email") or "").strip()
    if vendedor_tel:
        s = _get_style_from_template(rb, 3, 0)
        ws.write_merge(3, 3, 0, 13, "FONE: " + vendedor_tel, s)
    if vendedor_email:
        _write_email_rich(ws, 4, 0, "     E-mail: ", vendedor_email, 4, 0, rb,
                          font_height=240, bold=True)

    # Footer: nome, telefone, email
    _write_vendedor_footer(ws, rb, dados, _shifted, {
        "nome": 28, "nome_sufixo": "- DEPTO. VENDAS",
        "telefone": 29,
        "email": 30,
    })

    _apply_n_border_corrections(ws, rb, _shifted, 13, [
        (1,  2, 0, 0, 0),
        (2,  2, 0, 0, 0),
        (3,  2, 0, 0, 0),
        (4,  2, 0, 0, 0),
        (28, 1, 0, 0, 0),
        (29, 1, 0, 0, 0),
        (30, 1, 0, 0, 1),
    ])


def _customizar_global_aco(rb, ws, layout, dados, total_geral, _shifted):
    """Customizações específicas para GLOBAL ACO."""
    # Total
    total_geral_dados = dados.get("total", 0)
    if total_geral_dados:
        ws.write(_shifted(25), 12, total_geral_dados, _get_style_with_num_format(rb, 25, 12))
        ws.write(_shifted(25), 11, "TOTAL", _get_style_from_template(rb, 25, 11))

    # Header: fone (row 3), celular (row 4), email (row 5) — em col 3
    vendedor_tel = (dados.get("vendedor_telefone") or "").strip()
    vendedor_email = (dados.get("vendedor_email") or "").strip()
    if vendedor_tel:
        partes = [p.strip() for p in vendedor_tel.split("/")]
        fone = partes[0] if partes else vendedor_tel
        celular = partes[1] if len(partes) > 1 else ""
        ws.write(3, 3, "FONE: " + fone, _get_style_from_template(rb, 3, 3))
        cel_text = f"CELULAR: {celular or fone} - Whatsapp"
        ws.write(4, 3, cel_text, _get_style_from_template(rb, 4, 3))
    if vendedor_email:
        _write_email_rich(ws, 5, 3, "E-MAIL: ", vendedor_email, 5, 3, rb,
                          font_height=240, bold=True)

    # Footer: nome, telefone, email
    _write_vendedor_footer(ws, rb, dados, _shifted, {
        "nome": 28, "nome_sufixo": " - DEPTO. VENDAS",
        "telefone": 29,
        "email": 30, "email_cfg": {"height": 280},
    })

    # Email do cliente (row 12, col 10)
    cliente_email = (dados.get("email") or "").strip()
    if cliente_email:
        font = _make_blue_underline_font()
        s = _get_style_from_template(rb, 12, 10)
        ws.write_rich_text(12, 10, [(cliente_email, font)], s)

    # Borda N27
    _apply_n_border_corrections(ws, rb, _shifted, 13, [(26, 2, 0, 0, 2)])


