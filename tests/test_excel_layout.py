# -*- coding: utf-8 -*-
import unittest

from export.excel_layout import _build_merge_map, _cell_text, _scan_layout


class _FakeSheet:
    """Planilha mínima compatível com _scan_layout (sem xlrd real)."""

    def __init__(self, cells, nrows, ncols, merged_cells=None):
        self._cells = cells
        self.nrows = nrows
        self.ncols = ncols
        # (rlo, rhi, clo, chi) com rhi/chi exclusivos (como xlrd)
        self.merged_cells = merged_cells or []

    def cell_value(self, r, c):
        return self._cells.get((r, c), "")

    def cell(self, r, c):
        """_scan_layout usa ws.cell para tipo de data (constantes xlrd)."""
        from export import _lazy

        _lazy._ensure_excel()
        return _FakeCell(_lazy.xlrd.XL_CELL_EMPTY)


class _FakeCell:
    __slots__ = ("ctype",)

    def __init__(self, ctype):
        self.ctype = ctype


class _FakeBook:
    def __init__(self, sheet):
        self._sheet = sheet

    def sheet_by_index(self, _i):
        return self._sheet


class TestExcelLayoutHelpers(unittest.TestCase):
    def test_build_merge_map_vazio(self):
        ws = _FakeSheet({}, 5, 5, [])
        self.assertEqual(_build_merge_map(ws), {})

    def test_build_merge_map_um_intervalo(self):
        # merge (0,1) x (0,2) -> uma linha, colunas 0-1 (chi exclusivo 2)
        ws = _FakeSheet({}, 3, 3, [(0, 1, 0, 2)])
        m = _build_merge_map(ws)
        self.assertEqual(m.get((0, 0)), (0, 1, 0, 2))
        self.assertEqual(m.get((0, 1)), (0, 1, 0, 2))

    def test_cell_text_string(self):
        ws = _FakeSheet({(1, 1): "  x  "}, 3, 3)
        self.assertEqual(_cell_text(ws, 1, 1), "x")

    def test_cell_text_ausente(self):
        ws = _FakeSheet({}, 3, 3)
        self.assertEqual(_cell_text(ws, 0, 0), "")


class TestScanLayoutMinimal(unittest.TestCase):
    """Template reduzido: cabeçalho de itens, linhas de dados, total."""

    def _minimal_sheet(self):
        cells = {
            (0, 0): "Nº COTAÇÃO",
            (0, 1): "0101",
            (1, 0): "Data:",
            (1, 1): "01/01/2025",
            (8, 0): "ITEM",
            (8, 1): "QUANT",
            (8, 3): "DESCRIÇÃO",
            (8, 5): "PREÇO UNI",
            (8, 7): "TOTAL",
            (9, 0): "1",
            (10, 0): "2",
            (11, 7): "TOTAL",
        }
        return _FakeSheet(cells, nrows=15, ncols=8, merged_cells=[])

    def test_scan_layout_encontra_itens_e_total(self):
        rb = _FakeBook(self._minimal_sheet())
        layout = _scan_layout(rb)
        self.assertEqual(layout["items_header_row"], 8)
        self.assertEqual(layout["item_first_row"], 9)
        self.assertEqual(layout["item_desc_col"], 3)
        self.assertIn("item_price_col", layout)
        self.assertIn("total_row", layout)
        self.assertEqual(layout["cotacao_row"], 0)
        self.assertEqual(layout["cotacao_col"], 1)
        self.assertFalse(layout["cotacao_inline"])


if __name__ == "__main__":
    unittest.main()
