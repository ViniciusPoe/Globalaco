# -*- coding: utf-8 -*-

from empresa_busca.dedup import chave_dedup_global


def test_chave_place():
    r = {"place_resource": "places/abc", "nome": "X", "telefone": "", "endereco": ""}
    assert chave_dedup_global(r).startswith("p:")


def test_chave_hash_estavel():
    r = {"place_resource": "", "nome": "Foo", "telefone": "11999999999", "endereco": "Rua 1"}
    assert chave_dedup_global(r) == chave_dedup_global(dict(r))
