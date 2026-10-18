# -*- coding: utf-8 -*-
"""Testes da cota diária local da busca de empresas."""

import pytest


@pytest.fixture
def quota_path(tmp_path, monkeypatch):
    p = tmp_path / "quota.json"

    monkeypatch.setattr(
        "empresa_busca.quota.DailyQuota._quota_file", lambda self: p,
    )
    return p


def test_saldo_inicial(quota_path):
    from datetime import date

    from empresa_busca.quota import consumo_hoje, saldo_restante

    d, u = consumo_hoje()
    assert u == 0
    assert d == date.today().isoformat()
    assert saldo_restante(50) == 50


def test_registro_incrementa(quota_path):
    from empresa_busca.quota import consumo_hoje, registrar_consumo, saldo_restante

    registrar_consumo(3)
    assert consumo_hoje()[1] == 3
    assert saldo_restante(50) == 47


def test_limite_diario_respeitado(quota_path):
    from empresa_busca.quota import registrar_consumo, saldo_restante

    registrar_consumo(48)
    assert saldo_restante(50) == 2


def test_reset_outro_dia(quota_path):
    quota_path.write_text(
        '{"date": "1999-12-31", "count": 99}',
        encoding="utf-8",
    )
    from empresa_busca.quota import consumo_hoje, saldo_restante

    assert consumo_hoje()[1] == 0
    assert saldo_restante(50) == 50
