# -*- coding: utf-8 -*-
"""Mixin composto da página de importação."""

from ui.importacao.build_mixin import ImportacaoBuildMixin
from ui.importacao.dialog_mixin import ImportacaoDialogMixin
from ui.importacao.parsing_mixin import ImportacaoParsingMixin
from ui.importacao.workflow_mixin import ImportacaoWorkflowMixin
from ui.clientes_excel_import_mixin import ClientesExcelImportMixin


class ImportacaoPageMixin(
    ImportacaoBuildMixin,
    ImportacaoParsingMixin,
    ImportacaoDialogMixin,
    ImportacaoWorkflowMixin,
    ClientesExcelImportMixin,
):
    """Métodos da página de importação para cotação."""
