# -*- coding: utf-8 -*-
"""Mixin composto da página Produtos."""

from ui.categorias_produto.build_mixin import CategoriasProdutoBuildMixin
from ui.categorias_produto.crud_mixin import CategoriasProdutoCrudMixin
from ui.categorias_produto.workflow_mixin import CategoriasProdutoWorkflowMixin
from ui.produtos.build_mixin import ProdutosBuildMixin
from ui.produtos.categoria_picker_mixin import ProdutosCategoriaPickerMixin
from ui.produtos.crud_mixin import ProdutosCrudMixin
from ui.produtos.form_mixin import ProdutosFormMixin
from ui.produtos.precos_mixin import ProdutosPrecosMixin
from ui.produtos.workflow_mixin import ProdutosWorkflowMixin


class ProdutosPageMixin(
    ProdutosCategoriaPickerMixin,
    CategoriasProdutoBuildMixin,
    CategoriasProdutoWorkflowMixin,
    CategoriasProdutoCrudMixin,
    ProdutosBuildMixin,
    ProdutosFormMixin,
    ProdutosWorkflowMixin,
    ProdutosPrecosMixin,
    ProdutosCrudMixin,
):
    """Métodos da página de cadastro de produtos."""
