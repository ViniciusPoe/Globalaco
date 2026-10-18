# -*- coding: utf-8 -*-
import unittest

from utils import fmt_money, fmt_num_cotacao


class TestUtils(unittest.TestCase):
    def test_fmt_money(self):
        self.assertEqual(fmt_money(1234.5), "R$ 1.234,50")
        self.assertEqual(fmt_money(0), "R$ 0,00")

    def test_fmt_num_cotacao(self):
        self.assertEqual(fmt_num_cotacao("0320/ - 001"), "0320 - 001")
        self.assertEqual(fmt_num_cotacao(None), "")


if __name__ == "__main__":
    unittest.main()
