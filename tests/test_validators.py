# -*- coding: utf-8 -*-
import unittest

import validators


class TestValidators(unittest.TestCase):
    def test_validar_email_opcional(self):
        self.assertTrue(validators.validar_email(""))
        self.assertTrue(validators.validar_email("a@b.co"))

    def test_validar_email_invalido(self):
        self.assertFalse(validators.validar_email("sem_arroba"))

    def test_validar_telefone_opcional(self):
        self.assertTrue(validators.validar_telefone(""))
        self.assertTrue(validators.validar_telefone("(11) 98765-4321"))
        self.assertTrue(validators.validar_telefone("11987654321"))

    def test_validar_telefone_digitos(self):
        self.assertFalse(validators.validar_telefone("12345"))

    def test_formatar_telefone_onze(self):
        self.assertEqual(
            validators.formatar_telefone("11999887766"),
            "(11) 99988-7766",
        )

    def test_formatar_telefone_dez(self):
        self.assertEqual(
            validators.formatar_telefone("1133334444"),
            "(11) 3333-4444",
        )


if __name__ == "__main__":
    unittest.main()
