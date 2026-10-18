# -*- coding: utf-8 -*-
"""Alertas nativos de lembrete no Windows."""

from __future__ import annotations

import ctypes

import config as cfg

_user32 = ctypes.windll.user32

MB_ICONWARNING = 0x00000030
MB_OK = 0x00000000
MB_SETFOREGROUND = 0x00010000
MB_SYSTEMMODAL = 0x00001000
MB_TOPMOST = 0x00040000

SW_RESTORE = 9
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_SHOWWINDOW = 0x0040
HWND_TOPMOST = -1
HWND_NOTOPMOST = -2


def encontrar_janela_app() -> int:
    """Retorna o handle da janela principal do app, se ela estiver aberta."""
    try:
        return int(_user32.FindWindowW(None, cfg.WINDOW_TITLE) or 0)
    except Exception:
        return 0


def trazer_app_para_frente() -> int:
    """Tenta restaurar e jogar a janela principal do app para frente."""
    hwnd = encontrar_janela_app()
    if not hwnd:
        return 0
    try:
        _user32.AllowSetForegroundWindow(-1)
    except Exception:
        pass
    try:
        _user32.ShowWindow(hwnd, SW_RESTORE)
        _user32.SetWindowPos(
            hwnd,
            HWND_TOPMOST,
            0,
            0,
            0,
            0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW,
        )
        _user32.SetWindowPos(
            hwnd,
            HWND_NOTOPMOST,
            0,
            0,
            0,
            0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW,
        )
        _user32.BringWindowToTop(hwnd)
        _user32.SetForegroundWindow(hwnd)
        _user32.SetActiveWindow(hwnd)
    except Exception:
        pass
    return hwnd


def mostrar_alerta_lembrete(titulo: str, mensagem: str) -> None:
    """Mostra um alerta em primeiro plano e prioriza o app quando ele existir."""
    hwnd = trazer_app_para_frente()
    try:
        _user32.MessageBeep(MB_ICONWARNING)
    except Exception:
        pass
    _user32.MessageBoxW(
        hwnd or 0,
        mensagem,
        titulo,
        MB_OK | MB_ICONWARNING | MB_TOPMOST | MB_SETFOREGROUND | MB_SYSTEMMODAL,
    )
