# -*- coding: utf-8 -*-

from empresa_busca.ufs import (
    montar_texto_busca_places,
    sigla_de_label_combo,
)


def test_montar_sem_uf():
    assert montar_texto_busca_places("  foo  ", None) == "foo"


def test_montar_com_uf():
    t = montar_texto_busca_places("construtora", "mg")
    assert "construtora" in t
    assert "Minas Gerais" in t
    assert t.endswith("Brasil")


def test_sigla_combo():
    assert sigla_de_label_combo("SP — São Paulo") == "SP"
    assert sigla_de_label_combo("xx") is None
