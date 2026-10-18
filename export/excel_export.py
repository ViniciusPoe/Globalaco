# -*- coding: utf-8 -*-
"""Orquestração: gera arquivo .xls da cotação."""

import logging
import os

from export import _lazy
from export import paths
from export.excel_fill import (
    _aplicar_borda_direita,
    _corrigir_bordas_merges,
    _customizar_acos_iguatemi,
    _customizar_ganges,
    _customizar_global_aco,
    _customizar_total_tubos,
    _customizar_unitubos_prime,
    _escrever_condicoes_pos_itens,
    _escrever_condicoes_pre_itens,
    _escrever_dados_cliente,
    _escrever_data,
    _escrever_itens,
    _escrever_numero_cotacao,
    _escrever_totais,
    _inserir_logo,
    _preparar_area_itens,
    _preencher_dados_vendedor,
)
from export.excel_layout import _scan_layout

log = logging.getLogger(__name__)

def exportar_cotacao(dados: dict, output_path: str, template_path: str | None = None) -> str:
    """
    Exporta cotação preenchendo o template .xls de forma dinâmica.
    Usa _scan_layout() para descobrir as posições dos campos no template,
    adaptando-se automaticamente a layouts diferentes.

    Parâmetros:
        dados         : dicionário com os dados da cotação
        output_path   : caminho do arquivo .xls a ser gerado
        template_path : caminho do template; se omitido, usa dados["template_path"]
                        ou o paths.TEMPLATE_PATH padrão do sistema

    Retorna o caminho do arquivo gerado.
    """
    _lazy._ensure_excel()
    template_path = template_path or dados.get("template_path") or paths.TEMPLATE_PATH
    if not os.path.exists(template_path):
        from tkinter import messagebox
        messagebox.showerror(
            "Template não encontrado",
            f"O arquivo de template Excel não foi localizado:\n\n{template_path}\n\n"
            "Verifique se o arquivo existe na pasta 'templates' do sistema.",
        )
        raise FileNotFoundError(f"Template Excel não encontrado: {template_path}")
    rb = _lazy.xlrd.open_workbook(template_path, formatting_info=True)
    wb = _lazy.xl_copy(rb)
    ws = wb.get_sheet(0)

    # Varredura do layout do template
    layout = _scan_layout(rb)
    nrows = layout["nrows"]
    ncols = layout["ncols"]
    has_wide_cols = ncols >= 14  # templates com 14+ colunas têm borda direita na última

    # ------------------------------------------------------------------
    # Logo
    # ------------------------------------------------------------------
    tpl_basename = _inserir_logo(ws, template_path)

    # ------------------------------------------------------------------
    # UNITUBOS / PRIME TUBOS: ajustes específicos (mesmo layout)
    # ------------------------------------------------------------------
    if tpl_basename in ("UNITUBOS", "PRIME TUBOS"):
        # Cor verde correta: #76933C = (118, 147, 60)
        wb.set_colour_RGB(57, 118, 147, 60)

        # Labels (CLIENTE:, END:, Ao Sr(a):) em col 0 precisam de overflow
        # visual nas cols 1-2 vazias; redirecionar valores para col 3
        cf = layout.get("client_fields", {})
        for key in ("razao_social", "endereco", "contato_nome"):
            if key in cf:
                r, c = cf[key]
                if c < 3:
                    cf[key] = (r, 3)

    # ------------------------------------------------------------------
    # Ajustes de has_wide_cols por template
    # ------------------------------------------------------------------
    if tpl_basename in ("TOTAL TUBOS", "GANGES", "ACOS IGUATEMI", "GLOBAL ACO"):
        has_wide_cols = False

    # ------------------------------------------------------------------
    # Número da cotação
    # ------------------------------------------------------------------
    _escrever_numero_cotacao(rb, ws, layout, dados)

    # ------------------------------------------------------------------
    # Data
    # ------------------------------------------------------------------
    _escrever_data(rb, ws, layout, dados)

    # ------------------------------------------------------------------
    # Campos do cliente
    # ------------------------------------------------------------------
    _escrever_dados_cliente(rb, ws, layout, dados)

    # ------------------------------------------------------------------
    # Condições pré-itens
    # ------------------------------------------------------------------
    extra_written_rows = _escrever_condicoes_pre_itens(rb, ws, layout, dados, ncols)

    # ------------------------------------------------------------------
    # Itens
    # ------------------------------------------------------------------
    itens = dados.get("itens", [])
    item_last = layout.get("item_last_row")

    # Preparar área de itens (deslocamento, merges, etc.)
    extra_rows, item_row_merges, post_item_merges, _shifted = _preparar_area_itens(
        rb, wb, ws, layout, itens, ncols, nrows
    )

    # Escrever itens
    total_geral = _escrever_itens(rb, ws, layout, itens, extra_rows, item_row_merges, has_wide_cols, ncols)

    # ------------------------------------------------------------------
    # Total geral
    # ------------------------------------------------------------------
    total_row = _escrever_totais(rb, ws, layout, total_geral, extra_rows, post_item_merges, _shifted, ncols)

    # ------------------------------------------------------------------
    # Condições pós-itens
    # ------------------------------------------------------------------
    _escrever_condicoes_pos_itens(rb, ws, layout, dados, _shifted)

    # ------------------------------------------------------------------
    # Borda lateral direita
    # ------------------------------------------------------------------
    _aplicar_borda_direita(rb, ws, layout, extra_rows, has_wide_cols, ncols, nrows)

    # ------------------------------------------------------------------
    # Dados do vendedor
    # ------------------------------------------------------------------
    client_fields = layout.get("client_fields", {})
    client_start = min((pos[0] for pos in client_fields.values()), default=6)
    _preencher_dados_vendedor(rb, wb, dados, client_start_row=client_start,
                              extra_rows=extra_rows, item_last=item_last)

    # ------------------------------------------------------------------
    # Corrigir bordas de células mescladas
    # ------------------------------------------------------------------
    _corrigir_bordas_merges(rb, ws, layout, extra_rows, _shifted, extra_written_rows)

    # ------------------------------------------------------------------
    # Customizações por template
    # ------------------------------------------------------------------
    if tpl_basename in ("UNITUBOS", "PRIME TUBOS"):
        _customizar_unitubos_prime(rb, wb, ws, layout, dados, tpl_basename, _shifted)

    if tpl_basename == "TOTAL TUBOS":
        _customizar_total_tubos(rb, ws, layout, dados, total_geral, _shifted)

    if tpl_basename == "GANGES":
        _customizar_ganges(rb, ws, layout, dados, _shifted)

    if tpl_basename == "ACOS IGUATEMI":
        _customizar_acos_iguatemi(rb, ws, layout, dados, _shifted)

    if tpl_basename == "GLOBAL ACO":
        _customizar_global_aco(rb, ws, layout, dados, total_geral, _shifted)

    wb.save(output_path)

    # Limpar BMP temporário
    bmp_path = os.path.join(paths.BASE_DIR, "logo_temp.bmp")
    if os.path.exists(bmp_path):
        try:
            os.remove(bmp_path)
        except Exception:
            log.debug("Falha ao remover BMP temporário final", exc_info=True)

    return output_path

