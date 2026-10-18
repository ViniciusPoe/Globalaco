# -*- coding: utf-8 -*-
"""Caminhos de templates e assets para exportação."""

import os

_PKG_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(_PKG_DIR)
from config import ASSETS_DIR, TEMPLATES_DIR
TEMPLATE_PATH = os.path.join(TEMPLATES_DIR, "MODELO DE COTAÇÃO - GLOBAL AÇOS.xls")
LOGO_PATH = os.path.join(ASSETS_DIR, "logo_global_aco.jpg")
