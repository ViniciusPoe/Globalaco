# -*- coding: utf-8 -*-
"""Mixins da aba Categorias de produto (compostos em ProdutosPageMixin)."""

from ui.categorias_produto.build_mixin import CategoriasProdutoBuildMixin
from ui.categorias_produto.crud_mixin import CategoriasProdutoCrudMixin
from ui.categorias_produto.workflow_mixin import CategoriasProdutoWorkflowMixin

__all__ = [
    "CategoriasProdutoBuildMixin",
    "CategoriasProdutoCrudMixin",
    "CategoriasProdutoWorkflowMixin",
]
