# -*- coding: utf-8 -*-
"""Mixin composto da página Relatórios."""

from ui.relatorios.build_mixin import RelatoriosBuildMixin
from ui.relatorios.charts_mixin import RelatoriosChartsMixin
from ui.relatorios.export_mixin import RelatoriosExportMixin
from ui.relatorios.filters_mixin import RelatoriosFiltersMixin
from ui.relatorios.generate_mixin import RelatoriosGenerateMixin
from ui.relatorios.resumo_mixin import RelatoriosResumoMixin


class RelatoriosPageMixin(
    RelatoriosBuildMixin,
    RelatoriosFiltersMixin,
    RelatoriosResumoMixin,
    RelatoriosChartsMixin,
    RelatoriosGenerateMixin,
    RelatoriosExportMixin,
):
    """Página de relatórios com gráficos e exportação."""
