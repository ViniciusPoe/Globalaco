# -*- coding: utf-8 -*-
"""Funções utilitárias compartilhadas."""

import logging
import threading

_log = logging.getLogger(__name__)


def safe_thread(target, on_done=None, on_error=None, widget=None, daemon=True):
    """Inicia uma thread com tratamento de exceções.

    target:   função executada na thread
    on_done:  fn(resultado) chamada no thread principal via widget.after
    on_error: fn(exception) chamada no thread principal via widget.after
    widget:   widget tkinter para widget.after (obrigatório se on_done/on_error)
    """
    def wrapper():
        try:
            result = target()
        except Exception as ex:
            _log.error("Erro em thread: %s", ex, exc_info=True)
            # Python apaga o nome `ex` ao sair do except; guarda numa variável
            # que sobrevive para o callback agendado no loop do tkinter.
            erro = ex
            if on_error and widget:
                try:
                    widget.after(0, lambda: on_error(erro))
                except Exception:
                    pass
            return
        if on_done and widget:
            try:
                widget.after(0, lambda: on_done(result))
            except Exception:
                pass

    t = threading.Thread(target=wrapper, daemon=daemon)
    t.start()
    return t


def fmt_money(value):
    """Formata valor numérico como moeda brasileira (R$ X.XXX,XX)."""
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_num_cotacao(numero):
    """Remove / de números antigos para exibição consistente (mmdd - NNN)."""
    return str(numero).replace("/", "") if numero else ""


def parse_float(text, default=0.0):
    """Converte texto com vírgula BR para float. Retorna default se inválido."""
    if not text or not text.strip():
        return default
    try:
        return float(text.strip().replace(",", "."))
    except (ValueError, TypeError):
        return default


def parse_float_strict(text):
    """Converte texto com vírgula BR para float. Levanta ValueError se inválido."""
    return float((text or "0").strip().replace(",", "."))


def clear_entries(*entries):
    """Limpa o conteúdo de múltiplos Entry widgets."""
    for entry in entries:
        entry.delete(0, "end")


def set_entry(entry, value):
    """Limpa e preenche um Entry widget com o valor dado."""
    entry.delete(0, "end")
    entry.insert(0, str(value))


def get_base_price(item):
    """Retorna o preço base de um item (antes de desconto/acréscimo)."""
    return item.get("base_preco_unitario", item.get("preco_unitario", 0.0))
