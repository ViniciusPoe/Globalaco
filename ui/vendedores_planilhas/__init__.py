# -*- coding: utf-8 -*-
"""Página de cadastro de vendedores e modelos de planilha."""

from ui.vendedores_planilhas.build_mixin import VendedoresPlanilhasBuildMixin
from ui.vendedores_planilhas.crud_mixin import VendedoresPlanilhasCrudMixin
from ui.vendedores_planilhas.workflow_mixin import VendedoresPlanilhasWorkflowMixin


class VendedoresPlanilhasPageMixin(
    VendedoresPlanilhasBuildMixin,
    VendedoresPlanilhasWorkflowMixin,
    VendedoresPlanilhasCrudMixin,
):
    """Vendedores e planilhas com o mesmo CRUD visual das demais telas."""
