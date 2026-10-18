# -*- coding: utf-8 -*-
"""Regenera export/excel_fill/ a partir do monolito export/excel_fill.py (se existir)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
src_path = ROOT / "export" / "excel_fill.py"
if not src_path.is_file():
    raise SystemExit(
        "Coloque uma copia do monolito em export/excel_fill.py ou restaure do git."
    )
text = src_path.read_text(encoding="utf-8")
lines = text.splitlines(keepends=True)


def chunk(start: int, end: int) -> str:
    return "".join(lines[start - 1 : end])


base_hdr = "# -*- coding: utf-8 -*-\n"

shim = base_hdr + '"""Shim lazy para xlwt."""\nfrom export import _lazy\n\n\nclass _XlwtShim:\n    def __getattr__(self, name):\n        _lazy._ensure_excel()\n        return getattr(_lazy.xlwt, name)\n\n\nxlwt = _XlwtShim()\n'
out_dir = ROOT / "export" / "excel_fill"
out_dir.mkdir(exist_ok=True)
(out_dir / "_xlwt_shim.py").write_text(shim, encoding="utf-8")

vendor = (
    base_hdr
    + '"""Campos do vendedor no template."""\nimport logging\n\n'
    + "from export.excel_styles import _get_style_from_template\n\n"
    + "log = logging.getLogger(__name__)\n\n"
    + chunk(29, 117)
)
(out_dir / "vendor.py").write_text(vendor, encoding="utf-8")

logo = (
    base_hdr
    + '"""Logos no cabecalho da planilha."""\nimport logging\nimport os\n\n'
    + "from export.paths import ASSETS_DIR, BASE_DIR\n\n"
    + "log = logging.getLogger(__name__)\n\n"
    + chunk(119, 166)
    + chunk(804, 834)
)
(out_dir / "logo.py").write_text(logo, encoding="utf-8")

fields = (
    base_hdr
    + '"""Numero, data, cliente e condicoes."""\nimport logging\nimport re\n'
    + "from datetime import datetime\n\n"
    + "from export.excel_dates import _data_para_serial_xls, _data_por_extenso\n"
    + "from export.excel_layout import _build_merge_map, _cell_text\n"
    + "from export.excel_styles import _get_style_from_template\n\n"
    + "log = logging.getLogger(__name__)\n\n"
    + chunk(168, 314)
    + chunk(599, 624)
)
(out_dir / "fields.py").write_text(fields, encoding="utf-8")

items = (
    base_hdr
    + '"""Area e linhas de itens."""\nimport logging\n\n'
    + "from export import _lazy\n"
    + "from export.excel_styles import (\n"
    + "    _get_style_from_template,\n"
    + "    _get_style_with_num_format,\n"
    + "    _style_with_right_border,\n"
    + ")\n\n"
    + "log = logging.getLogger(__name__)\n\n"
    + chunk(317, 523)
)
(out_dir / "items.py").write_text(items, encoding="utf-8")

tb = (
    base_hdr
    + '"""Totais, bordas e correcao de merges."""\nimport logging\n\n'
    + "from export.excel_styles import (\n"
    + "    _get_style_from_template,\n"
    + "    _get_style_with_num_format,\n"
    + "    _style_with_right_border,\n"
    + ")\n\n"
    + "log = logging.getLogger(__name__)\n\n"
    + chunk(525, 711)
)
(out_dir / "totals_borders.py").write_text(tb, encoding="utf-8")

custom = (
    base_hdr
    + '"""Ajustes especificos por template."""\nimport logging\n\n'
    + "from export.excel_fill._xlwt_shim import xlwt\n"
    + "from export.excel_fill.logo import _inserir_logos_multiplos\n"
    + "from export.excel_styles import (\n"
    + "    _get_style_from_template,\n"
    + "    _get_style_with_num_format,\n"
    + ")\n\n"
    + "log = logging.getLogger(__name__)\n\n"
    + chunk(713, 802)
    + chunk(836, 1070)
)
(out_dir / "custom.py").write_text(custom, encoding="utf-8")

init = base_hdr + '"""Preenchimento da planilha de cotacao (.xls)."""\n\n'
init += """from export.excel_fill.custom import (
    _customizar_acos_iguatemi,
    _customizar_ganges,
    _customizar_global_aco,
    _customizar_total_tubos,
    _customizar_unitubos_prime,
)
from export.excel_fill.fields import (
    _escrever_condicoes_pos_itens,
    _escrever_condicoes_pre_itens,
    _escrever_dados_cliente,
    _escrever_data,
    _escrever_numero_cotacao,
)
from export.excel_fill.items import _escrever_itens, _preparar_area_itens
from export.excel_fill.logo import _inserir_logo
from export.excel_fill.totals_borders import (
    _aplicar_borda_direita,
    _corrigir_bordas_merges,
    _escrever_totais,
)
from export.excel_fill.vendor import _preencher_dados_vendedor

__all__ = [
    "_aplicar_borda_direita",
    "_corrigir_bordas_merges",
    "_customizar_acos_iguatemi",
    "_customizar_ganges",
    "_customizar_global_aco",
    "_customizar_total_tubos",
    "_customizar_unitubos_prime",
    "_escrever_condicoes_pos_itens",
    "_escrever_condicoes_pre_itens",
    "_escrever_dados_cliente",
    "_escrever_data",
    "_escrever_itens",
    "_escrever_numero_cotacao",
    "_escrever_totais",
    "_inserir_logo",
    "_preparar_area_itens",
    "_preencher_dados_vendedor",
]
"""
(out_dir / "__init__.py").write_text(init, encoding="utf-8")
print("Wrote", out_dir)
