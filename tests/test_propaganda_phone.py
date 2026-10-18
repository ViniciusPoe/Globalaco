# -*- coding: utf-8 -*-
"""Testes utilitários de link WhatsApp (propaganda)."""

import unittest

from propaganda.whatsapp_link import telefone_para_wa_me, url_whatsapp


class PropagandaPhoneTest(unittest.TestCase):
    def test_telefone_11_digitos(self):
        self.assertEqual(
            telefone_para_wa_me("(11) 98765-4321"),
            "5511987654321",
        )

    def test_telefone_10_digitos(self):
        self.assertEqual(
            telefone_para_wa_me("1133334444"),
            "551133334444",
        )

    def test_url_contem_texto(self):
        u = url_whatsapp("(11) 98765-4321", "Oi teste")
        self.assertIn("wa.me/5511987654321", u)
        self.assertIn("text=", u)


if __name__ == "__main__":
    unittest.main()
