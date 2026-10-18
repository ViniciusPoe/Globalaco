# -*- coding: utf-8 -*-
"""Processo background persistente para lembretes do Global Aco.

Lancado pelo app na inicializacao. Roda em loop verificando lembretes
pendentes em segundo plano. Usa mutex do Windows para garantir
instancia unica. Mostra alerta nativo em primeiro plano.
"""

import ctypes
import logging
import os
import sys
import time

# Garantir que o diretorio do script esta no path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

LOG_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "reminder_checker.log",
)
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("reminder_checker")

# ── Mutex Windows (instancia unica) ─────────────────────────────────────

MUTEX_NAME = "Global_Aco_Reminder_Checker_Mutex"


def _adquirir_mutex():
    """Tenta criar mutex do Windows. Retorna handle ou None se ja existe."""
    kernel32 = ctypes.windll.kernel32
    ERROR_ALREADY_EXISTS = 183
    handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
        kernel32.CloseHandle(handle)
        return None
    return handle


# ── Notificacao ──────────────────────────────────────────────────────────

def mostrar_notificacao(titulo, mensagem):
    """Mostra alerta nativo em primeiro plano e prioriza o app se aberto."""
    from reminder_alert import mostrar_alerta_lembrete

    mostrar_alerta_lembrete(titulo, mensagem)


def _formatar_data(dt):
    if not dt:
        return ""
    try:
        if hasattr(dt, "strftime"):
            return dt.strftime("%d/%m/%Y %H:%M")
        from datetime import datetime
        return datetime.strptime(str(dt)[:19], "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M")
    except (ValueError, AttributeError):
        return str(dt)


# ── Loop principal ───────────────────────────────────────────────────────

def verificar_uma_vez():
    """Executa uma verificacao de lembretes pendentes."""
    try:
        from database import Database
        db = Database()
    except Exception as e:
        log.error("Erro ao conectar ao banco: %s", e)
        return

    try:
        pendentes = db.listar_lembretes_pendentes()
    except Exception as e:
        log.error("Erro ao buscar lembretes: %s", e)
        return

    from database.lembretes_repo import tipo_legivel

    for lb in pendentes:
        titulo_lb = lb.get("titulo", "Lembrete")
        tipo = tipo_legivel(lb.get("entidade_tipo", ""))
        nome = lb.get("entidade_nome", "") or ""
        data = _formatar_data(lb.get("data_lembrete"))

        if nome:
            subtitulo = f"{tipo}: {nome}"
        else:
            subtitulo = tipo

        linhas = [titulo_lb, "", subtitulo]
        if data:
            linhas.append(f"Agendado para: {data}")

        mostrar_notificacao(
            "Global Aco - Lembrete",
            "\n".join(linhas),
        )

        try:
            db.marcar_lembrete_notificado(lb["id"])
            log.info("Lembrete %s notificado.", lb["id"])
        except Exception as e:
            log.error("Erro ao marcar lembrete %s: %s", lb["id"], e)


def main():
    mutex = _adquirir_mutex()
    if mutex is None:
        # Ja existe outra instancia rodando
        sys.exit(0)

    try:
        log.info("Reminder checker iniciado.")
        while True:
            verificar_uma_vez()
            time.sleep(15)
    finally:
        log.info("Reminder checker finalizado.")
        ctypes.windll.kernel32.CloseHandle(mutex)


if __name__ == "__main__":
    main()
