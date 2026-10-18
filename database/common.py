# -*- coding: utf-8 -*-
"""Dependências compartilhadas do pacote database.

O sistema usa SQLite (via ``sqlite_adapter``) no lugar do MySQL. Os nomes
``MySQLError`` / ``mysql_errors`` são mantidos por compatibilidade com o
código existente que os importa daqui.
"""

import logging
from contextlib import contextmanager
from datetime import datetime as _dt

import sqlite_adapter
from sqlite_adapter import Error as MySQLError
from sqlite_adapter import errors as mysql_errors

from db_config import DB_PATH

log = logging.getLogger(__name__)

# Reexportados para o restante do pacote database (compat. com o código antigo).
__all__ = [
    "contextmanager", "_dt", "sqlite_adapter", "MySQLError",
    "mysql_errors", "DB_PATH", "log",
]
