# -*- coding: utf-8 -*-
"""Pagina de cadastro de representantes (tabela fornecedores)."""

from ui.representantes.actions_mixin import RepresentantesActionsMixin
from ui.representantes.build_mixin import RepresentantesBuildMixin
from ui.representantes.crud_mixin import RepresentantesCrudMixin
from ui.representantes.workflow_mixin import RepresentantesWorkflowMixin


class RepresentantesPageMixin(
    RepresentantesBuildMixin,
    RepresentantesWorkflowMixin,
    RepresentantesCrudMixin,
    RepresentantesActionsMixin,
):
    """CRUD padronizado, alinhado a clientes e cadastro de fornecedores."""
