# -*- coding: utf-8 -*-
"""Campos do vendedor no template."""

from export.excel_fill._xlwt_shim import xlwt
from export.excel_styles import _get_style_from_template


def _preencher_dados_vendedor(rb, wb, dados: dict, client_start_row: int = 6,
                               extra_rows: int = 0, item_last: int | None = None) -> None:
    """
    Atualiza, dentro do template, os campos relacionados ao vendedor
    (nome, telefone, e-mail), respeitando os layouts diferentes das planilhas.

    client_start_row: linha a partir da qual começa a seção do cliente.
    Labels "Vendedor:" e "E-mail:" ANTES dessa linha são do vendedor.
    Labels "E-mail:" DEPOIS são do cliente (não devem ser tocados).
    """
    vendedor_nome = (dados.get("vendedor_nome") or "").strip()
    vendedor_tel = (dados.get("vendedor_telefone") or "").strip()
    vendedor_email = (dados.get("vendedor_email") or "").strip()

    if not (vendedor_nome or vendedor_tel or vendedor_email):
        return

    def _shifted_v(row_ref):
        if row_ref is not None and item_last is not None and row_ref > item_last:
            return row_ref + extra_rows
        return row_ref

    ws_tpl = rb.sheet_by_index(0)
    ws = wb.get_sheet(0)

    # Detecta emails presentes no template varrendo todas as células.
    # Evita lista hardcoded: qualquer endereço de e-mail no template é
    # candidato a substituição pelo e-mail do vendedor atual.
    import re as _re
    _email_pat = _re.compile(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}')
    emails_conhecidos = set()
    for _r in range(ws_tpl.nrows):
        for _c in range(ws_tpl.ncols):
            _v = ws_tpl.cell_value(_r, _c)
            if isinstance(_v, str):
                for _m in _email_pat.findall(_v):
                    emails_conhecidos.add(_m.lower())

    nrows, ncols = ws_tpl.nrows, ws_tpl.ncols
    for r in range(nrows):
        for c in range(ncols):
            val = ws_tpl.cell_value(r, c)
            if not isinstance(val, str) or not val.strip():
                continue
            texto = val.strip()
            texto_lower = texto.lower()

            # Caso 1: célula de rótulo "Vendedor:" (só label, sem valor embutido)
            # Aplica em qualquer posição (header ou condições)
            if texto_lower.startswith("vendedor"):
                restante = texto_lower.replace("vendedor", "", 1).strip(":. ")
                if not restante and c + 1 < ncols and vendedor_nome:
                    ws.write(_shifted_v(r), c + 1, vendedor_nome.upper(), _get_style_from_template(rb, r, c + 1))
                continue

            # Caso 2: rótulo "E-mail:" / "Email:" puro (só na área do vendedor/header)
            # NÃO aplica na seção do cliente (rows >= client_start_row e < rodapé)
            if texto_lower.startswith("e-mail") or texto_lower.startswith("email"):
                restante = texto_lower.replace("e-mail", "").replace("email", "").strip(":. ")
                is_header_area = r < client_start_row
                is_footer_area = r > nrows - 8  # últimas 8 linhas = rodapé/condições
                if not restante and (is_header_area or is_footer_area):
                    if c + 1 < ncols and vendedor_email:
                        st = _get_style_from_template(rb, r, c + 1)
                        # Email azul sublinhado (estilo hyperlink)
                        font = xlwt.Font()
                        font.name = st.font.name or "Calibri"
                        font.height = st.font.height or 220
                        font.colour_index = 12  # azul
                        font.underline = True
                        font.bold = st.font.bold
                        st.font = font
                        ws.write(_shifted_v(r), c + 1, vendedor_email, st)
                    continue
                # Se tem conteúdo embutido, NÃO continua - deixa Caso 3b tratar

            # Caso 3a: bloco de rodapé com "DEPTO. VENDAS" → reescrever bloco completo
            contem_depto = "depto. vendas" in texto_lower
            if contem_depto:
                linhas = []
                if vendedor_nome:
                    linhas.append(f"{vendedor_nome.upper()} - DEPTO. VENDAS")
                if vendedor_tel:
                    linhas.append(f"Fone : {vendedor_tel}")
                if vendedor_email:
                    linhas.append(f"E-mail : {vendedor_email}")
                novo_texto = "\n".join(linhas)
                ws.write(_shifted_v(r), c, novo_texto, _get_style_from_template(rb, r, c))
                continue

            # Caso 3b: célula contém email antigo conhecido → substituir apenas o email
            contem_email_conhecido = any(e in texto_lower for e in emails_conhecidos)
            if contem_email_conhecido and vendedor_email:
                # Substituir o email antigo pelo novo no texto
                novo_texto = texto
                for email_antigo in emails_conhecidos:
                    if email_antigo in texto_lower:
                        # Substituir preservando posição (case-insensitive)
                        idx = texto_lower.find(email_antigo)
                        novo_texto = texto[:idx] + vendedor_email + texto[idx + len(email_antigo):]
                        break
                st = _get_style_from_template(rb, r, c)
                # Email azul sublinhado
                font = xlwt.Font()
                font.name = st.font.name or "Calibri"
                font.height = st.font.height or 220
                font.colour_index = 12  # azul
                font.underline = True
                font.bold = st.font.bold
                st.font = font
                ws.write(_shifted_v(r), c, novo_texto, st)

