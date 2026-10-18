# -*- coding: utf-8 -*-
"""Conversão de datas para Excel e texto por extenso."""

import logging
from datetime import datetime

log = logging.getLogger(__name__)

def _data_para_serial_xls(data_str: str) -> float | None:
    """
    Converte uma string de data no formato dd/mm/aaaa para o serial numérico
    do Excel (base 1900).  Retorna None se a conversão falhar.
    """
    try:
        dt = datetime.strptime(data_str.strip(), "%d/%m/%Y")
        # Serial Excel = dias desde 1899-12-31 (+1 para o bug do Feb 29, 1900)
        delta = dt - datetime(1899, 12, 31)
        return float(delta.days + 1)
    except (ValueError, AttributeError):
        log.debug("Falha ao converter data '%s' para serial Excel", data_str, exc_info=True)
        return None


def _data_por_extenso(data_str: str) -> str:
    """
    Converte dd/mm/aaaa para o formato "SÃO PAULO, DD DE MÊS AAAA".
    Retorna a string original se não conseguir converter.
    """
    meses = {
        1: "JANEIRO", 2: "FEVEREIRO", 3: "MARÇO", 4: "ABRIL",
        5: "MAIO", 6: "JUNHO", 7: "JULHO", 8: "AGOSTO",
        9: "SETEMBRO", 10: "OUTUBRO", 11: "NOVEMBRO", 12: "DEZEMBRO",
    }
    try:
        dt = datetime.strptime(data_str.strip(), "%d/%m/%Y")
        return f"SÃO PAULO, {dt.day:02d} DE {meses[dt.month]} {dt.year}"
    except (ValueError, AttributeError):
        log.debug("Falha ao converter data '%s' para formato extenso", data_str, exc_info=True)
        return data_str

