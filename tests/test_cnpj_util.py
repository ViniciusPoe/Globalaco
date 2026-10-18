# -*- coding: utf-8 -*-
import unittest

from cnpj_util import (
    formatar_cnpj,
    formatar_cnpj_cpf,
    formatar_cpf,
    normalizar_cnpj,
    validar_cnpj,
    validar_cnpj_cpf_opcional,
    validar_cnpj_opcional,
    validar_cpf,
    validar_cpf_opcional,
)


class TestCnpjUtil(unittest.TestCase):
    def test_normalizar_remove_mascara(self):
        self.assertEqual(normalizar_cnpj("12.345.678/0001-90"), "12345678000190")
        self.assertEqual(normalizar_cnpj(""), "")

    def test_validar_rejeita_todos_iguais(self):
        self.assertFalse(validar_cnpj("11111111111111"))
        self.assertFalse(validar_cnpj("00000000000000"))

    def test_validar_rejeita_tamanho(self):
        self.assertFalse(validar_cnpj("123"))
        self.assertFalse(validar_cnpj(""))

    def test_validar_cnpj_opcional(self):
        self.assertTrue(validar_cnpj_opcional(""))
        self.assertTrue(validar_cnpj_opcional("  \t "))
        self.assertFalse(validar_cnpj_opcional("11111111111111"))

    def test_formatar_quatorze_digitos(self):
        self.assertEqual(
            formatar_cnpj("11222333000181"),
            "11.222.333/0001-81",
        )

    def test_formatar_curto_retorna_strip(self):
        self.assertEqual(formatar_cnpj("  abc  "), "abc")

    def test_validar_cnpj_conhecido(self):
        # Algoritmo oficial (exemplo com dígitos verificadores corretos)
        self.assertTrue(validar_cnpj("11222333000181"))

    def test_validar_cpf_conhecido(self):
        self.assertTrue(validar_cpf("39053344705"))

    def test_validar_cpf_opcional(self):
        self.assertTrue(validar_cpf_opcional(""))
        self.assertFalse(validar_cpf_opcional("11111111111"))

    def test_validar_cnpj_cpf_opcional(self):
        self.assertTrue(validar_cnpj_cpf_opcional(""))
        self.assertTrue(validar_cnpj_cpf_opcional("39053344705"))
        self.assertTrue(validar_cnpj_cpf_opcional("11222333000181"))
        self.assertFalse(validar_cnpj_cpf_opcional("123"))
        self.assertFalse(validar_cnpj_cpf_opcional("123456789012"))

    def test_formatar_cpf(self):
        self.assertEqual(formatar_cpf("39053344705"), "390.533.447-05")

    def test_formatar_cnpj_cpf(self):
        self.assertEqual(
            formatar_cnpj_cpf("39053344705"),
            "390.533.447-05",
        )
        self.assertEqual(
            formatar_cnpj_cpf("11222333000181"),
            "11.222.333/0001-81",
        )


if __name__ == "__main__":
    unittest.main()
