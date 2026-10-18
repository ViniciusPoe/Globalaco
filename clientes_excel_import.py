# -*- coding: utf-8 -*-
"""Leitura de planilhas Excel para importação em massa de clientes."""

from __future__ import annotations

import math
import re
import unicodedata
from pathlib import Path
from typing import Any

from validators import formatar_cnpj_cpf, formatar_telefone, validar_cnpj_cpf_opcional, validar_email, validar_telefone


def _norm_header(h: Any) -> str:
    if h is None:
        return ""
    s = str(h).strip().lower()
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"\s+", " ", s)
    return s


def _cell_str(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, float):
        if math.isnan(val) or math.isinf(val):
            return ""
        if val == int(val):
            return str(int(val))
        s = str(val)
        if "e" in s.lower():
            return str(int(val))
        return s.strip()
    return str(val).strip()


# Aliases por campo: ordem do mais específico ao mais genérico
_FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    "cliente": (
        "cliente",
        "cliente / empresa",
        "nome da empresa",
        "razao social",
        "razão social",
        "nome empresa",
        "empresa",
        "nome",
    ),
    "cidade": ("cidade", "municipio", "município"),
    "ddd": ("ddd", "codigo area", "codigo área", "cod area"),
    "telefone": (
        "ddd + telefone",
        "ddd telefone",
        "ddd e telefone",
        "telefone completo",
        "telefone",
        "tel",
        "fone",
        "celular",
        "whatsapp",
        "telefone celular",
    ),
    "contato": ("contato", "nome do contato", "nome contato", "pessoa contato"),
    "email": ("e-mail", "email", "e mail", "mail", "correio"),
    "cnpj": ("cnpj", "cnpj/cpf", "cpf/cnpj", "cpf", "documento"),
}


def _mapear_colunas(headers_norm: list[str]) -> dict[str, int]:
    used: set[int] = set()
    out: dict[str, int] = {}
    for campo, aliases in _FIELD_ALIASES.items():
        for alias in aliases:
            al = _norm_header(alias)
            if not al:
                continue
            for i, hn in enumerate(headers_norm):
                if i in used:
                    continue
                if hn == al:
                    out[campo] = i
                    used.add(i)
                    break
            if campo in out:
                break
    return out


def _unificar_telefone(ddd: str, fone: str) -> str:
    """Une DDD + telefone ou usa número completo se já estiver na coluna telefone."""
    fone = (fone or "").strip()
    ddd = (ddd or "").strip()
    digits_f = re.sub(r"\D", "", fone)
    if len(digits_f) >= 10:
        if validar_telefone(fone):
            return formatar_telefone(fone)
        return fone[:100]
    d_raw = re.sub(r"\D", "", ddd)
    if len(d_raw) > 2:
        d_raw = d_raw[-2:]
    combined = d_raw + digits_f
    if len(combined) in (10, 11):
        return formatar_telefone(combined)
    if combined:
        return combined[:100]
    return ""


def _ler_xlsx(path: Path) -> tuple[list[list[str]], str | None]:
    try:
        import openpyxl
    except ImportError as e:
        return [], f"openpyxl não instalado: {e}"
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        ws = wb.active
        rows_out: list[list[str]] = []
        for row in ws.iter_rows(values_only=True):
            rows_out.append([_cell_str(c) for c in row])
        return rows_out, None
    finally:
        wb.close()


def _ler_xls(path: Path) -> tuple[list[list[str]], str | None]:
    try:
        from export._lazy import _ensure_excel

        _ensure_excel()
        from export import _lazy as _xlz
    except ImportError as e:
        return [], f"Dependência Excel (.xls): {e}"
    book = _xlz.xlrd.open_workbook(str(path))
    sheet = book.sheet_by_index(0)
    rows_out: list[list[str]] = []
    for rx in range(sheet.nrows):
        rows_out.append([_cell_str(sheet.cell_value(rx, cx)) for cx in range(sheet.ncols)])
    return rows_out, None


def ler_planilha_clientes(path: str | Path) -> tuple[list[dict[str, str]], str | None]:
    """
    Lê a primeira aba do arquivo .xlsx ou .xls.
    Retorna lista de dicts com chaves: nome_empresa, cidade, telefone, contato, email, cnpj_cpf.
    """
    p = Path(path)
    if not p.is_file():
        return [], "Arquivo não encontrado."
    suf = p.suffix.lower()
    if suf == ".xlsx":
        raw_rows, err = _ler_xlsx(p)
    elif suf == ".xls":
        raw_rows, err = _ler_xls(p)
    else:
        return [], "Use arquivo .xlsx ou .xls."

    if err:
        return [], err
    if not raw_rows:
        return [], "Planilha vazia."

    headers = raw_rows[0]
    headers_norm = [_norm_header(h) for h in headers]
    colmap = _mapear_colunas(headers_norm)
    if "cliente" not in colmap:
        return (
            [],
            "Cabeçalho não encontrado: é necessária uma coluna "
            '"Cliente" (ou Nome / Empresa / Razão Social).',
        )

    out: list[dict[str, str]] = []
    for row in raw_rows[1:]:
        if not row or not any(x.strip() for x in row):
            continue

        def get(col_key: str) -> str:
            idx = colmap.get(col_key)
            if idx is None or idx >= len(row):
                return ""
            return (row[idx] or "").strip()

        nome = get("cliente")
        if not nome:
            continue

        ddd = get("ddd")
        tel_col = get("telefone")
        telefone = _unificar_telefone(ddd, tel_col)

        cidade = get("cidade")
        contato = get("contato")
        email = get("email")
        cnpj_raw = get("cnpj")

        cnpj_fmt = ""
        if cnpj_raw and validar_cnpj_cpf_opcional(cnpj_raw):
            cnpj_fmt = formatar_cnpj_cpf(cnpj_raw)

        email_db = email if validar_email(email) else ""

        tel_db = telefone if validar_telefone(telefone) else ""

        out.append(
            {
                "nome_empresa": nome[:255],
                "cidade": cidade[:200] if cidade else "",
                "telefone": (tel_db or "")[:100],
                "contato": contato[:255] if contato else "",
                "email": email_db[:255] if email_db else "",
                "cnpj_cpf": (cnpj_fmt or "")[:22],
            },
        )

    return out, None
