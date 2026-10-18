"""Imports tardios: xlrd, xlwt, xlutils.copy, fpdf.

Usa threading.Lock para evitar race conditions e trata ImportError
com mensagens claras sobre dependências faltantes.
"""

import logging
import threading

log = logging.getLogger(__name__)

xlrd = None
xlwt = None
xl_copy = None
FPDF = None

_excel_lock = threading.Lock()
_pdf_lock = threading.Lock()


def _ensure_excel():
    global xlrd, xlwt, xl_copy
    if xlrd is not None:
        return
    with _excel_lock:
        if xlrd is not None:
            return
        try:
            import xlrd as _xlrd
            import xlwt as _xlwt
            from xlutils.copy import copy as _xl_copy
        except ImportError as e:
            raise ImportError(
                f"Dependência de Excel não encontrada: {e}. "
                "Instale com: pip install xlrd xlwt xlutils"
            ) from e
        xlrd = _xlrd
        xlwt = _xlwt
        xl_copy = _xl_copy
        log.debug("Módulos Excel carregados com sucesso")


def _ensure_pdf():
    global FPDF
    if FPDF is not None:
        return
    with _pdf_lock:
        if FPDF is not None:
            return
        try:
            from fpdf import FPDF as _FPDF
        except ImportError as e:
            raise ImportError(
                f"Dependência de PDF não encontrada: {e}. "
                "Instale com: pip install fpdf2"
            ) from e
        FPDF = _FPDF
        log.debug("Módulo PDF carregado com sucesso")
