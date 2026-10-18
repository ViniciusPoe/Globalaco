# -*- coding: utf-8 -*-
"""Persistência da cota diária de resultados (arquivo em ~/.globalaco)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path


class DailyQuota:
    """Cota diária genérica baseada em arquivo JSON."""

    def __init__(self, filename: str):
        self._filename = filename

    def _quota_file(self) -> Path:
        d = Path.home() / ".globalaco"
        d.mkdir(parents=True, exist_ok=True)
        return d / self._filename

    def _read_state(self) -> dict:
        p = self._quota_file()
        if not p.is_file():
            return {}
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}

    def _write_state(self, data: dict) -> None:
        p = self._quota_file()
        p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def consumo_hoje(self) -> tuple[str, int]:
        """Retorna (data_iso, quantidade já consumida hoje)."""
        today = date.today().isoformat()
        data = self._read_state()
        if data.get("date") != today:
            return today, 0
        return today, int(data.get("count", 0))

    def saldo_restante(self, limite_diario: int) -> int:
        _, usado = self.consumo_hoje()
        return max(0, limite_diario - usado)

    def registrar_consumo(self, n: int) -> None:
        """Incrementa o contador do dia após busca bem-sucedida."""
        if n < 1:
            return
        today, usado = self.consumo_hoje()
        self._write_state({"date": today, "count": usado + n})


# Instâncias para uso direto (compatibilidade com imports existentes)
_empresa_quota = DailyQuota("empresa_busca_quota.json")

consumo_hoje = _empresa_quota.consumo_hoje
saldo_restante = _empresa_quota.saldo_restante
registrar_consumo = _empresa_quota.registrar_consumo
