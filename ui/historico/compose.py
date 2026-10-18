# -*- coding: utf-8 -*-
"""Mixin composto da página de histórico."""

from ui.historico.actions_mixin import HistoricoActionsMixin
from ui.historico.build_mixin import HistoricoBuildMixin
from ui.historico.details_mixin import HistoricoDetailsMixin


class HistoricoPageMixin(
    HistoricoBuildMixin,
    HistoricoActionsMixin,
    HistoricoDetailsMixin,
):
    """Métodos da página de histórico de cotações."""
