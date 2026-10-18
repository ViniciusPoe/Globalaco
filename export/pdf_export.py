# -*- coding: utf-8 -*-
"""Exportação de cotação em PDF (fpdf)."""

import logging
import os
from datetime import datetime

from config import COND_PAGAMENTO_DEFAULT, EMPRESA_ENDERECO, FRETE_DEFAULT, PRAZO_ENTREGA_DEFAULT
from export import _lazy
from export import paths

log = logging.getLogger(__name__)

def converter_para_pdf(dados: dict, xls_path: str) -> str:
    """Cria um PDF formatado com os dados da cotação."""
    _lazy._ensure_pdf()
    pdf_path = xls_path.rsplit(".", 1)[0] + ".pdf"

    pdf = _lazy.FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Logo + Header
    if os.path.exists(paths.LOGO_PATH):
        pdf.image(paths.LOGO_PATH, x=10, y=10, w=25)
        pdf.set_xy(40, 10)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(233, 69, 96)
    pdf.cell(0, 12, "GLOBAL AÇO", new_x="LMARGIN", new_y="NEXT", align="C")

    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 5, EMPRESA_ENDERECO, new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(5)

    # Cotação info
    pdf.set_draw_color(200, 200, 200)
    pdf.set_fill_color(240, 240, 240)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(0, 0, 0)
    _pdf_num = str(dados.get('numero', '')).strip().replace("/", "")
    pdf.cell(0, 10, f"COTAÇÃO Nº {_pdf_num}", new_x="LMARGIN", new_y="NEXT", align="C", fill=True)

    pdf.set_font("Helvetica", "", 10)
    data_str = dados.get("data", datetime.now().strftime("%d/%m/%Y"))
    pdf.cell(95, 7, f"Data: {data_str}")
    pdf.cell(95, 7, "Validade: 5 Dias", new_x="LMARGIN", new_y="NEXT", align="R")
    pdf.ln(3)

    # Cliente
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_fill_color(233, 69, 96)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 8, "  DADOS DO CLIENTE", new_x="LMARGIN", new_y="NEXT", fill=True)

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 10)

    cliente_fields = [
        ("Cliente", dados.get("razao_social", "")),
        ("CNPJ", dados.get("cnpj", "")),
        ("Endereço", dados.get("endereco", "")),
        ("Bairro", dados.get("bairro", "")),
        ("Cidade", f"{dados.get('cidade', '')} - {dados.get('uf', '')}"),
        ("CEP", dados.get("cep", "")),
        ("I. Estadual", dados.get("inscricao_estadual", "")),
        ("Telefone", dados.get("telefone", "")),
        ("E-mail", dados.get("email", dados.get("celular", ""))),
        ("Contato", dados.get("contato_nome", "")),
    ]
    for label, value in cliente_fields:
        if value and value != " - ":
            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(30, 6, f"{label}:")
            pdf.set_font("Helvetica", "", 9)
            pdf.cell(0, 6, value, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(3)

    # Tabela de itens
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_fill_color(233, 69, 96)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 8, "  ITENS", new_x="LMARGIN", new_y="NEXT", fill=True)

    # Header da tabela
    pdf.set_fill_color(50, 50, 50)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8)
    col_widths = [10, 20, 15, 85, 30, 30]
    headers = ["#", "Qtd", "Unid", "Descrição", "Preço Unit.", "Preço Total"]
    for w, h in zip(col_widths, headers):
        pdf.cell(w, 7, h, border=1, align="C", fill=True)
    pdf.ln()

    # Itens
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 8)
    total_geral = 0.0
    itens = dados.get("itens", [])

    for i, item in enumerate(itens):
        fill = i % 2 == 0
        if fill:
            pdf.set_fill_color(245, 245, 245)

        preco_total = item.get("preco_total", 0)
        if preco_total == 0:
            preco_total = item.get("quantidade", 0) * item.get("preco_unitario", 0)
        total_geral += preco_total

        pdf.cell(col_widths[0], 6, str(item.get("item_numero", i + 1)), border=1, align="C", fill=fill)
        pdf.cell(col_widths[1], 6, f"{item.get('quantidade', 0):.2f}".replace(".", ","), border=1, align="C", fill=fill)
        pdf.cell(col_widths[2], 6, item.get("unidade", "UN"), border=1, align="C", fill=fill)
        pdf.cell(col_widths[3], 6, item.get("descricao", "")[:60], border=1, fill=fill)
        pdf.cell(col_widths[4], 6, f"R$ {item.get('preco_unitario', 0):,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), border=1, align="R", fill=fill)
        pdf.cell(col_widths[5], 6, f"R$ {preco_total:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), border=1, align="R", fill=fill)
        pdf.ln()

    # Total
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_fill_color(233, 69, 96)
    pdf.set_text_color(255, 255, 255)
    total_fmt = f"R$ {total_geral:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    total_w = sum(col_widths[:5])
    pdf.cell(total_w, 8, "TOTAL", border=1, align="R", fill=True)
    pdf.cell(col_widths[5], 8, total_fmt, border=1, align="R", fill=True)
    pdf.ln(10)

    # Condições
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_fill_color(233, 69, 96)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 8, "  CONDIÇÕES DE FORNECIMENTO", new_x="LMARGIN", new_y="NEXT", fill=True)

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 9)
    cond_fields_pdf = [
        ("Cond. Pagamento", dados.get("cond_pagamento", COND_PAGAMENTO_DEFAULT)),
        ("Prazo de Entrega", dados.get("prazo_entrega", PRAZO_ENTREGA_DEFAULT)),
        ("Frete", dados.get("frete", FRETE_DEFAULT)),
        ("Comprador(a)", dados.get("contato_nome", "")),
        ("Transportadora", dados.get("transportadora", "")),
    ]
    for label, value in cond_fields_pdf:
        if value:
            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(35, 6, f"{label}:")
            pdf.set_font("Helvetica", "", 9)
            pdf.cell(0, 6, value, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(8)

    # Informações do vendedor / responsável pela cotação
    vendedor_nome = dados.get("vendedor_nome")
    vendedor_tel = dados.get("vendedor_telefone")
    vendedor_email = dados.get("vendedor_email")
    if vendedor_nome or vendedor_tel or vendedor_email:
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_fill_color(233, 69, 96)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(0, 8, "  ATENDIMENTO", new_x="LMARGIN", new_y="NEXT", fill=True)

        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 9)
        if vendedor_nome:
            pdf.cell(0, 6, f"Vendedor(a): {vendedor_nome}", new_x="LMARGIN", new_y="NEXT")
        if vendedor_tel:
            pdf.cell(0, 6, f"Telefones: {vendedor_tel}", new_x="LMARGIN", new_y="NEXT")
        if vendedor_email:
            pdf.cell(0, 6, f"E-mail: {vendedor_email}", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(8)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(150, 150, 150)
    pdf.cell(0, 5, "* = CONDIÇÕES DE PAGAMENTO SUJEITAS A ANÁLISE CADASTRAL", new_x="LMARGIN", new_y="NEXT", align="C")

    pdf.output(pdf_path)
    return pdf_path

