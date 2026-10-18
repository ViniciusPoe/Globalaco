# -*- coding: utf-8 -*-
"""Mixin composto da pagina de cadastro de fornecedores."""

from ui.cadastro_fornecedores.actions_mixin import CadastroFornecedoresActionsMixin
from ui.cadastro_fornecedores.build_mixin import CadastroFornecedoresBuildMixin
from ui.cadastro_fornecedores.crud_mixin import CadastroFornecedoresCrudMixin
from ui.cadastro_fornecedores.places_busca_mixin import (
    CadastroFornecedoresPlacesBuscaMixin,
)
from ui.cadastro_fornecedores.products_dialog_mixin import (
    CadastroFornecedoresProductsDialogMixin,
)
from ui.cadastro_fornecedores.workflow_mixin import CadastroFornecedoresWorkflowMixin


class CadastroFornecedoresPageMixin(
    CadastroFornecedoresBuildMixin,
    CadastroFornecedoresPlacesBuscaMixin,
    CadastroFornecedoresWorkflowMixin,
    CadastroFornecedoresCrudMixin,
    CadastroFornecedoresProductsDialogMixin,
    CadastroFornecedoresActionsMixin,
):
    """Pagina de cadastro de fornecedores com produtos vinculados."""
