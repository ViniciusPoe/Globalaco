# -*- coding: utf-8 -*-
"""Mixin composta da pagina de transportadoras."""

from ui.transportadoras.actions_mixin import TransportadorasActionsMixin
from ui.transportadoras.build_mixin import TransportadorasBuildMixin
from ui.transportadoras.cities_dialog_mixin import TransportadorasCitiesDialogMixin
from ui.transportadoras.crud_mixin import TransportadorasCrudMixin
from ui.transportadoras.workflow_mixin import TransportadorasWorkflowMixin


class TransportadorasPageMixin(
    TransportadorasCitiesDialogMixin,
    TransportadorasBuildMixin,
    TransportadorasWorkflowMixin,
    TransportadorasCrudMixin,
    TransportadorasActionsMixin,
):
    """Pagina de cadastro de transportadoras."""
