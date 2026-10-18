# -*- coding: utf-8 -*-
"""Parser de JSON retornado por modelos de I.A."""

import unittest

from propaganda.ia_gerar_texto import extrair_json_da_resposta_ia


class ExtrairJsonIaTest(unittest.TestCase):
    def test_json_puro(self):
        d = extrair_json_da_resposta_ia(
            '{"assunto_email": "A", "corpo_email": "B", "corpo_whatsapp": "C"}',
        )
        self.assertEqual(d["assunto_email"], "A")

    def test_com_cerca_markdown(self):
        raw = """```json
{"assunto_email": "X", "corpo_email": "Y", "corpo_whatsapp": "Z"}
```"""
        d = extrair_json_da_resposta_ia(raw)
        self.assertEqual(d["corpo_whatsapp"], "Z")


if __name__ == "__main__":
    unittest.main()
