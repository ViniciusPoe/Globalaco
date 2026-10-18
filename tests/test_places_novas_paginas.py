# -*- coding: utf-8 -*-
"""Paginação focada em empresas novas para o cadastro Places."""

from unittest.mock import MagicMock, patch

from empresa_busca.google_places import buscar_texto_novas_para_cadastro


def _place(name: str, nome: str):
    return {
        "name": name,
        "displayName": {"text": nome},
        "formattedAddress": "Rua X",
        "addressComponents": [],
    }


def test_para_quando_atinge_n_desejadas():
    p1 = {
        "places": [
            _place("places/a", "A"),
            _place("places/b", "B"),
        ],
        "nextPageToken": "t2",
    }
    p2 = {
        "places": [_place("places/c", "C")],
    }

    def fake_post(*_a, **_k):
        fake_post.n += 1
        r = MagicMock()
        r.status_code = 200
        r.json.return_value = p1 if fake_post.n == 1 else p2
        return r

    fake_post.n = 0
    with patch("empresa_busca.google_places.requests.post", fake_post):
        rows, nreq = buscar_texto_novas_para_cadastro(
            "k",
            "q",
            3,
            set(),
            max_paginas=5,
        )
    assert len(rows) == 3
    assert nreq == 2


def test_ignora_ja_cadastradas_e_pedemais():
    bloqueado = {"p:places/a"}
    p1 = {
        "places": [
            _place("places/a", "Velha"),
            _place("places/b", "Nova"),
        ],
        "nextPageToken": None,
    }

    with patch("empresa_busca.google_places.requests.post") as m:
        m.return_value.status_code = 200
        m.return_value.json = lambda: p1
        rows, nreq = buscar_texto_novas_para_cadastro(
            "k",
            "q",
            2,
            bloqueado,
            max_paginas=3,
        )
    assert nreq == 1
    assert len(rows) == 1
    assert rows[0]["nome"] == "Nova"
