# -*- coding: utf-8 -*-
"""Chave global para deduplicar empresas vindas do Places (entre buscas)."""

from __future__ import annotations

import hashlib
import re


def chave_dedup_global(row: dict) -> str:
    """
    Identificador estável para o cadastro único.
    Prioriza place_resource do Google; senão hash de nome + telefone + endereço.
    """
    pr = (row.get("place_resource") or "").strip()
    if pr:
        key = "p:" + pr
        return key[:512]
    nome = re.sub(r"\s+", " ", (row.get("nome") or "").strip().lower())
    tel = "".join(c for c in str(row.get("telefone") or "") if c.isdigit())
    end = re.sub(r"\s+", " ", (row.get("endereco") or "").strip().lower())
    h = hashlib.sha256(f"{nome}|{tel}|{end}".encode("utf-8")).hexdigest()
    return "h:" + h
