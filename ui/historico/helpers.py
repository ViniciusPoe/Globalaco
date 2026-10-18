# -*- coding: utf-8 -*-
"""Helpers de formatação da tela de histórico."""

from datetime import datetime


def formatar_data(created_at):
    if not created_at:
        return ""
    try:
        if isinstance(created_at, str):
            dt_obj = datetime.fromisoformat(created_at.split(" ")[0])
            return dt_obj.strftime("%d/%m/%Y")
        return created_at.strftime("%d/%m/%Y")
    except (ValueError, AttributeError):
        return str(created_at)


_STATUS_LABEL = {
    "pendente": "Pendente",
    "pedido": "Pedido",
    "cancelada": "Reprovada",
}


def normalizar_status_cotacao(status):
    status_norm = (status or "").strip().lower()
    if status_norm in {"", "concluida", "rascunho"}:
        return "pendente"
    return status_norm


def status_label(status):
    """Retorna o label amigável para exibição na UI."""
    status_norm = normalizar_status_cotacao(status)
    return _STATUS_LABEL.get(status_norm, status_norm.capitalize())


def tag_status(idx, cotacao):
    status = normalizar_status_cotacao(cotacao.get("status"))
    base = {
        "pedido": "pedido",
        "cancelada": "cancelada",
    }.get(status, "pendente")
    row = "even" if idx % 2 == 0 else "odd"
    return (f"{base}_{row}",)


def formatar_datetime(created):
    if not created:
        return ""
    try:
        if isinstance(created, str):
            dt_obj = datetime.strptime(created, "%Y-%m-%d %H:%M:%S")
        else:
            dt_obj = created
        return dt_obj.strftime("%d/%m/%Y %H:%M")
    except (ValueError, AttributeError):
        return str(created)
