# -*- coding: utf-8 -*-
"""Página de cadastro de clientes."""

from ui.clientes.actions_mixin import ClientesActionsMixin
from ui.clientes.build_mixin import ClientesBuildMixin
from ui.clientes.busca_mixin import ClientesBuscaMixin
from ui.clientes.crud_mixin import ClientesCrudMixin
from ui.clientes.propaganda_mixin import ClientesPropagandaMixin
from ui.clientes.workflow_mixin import ClientesWorkflowMixin
class ClientesPageMixin(
    ClientesBuildMixin,
    ClientesBuscaMixin,
    ClientesPropagandaMixin,
    ClientesWorkflowMixin,
    ClientesCrudMixin,
    ClientesActionsMixin,
):
    """Cadastro de clientes no mesmo fluxo CRUD da tela de produtos."""
