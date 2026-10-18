# -*- coding: utf-8 -*-
"""Deduplicação de resultados na mesma solicitação Text Search."""

from unittest.mock import MagicMock, patch

from empresa_busca.google_places import _chave_unica_local, buscar_texto


def test_chave_usa_name_do_place():
    p = {
        "name": "places/abc123",
        "displayName": {"text": "Empresa X"},
    }
    assert _chave_unica_local(p) == "id:places/abc123"


def test_chave_fallback_sem_name():
    p = {
        "displayName": {"text": "Loja Y"},
        "nationalPhoneNumber": "(11) 99999-9999",
        "formattedAddress": "Rua A, 1",
    }
    k1 = _chave_unica_local(p)
    k2 = _chave_unica_local(dict(p))
    assert k1 == k2
    assert k1.startswith("fb:")


def test_buscar_remove_duplicados_na_mesma_pagina():
    payload = {
        "places": [
            {
                "name": "places/dup",
                "displayName": {"text": "Igual"},
                "formattedAddress": "Mesmo",
            },
            {
                "name": "places/dup",
                "displayName": {"text": "Igual"},
                "formattedAddress": "Mesmo",
            },
            {
                "name": "places/outro",
                "displayName": {"text": "Outra"},
                "formattedAddress": "B",
            },
        ],
    }
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = payload

    with patch("empresa_busca.google_places.requests.post", return_value=mock_resp):
        rows = buscar_texto("fake-key", "x", 10)

    assert len(rows) == 2
    assert rows[0]["nome"] == "Igual"
    assert rows[1]["nome"] == "Outra"
