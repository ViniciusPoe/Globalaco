# -*- coding: utf-8 -*-
"""Testes do textQuery de busca de fornecedores por produto (Places)."""

import unittest

from empresa_busca.fornecedor_produto_texto import montar_texto_busca_fornecedor_produto


class MontarTextoFornecedorProdutoTest(unittest.TestCase):
    def test_vazio(self):
        self.assertEqual(montar_texto_busca_fornecedor_produto("", None), "")
        self.assertEqual(montar_texto_busca_fornecedor_produto("   ", "SP"), "")

    def test_sem_uf_inclui_brasil(self):
        t = montar_texto_busca_fornecedor_produto("tubo galvanizado", None)
        self.assertIn("tubo galvanizado", t)
        self.assertIn("fornecedor", t)
        self.assertTrue(t.endswith("Brasil"))

    def test_com_uf_inclui_nome_estado(self):
        t = montar_texto_busca_fornecedor_produto("luva", "sp")
        self.assertIn("luva", t)
        self.assertIn("São Paulo", t)
        self.assertTrue(t.endswith("Brasil"))


if __name__ == "__main__":
    unittest.main()
