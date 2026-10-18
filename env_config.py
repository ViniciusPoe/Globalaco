# -*- coding: utf-8 -*-
"""Carrega o arquivo .env da raiz do projeto ou do diretório do executável."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - dependência opcional em runtime
    load_dotenv = None

log = logging.getLogger(__name__)


def project_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


def load_project_dotenv() -> None:
    """Carrega variáveis do .env sem sobrescrever o ambiente atual."""
    if load_dotenv is None:
        log.debug("python-dotenv não está instalado; seguindo sem carregar .env.")
        return
    load_dotenv(project_base_dir() / ".env")
