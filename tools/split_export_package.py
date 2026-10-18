# -*- coding: utf-8 -*-
"""LEGADO: regenera o pacote ``export/`` a partir de ``export.py`` na raiz.

O estado atual do repositório já é o pacote ``export/`` (com ``excel_fill/``
como subpacote). Este script **sobrescreve** ficheiros em ``export/`` e só deve
ser usado se tiveres um monólito ``export.py`` antigo e quiseres reconstruir.

Ver também ``README.md`` (secção *Ferramentas em tools/*).

Uso: colocar ``export.py`` na raiz do projeto e executar ``python tools/split_export_package.py``.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "export.py"
OUT = ROOT / "export"


def main():
    if not SRC.is_file():
        print("Arquivo não encontrado:", SRC, file=sys.stderr)
        sys.exit(1)
    lines = SRC.read_text(encoding="utf-8").splitlines(keepends=True)

    def sl(a: int, b: int) -> list[str]:
        return lines[a - 1 : b]

    OUT.mkdir(exist_ok=True)

    (OUT / "paths.py").write_text(
        '''# -*- coding: utf-8 -*-
"""Caminhos de templates e assets para exportação."""

import os

_PKG_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(_PKG_DIR)
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
TEMPLATE_PATH = os.path.join(TEMPLATES_DIR, "MODELO DE COTAÇÃO - GLOBAL AÇOS.xls")
LOGO_PATH = os.path.join(ASSETS_DIR, "logo_global_aco.jpg")
''',
        encoding="utf-8",
    )

    lazy_txt = "".join(sl(14, 29))
    (OUT / "_lazy.py").write_text(
        '"""Imports tardios: xlrd, xlwt, xlutils.copy, fpdf."""\n\n' + lazy_txt + "\n",
        encoding="utf-8",
    )

    # excel_styles: linhas 43-112 + shim (evita xlwt antes de _ensure_excel)
    style_lines = sl(43, 112)
    shim = (
        "class _XlwtShim:\n"
        '    """Delega para _lazy.xlwt após _ensure_excel."""\n\n'
        "    def __getattr__(self, name):\n"
        "        _lazy._ensure_excel()\n"
        "        return getattr(_lazy.xlwt, name)\n\n\n"
        "xlwt = _XlwtShim()\n\n"
    )
    (OUT / "excel_styles.py").write_text(
        "# -*- coding: utf-8 -*-\n"
        '"""Estilos xlwt copiados do template Excel."""\n\n'
        "import logging\n\n"
        "from export import _lazy\n\n"
        "log = logging.getLogger(__name__)\n\n"
        + shim
        + "".join(style_lines)
        + "\n",
        encoding="utf-8",
    )

    # excel_layout: 119-536, injeta xlrd no início de _scan_layout
    layout_raw = "".join(sl(119, 536))
    marker = "def _scan_layout(rb):\n"
    idx = layout_raw.find(marker)
    if idx == -1:
        raise SystemExit("marker not found")
    rest = layout_raw[idx + len(marker) :]
    dq = rest.find('"""')
    if dq == -1:
        raise SystemExit("docstring start not found")
    dq2 = rest.find('"""', dq + 3)
    if dq2 == -1:
        raise SystemExit("docstring end not found")
    insert_at = idx + len(marker) + dq2 + 3
    # pular newline após fechamento
    while insert_at < len(layout_raw) and layout_raw[insert_at] in "\r\n":
        insert_at += 1
    inject = (
        "    from export import _lazy\n"
        "    _lazy._ensure_excel()\n"
        "    xlrd = _lazy.xlrd\n"
    )
    layout_fixed = layout_raw[:insert_at] + inject + layout_raw[insert_at:]

    (OUT / "excel_layout.py").write_text(
        "# -*- coding: utf-8 -*-\n"
        '"""Varredura do template .xls (posição de campos)."""\n\n'
        "import logging\n"
        "import re\n\n"
        "log = logging.getLogger(__name__)\n\n"
        + layout_fixed
        + "\n",
        encoding="utf-8",
    )

    (OUT / "excel_dates.py").write_text(
        "# -*- coding: utf-8 -*-\n"
        '"""Conversão de datas para Excel e texto por extenso."""\n\n'
        "import logging\n"
        "from datetime import datetime\n\n"
        "log = logging.getLogger(__name__)\n\n"
        + "".join(sl(637, 667))
        + "\n",
        encoding="utf-8",
    )

    # 543-631: vendedor; 674-1621: logo + escrita (633-672 = datas, em excel_dates)
    fill_raw = "".join(sl(543, 632)) + "".join(sl(674, 1621))
    prep_marker = "def _preparar_area_itens(rb, wb, ws, layout, itens, ncols, nrows):\n"
    pidx = fill_raw.find(prep_marker)
    if pidx == -1:
        raise SystemExit("preparar_area_itens not found")
    rest2 = fill_raw[pidx + len(prep_marker) :]
    d1 = rest2.find('"""')
    d2 = rest2.find('"""', d1 + 3)
    ins = pidx + len(prep_marker) + d2 + 3
    while ins < len(fill_raw) and fill_raw[ins] in "\r\n":
        ins += 1
    fill_inject = (
        "    from export import _lazy\n"
        "    _lazy._ensure_excel()\n"
        "    xlrd = _lazy.xlrd\n"
    )
    fill_fixed = fill_raw[:ins] + fill_inject + fill_raw[ins:]

    fill_shim = (
        "class _XlwtShim:\n"
        "    def __getattr__(self, name):\n"
        "        _lazy._ensure_excel()\n"
        "        return getattr(_lazy.xlwt, name)\n\n\n"
        "xlwt = _XlwtShim()\n\n"
    )

    (OUT / "excel_fill.py").write_text(
        "# -*- coding: utf-8 -*-\n"
        '"""Preenchimento da planilha de cotação (.xls)."""\n\n'
        "import logging\n"
        "import os\n"
        "import re\n"
        "from datetime import datetime\n\n"
        "from export import _lazy\n"
        "from export.paths import ASSETS_DIR, BASE_DIR\n"
        "from export.excel_dates import _data_para_serial_xls, _data_por_extenso\n"
        "from export.excel_layout import _build_merge_map, _cell_text\n"
        "from export.excel_styles import (\n"
        "    _get_style_from_template,\n"
        "    _get_style_with_num_format,\n"
        "    _style_with_right_border,\n"
        ")\n\n"
        "log = logging.getLogger(__name__)\n\n"
        + fill_shim
        + fill_fixed
        + "\n",
        encoding="utf-8",
    )

    export_fn = "".join(sl(1627, 1770))
    export_fn = export_fn.replace("TEMPLATE_PATH", "paths.TEMPLATE_PATH")
    export_fn = export_fn.replace("BASE_DIR", "paths.BASE_DIR")
    export_fn = export_fn.replace("_ensure_excel()", "_lazy._ensure_excel()")
    export_fn = export_fn.replace("xlrd.open_workbook", "_lazy.xlrd.open_workbook")
    export_fn = export_fn.replace("wb = xl_copy(rb)", "wb = _lazy.xl_copy(rb)")

    (OUT / "excel_export.py").write_text(
        "# -*- coding: utf-8 -*-\n"
        '"""Orquestração: gera arquivo .xls da cotação."""\n\n'
        "import logging\n"
        "import os\n\n"
        "from export import _lazy\n"
        "from export import paths\n"
        "from export.excel_fill import (\n"
        "    _aplicar_borda_direita,\n"
        "    _corrigir_bordas_merges,\n"
        "    _customizar_acos_iguatemi,\n"
        "    _customizar_ganges,\n"
        "    _customizar_global_aco,\n"
        "    _customizar_total_tubos,\n"
        "    _customizar_unitubos_prime,\n"
        "    _escrever_condicoes_pos_itens,\n"
        "    _escrever_condicoes_pre_itens,\n"
        "    _escrever_dados_cliente,\n"
        "    _escrever_data,\n"
        "    _escrever_itens,\n"
        "    _escrever_numero_cotacao,\n"
        "    _escrever_totais,\n"
        "    _inserir_logo,\n"
        "    _preparar_area_itens,\n"
        "    _preencher_dados_vendedor,\n"
        ")\n"
        "from export.excel_layout import _scan_layout\n\n"
        "log = logging.getLogger(__name__)\n\n"
        + export_fn
        + "\n",
        encoding="utf-8",
    )

    pdf_body = "".join(sl(1777, 1950))
    pdf_body = pdf_body.replace("LOGO_PATH", "paths.LOGO_PATH")
    pdf_body = pdf_body.replace("_ensure_pdf()", "_lazy._ensure_pdf()")
    pdf_body = pdf_body.replace("pdf = FPDF(", "pdf = _lazy.FPDF(")
    (OUT / "pdf_export.py").write_text(
        "# -*- coding: utf-8 -*-\n"
        '"""Exportação de cotação em PDF (fpdf)."""\n\n'
        "import logging\n"
        "import os\n"
        "from datetime import datetime\n\n"
        "from export import _lazy\n"
        "from export import paths\n\n"
        "log = logging.getLogger(__name__)\n\n"
        + pdf_body
        + "\n",
        encoding="utf-8",
    )

    (OUT / "messaging.py").write_text(
        "# -*- coding: utf-8 -*-\n"
        '"""E-mail (SMTP) e WhatsApp."""\n\n'
        "import logging\n"
        "import os\n"
        "from datetime import datetime\n\n"
        "log = logging.getLogger(__name__)\n\n"
        + "".join(sl(1957, 2010))
        + "\n",
        encoding="utf-8",
    )

    (OUT / "__init__.py").write_text(
        '''# -*- coding: utf-8 -*-
"""Exportação: Excel (.xls), PDF, e-mail e WhatsApp."""

from export.paths import LOGO_PATH, TEMPLATE_PATH
from export.excel_export import exportar_cotacao
from export.pdf_export import converter_para_pdf
from export.messaging import enviar_email, enviar_whatsapp

__all__ = [
    "LOGO_PATH",
    "TEMPLATE_PATH",
    "converter_para_pdf",
    "enviar_email",
    "enviar_whatsapp",
    "exportar_cotacao",
]
''',
        encoding="utf-8",
    )

    print("OK:", OUT)


if __name__ == "__main__":
    main()
