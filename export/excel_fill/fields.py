# -*- coding: utf-8 -*-
"""Numero, data, cliente e condicoes."""
import logging
import re
from datetime import datetime

from export.excel_dates import _data_para_serial_xls, _data_por_extenso
from export.excel_layout import _build_merge_map, _cell_text
from export.excel_fill._xlwt_shim import xlwt
from export.excel_styles import _get_style_from_template

log = logging.getLogger(__name__)

def _escrever_numero_cotacao(rb, ws, layout, dados):
    """Escreve o número da cotação no worksheet."""
    cotacao_num = dados.get("numero", "")
    # Mantém o número completo (incluindo sufixo sequencial), removendo apenas
    # a barra do CNPJ que seria inválida como nome de arquivo/célula.
    cotacao_num_excel = str(cotacao_num).strip().replace("/", "") if cotacao_num else ""
    if "cotacao_row" in layout and cotacao_num_excel:
        crow = layout["cotacao_row"]
        ccol = layout["cotacao_col"]
        st = _get_style_from_template(rb, crow, ccol)
        if layout.get("cotacao_inline"):
            # Prefixo já está na célula; substitui o número ao final
            prefix = layout.get("cotacao_prefix", "")
            # Remove dígitos anteriores do prefixo (que pode já ter um número velho)
            prefix_clean = re.sub(r"\d+\s*$", "", prefix)
            ws.write(crow, ccol, f"{prefix_clean}{cotacao_num_excel}", st)
        else:
            ws.write(crow, ccol, cotacao_num_excel, st)


def _escrever_data(rb, ws, layout, dados):
    """Escreve a data da cotação no worksheet."""
    data_str = dados.get("data", datetime.now().strftime("%d/%m/%Y"))
    if "date_row" in layout:
        drow = layout["date_row"]
        dcol = layout["date_col"]
        st = _get_style_from_template(rb, drow, dcol)
        if layout.get("date_text_mode"):
            # Formato "SÃO PAULO, DD DE MÊS AAAA"
            ws.write(drow, dcol, _data_por_extenso(data_str), st)
        else:
            # Escreve serial numérico com formato de data dd/mm/yyyy
            serial = _data_para_serial_xls(data_str)
            if serial is not None:
                st.num_format_str = "DD/MM/YYYY"
                ws.write(drow, dcol, serial, st)
            else:
                ws.write(drow, dcol, data_str, st)
    return data_str


def _escrever_dados_cliente(rb, ws, layout, dados):
    """Escreve os campos do cliente no worksheet."""
    client_fields = layout.get("client_fields", {})

    cidade_uf = dados.get("cidade", "")
    if dados.get("uf"):
        cidade_uf += f" - {dados['uf']}"

    campo_para_valor = {
        "razao_social": dados.get("razao_social", ""),
        "cnpj": dados.get("cnpj", ""),
        "endereco": dados.get("endereco", ""),
        "cidade": cidade_uf,
        "inscricao_estadual": dados.get("inscricao_estadual", ""),
        "bairro": dados.get("bairro", ""),
        "telefone": dados.get("telefone", ""),
        "cep": dados.get("cep", ""),
        "contato_nome": dados.get("contato_nome", ""),
        "email_cliente": dados.get("email", dados.get("celular", "")),
        "fax": "",
    }

    for campo, pos in client_fields.items():
        r, c = pos
        valor = campo_para_valor.get(campo, "")
        if valor is None:
            valor = ""
        try:
            st = _get_style_from_template(rb, r, c)
            # Bairro: forçar alinhamento à esquerda
            if campo == "bairro":
                st.alignment.horz = 1  # left align
            # Email do cliente: azul sublinhado (estilo de hyperlink)
            if campo == "email_cliente" and valor:
                font = xlwt.Font()
                font.name = st.font.name or "Calibri"
                font.height = st.font.height or 220
                font.colour_index = 12  # azul
                font.underline = True
                font.bold = st.font.bold
                st.font = font
            ws.write(r, c, valor, st)
        except Exception:
            log.warning("Falha ao escrever campo do cliente '%s' em (%d, %d)", campo, r, c, exc_info=True)


def _escrever_condicoes_pre_itens(rb, ws, layout, dados, ncols):
    """Escreve condições que aparecem ANTES dos itens (comprador, cond.pgto, etc.).

    Retorna o conjunto de linhas onde dados foram escritos (extra_written_rows).
    """
    ws_tpl = rb.sheet_by_index(0)
    merge_map_extra = _build_merge_map(ws_tpl)

    EXTRA_COND_LABELS = [
        ("comprador", "contato_nome"),
        ("cond. pgto", "cond_pagamento"),
        ("cond.pgto", "cond_pagamento"),
        ("cond. pagto", "cond_pagamento"),
        ("cond.pagto", "cond_pagamento"),
        ("cond. pgto", "cond_pagamento"),
        ("cond.pgto", "cond_pagamento"),
        ("faturamento", "cond_pagamento"),
        ("entrega", "prazo_entrega"),
        ("transportadora", "transportadora"),
        ("frete", "frete"),
        ("tel transp", "fone_transportadora"),
        ("tel: transp", "fone_transportadora"),
        ("fone transportadora", "fone_transportadora"),
    ]

    def _match_label_extra(txt_lower, labels):
        normalized = txt_lower.rstrip(":. ")
        for prefix, key in labels:
            if normalized == prefix or normalized.startswith(prefix):
                return key
        return None

    extra_written_rows = set()
    items_hdr = layout.get("items_header_row", layout["nrows"])
    for r in range(5, items_hdr):
        for c in range(ncols):
            txt = _cell_text(ws_tpl, r, c)
            if not txt:
                continue
            key = _match_label_extra(txt.lower(), EXTRA_COND_LABELS)
            if key:
                merge_info = merge_map_extra.get((r, c))
                if merge_info:
                    val_col = merge_info[3]
                    if val_col >= ncols:
                        val_col = c + 1
                else:
                    val_col = c + 1
                    if merge_map_extra.get((r, val_col)):
                        pass
                    else:
                        for vc in range(c + 1, ncols):
                            cv = _cell_text(ws_tpl, r, vc)
                            if cv:
                                val_col = vc
                                break
                if val_col < ncols:
                    valor_cond = {
                        "cond_pagamento": dados.get("cond_pagamento", ""),
                        "prazo_entrega": dados.get("prazo_entrega", ""),
                        "frete": dados.get("frete", ""),
                        "transportadora": dados.get("transportadora", ""),
                        "contato_nome": dados.get("contato_nome", ""),
                        "fone_transportadora": dados.get("fone_transportadora", ""),
                    }.get(key, "")
                    if valor_cond is None:
                        valor_cond = ""
                    try:
                        ws.write(r, val_col, valor_cond, _get_style_from_template(rb, r, val_col))
                        extra_written_rows.add(r)
                    except Exception:
                        log.warning("Falha ao escrever condição pré-itens '%s' em (%d, %d)", key, r, val_col, exc_info=True)

    return extra_written_rows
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

