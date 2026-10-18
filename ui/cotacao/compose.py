# -*- coding: utf-8 -*-
"""Mixin composto da página Nova Cotação."""

from ui.cotacao.build_mixin import CotacaoBuildMixin
from ui.cotacao.cnpj_mixin import CotacaoCnpjMixin
from ui.cotacao.items_mixin import CotacaoItemsMixin
from ui.cotacao.persistence_mixin import CotacaoPersistenceMixin
from ui.cotacao.search_mixin import CotacaoSearchMixin
from ui.cotacao.workflow_mixin import CotacaoWorkflowMixin


class CotacaoPageMixin(
    CotacaoBuildMixin,
    CotacaoCnpjMixin,
    CotacaoSearchMixin,
    CotacaoItemsMixin,
    CotacaoWorkflowMixin,
    CotacaoPersistenceMixin,
):
    """Métodos da página de criação / edição de cotações."""
