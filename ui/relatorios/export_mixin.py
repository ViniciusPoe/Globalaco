# -*- coding: utf-8 -*-
"""Exportacao do relatorio para Excel."""

from datetime import datetime
from tkinter import filedialog, messagebox


def _normalizar_status_cotacao(status):
    status_norm = (status or "").strip().lower()
    if status_norm in {"", "concluida", "rascunho"}:
        return "pendente"
    return status_norm


def _status_label_relatorio(status):
    status_norm = _normalizar_status_cotacao(status)
    return {
        "pendente": "Pendente",
        "pedido": "Pedido",
        "cancelada": "Reprovada",
    }.get(status_norm, status_norm.capitalize())


def _formatar_data_cotacao(created):
    """Converte created_at (str ou datetime) para dd/mm/aaaa."""
    if not created:
        return ""
    try:
        if isinstance(created, str):
            dt = datetime.strptime(created.split(" ")[0], "%Y-%m-%d")
        else:
            dt = created
        return dt.strftime("%d/%m/%Y")
    except (ValueError, AttributeError):
        return str(created)


def _extrair_valores_cotacao(cotacao, data_str):
    """Extrai lista de valores de uma cotacao para a linha do Excel."""
    return [
        cotacao.get("id", ""),
        cotacao.get("numero", ""),
        data_str,
        cotacao.get("razao_social", ""),
        cotacao.get("cnpj", ""),
        cotacao.get("telefone", ""),
        cotacao.get("vendedor", ""),
        cotacao.get("planilha", ""),
        _status_label_relatorio(cotacao.get("status", "")),
        float(cotacao.get("valor_total", 0) or 0),
        cotacao.get("cond_pagamento", ""),
        cotacao.get("prazo_entrega", ""),
        cotacao.get("frete", ""),
        cotacao.get("transportadora", ""),
        cotacao.get("cidade", ""),
        cotacao.get("uf", ""),
    ]


_HEADERS = [
    "ID", "Numero", "Data", "Cliente", "CNPJ", "Telefone",
    "Vendedor", "Planilha", "Status", "Valor Total",
    "Cond. Pagamento", "Prazo Entrega", "Frete",
    "Transportadora", "Cidade", "UF",
]
_COL_WIDTHS = [6, 12, 12, 35, 18, 16, 14, 14, 12, 14, 14, 12, 30, 20, 18, 5]
_CENTER_COLS = {1, 2, 5, 8, 9}
_MONEY_COL = 10
_MONEY_FMT = "#.##0,00"


class RelatoriosExportMixin:
    def _rel_exportar_excel(self):
        cotacoes = getattr(self, "_rel_cotacoes", None)
        if not cotacoes:
            messagebox.showwarning("Aviso", "Nenhuma cotacao encontrada para exportar.")
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile=(
                f"Relatorio_Cotacoes_{datetime.now().strftime('%d%m%Y_%H%M')}.xlsx"
            ),
        )
        if not path:
            return

        try:
            import openpyxl
            from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Cotacoes"

            styles = _build_styles(Font, PatternFill, Alignment, Border, Side)
            _write_header_row(ws, styles)
            valor_geral = _write_data_rows(ws, cotacoes, styles)
            _write_total_row(ws, len(cotacoes) + 2, valor_geral, styles, Font)
            _set_column_widths(ws, openpyxl)
            _write_resumo_sheet(wb, cotacoes, valor_geral, Font)

            wb.save(path)
            messagebox.showinfo(
                "Sucesso",
                f"Relatorio exportado com sucesso!\n\n{path}",
            )
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao exportar: {e}")


def _build_styles(Font, PatternFill, Alignment, Border, Side):
    """Cria e retorna dict com estilos reutilizaveis."""
    return {
        "header_font": Font(bold=True, color="FFFFFF", size=11),
        "header_fill": PatternFill(
            start_color="1a1a2e", end_color="1a1a2e", fill_type="solid",
        ),
        "header_align": Alignment(horizontal="center", vertical="center"),
        "border": Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        ),
        "center": Alignment(horizontal="center"),
    }


def _write_header_row(ws, styles):
    """Escreve a linha de cabecalho."""
    for col_idx, h in enumerate(_HEADERS, 1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        cell.font = styles["header_font"]
        cell.fill = styles["header_fill"]
        cell.alignment = styles["header_align"]
        cell.border = styles["border"]


def _write_data_rows(ws, cotacoes, styles):
    """Escreve as linhas de dados e retorna o valor total geral."""
    valor_geral = 0.0
    border = styles["border"]
    center = styles["center"]

    for row_idx, c in enumerate(cotacoes, 2):
        data_str = _formatar_data_cotacao(c.get("created_at"))
        values = _extrair_valores_cotacao(c, data_str)
        valor_geral += values[9]

        for col_idx, val in enumerate(values, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.border = border
            if col_idx in _CENTER_COLS:
                cell.alignment = center
            if col_idx == _MONEY_COL:
                cell.number_format = _MONEY_FMT

    return valor_geral


def _write_total_row(ws, total_row, valor_geral, styles, Font):
    """Escreve a linha de total geral."""
    from openpyxl.styles import Alignment

    cell = ws.cell(row=total_row, column=9, value="TOTAL GERAL:")
    cell.font = Font(bold=True, size=11)
    cell.alignment = Alignment(horizontal="right")
    cell.border = styles["border"]
    cell = ws.cell(row=total_row, column=10, value=valor_geral)
    cell.font = Font(bold=True, size=11)
    cell.number_format = _MONEY_FMT
    cell.border = styles["border"]


def _set_column_widths(ws, openpyxl):
    """Define largura das colunas."""
    for i, w in enumerate(_COL_WIDTHS, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w


def _write_resumo_sheet(wb, cotacoes, valor_geral, Font):
    """Cria a aba 'Resumo' com estatisticas."""
    ws2 = wb.create_sheet("Resumo")
    ws2.cell(row=1, column=1, value="Relatorio de Cotacoes").font = Font(
        bold=True, size=14,
    )
    ws2.cell(
        row=2, column=1,
        value=f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
    )
    ws2.cell(row=3, column=1, value=f"Total de cotacoes: {len(cotacoes)}")
    cell_vt = ws2.cell(row=4, column=2, value=valor_geral)
    ws2.cell(row=4, column=1, value="Valor total:")
    cell_vt.number_format = _MONEY_FMT
    cell_vt.font = Font(bold=True)

    status_count = {}
    for c in cotacoes:
        s = _status_label_relatorio(c.get("status"))
        status_count[s] = status_count.get(s, 0) + 1

    row = 6
    ws2.cell(row=row, column=1, value="Status").font = Font(bold=True)
    ws2.cell(row=row, column=2, value="Quantidade").font = Font(bold=True)
    ws2.cell(row=row, column=3, value="Valor").font = Font(bold=True)
    for s, n in status_count.items():
        row += 1
        ws2.cell(row=row, column=1, value=s)
        ws2.cell(row=row, column=2, value=n)
        valor_status = sum(
            float(c.get("valor_total", 0) or 0)
            for c in cotacoes
            if _status_label_relatorio(c.get("status")) == s
        )
        cell_vs = ws2.cell(row=row, column=3, value=valor_status)
        cell_vs.number_format = _MONEY_FMT
