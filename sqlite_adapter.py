# -*- coding: utf-8 -*-
"""Adaptador que faz o ``sqlite3`` (biblioteca padrão) se comportar como o
``mysql.connector`` usado no restante do sistema.

Objetivo: permitir que o Global Aço rode com um banco **SQLite local** (um
arquivo único, sincronizável via Drive) sem reescrever os repositórios.

O adaptador:
- Traduz placeholders estilo ``%s`` (pyformat do mysql.connector) para ``?``.
- Suporta cursores "dictionary" (linhas como dict), como o mysql.connector.
- Registra a função SQL ``unaccent(x)`` (minúsculas + sem acento) para buscas
  case/acento-insensitive, e liga a checagem de chaves estrangeiras.

Observação: o código do projeto não usa ``%`` literais nem parâmetros nomeados
em SQL, então a tradução ``%s`` -> ``?`` é uma substituição simples e segura.
"""

import sqlite3
import unicodedata

# Nome mantido por compatibilidade com "from ... import Error as MySQLError".
Error = sqlite3.Error
IntegrityError = sqlite3.IntegrityError
OperationalError = sqlite3.OperationalError


class errors:  # noqa: N801 - imita o namespace mysql.connector.errors
    """Espelha ``mysql.connector.errors`` para os ``except`` existentes."""

    IntegrityError = sqlite3.IntegrityError
    OperationalError = sqlite3.OperationalError
    DatabaseError = sqlite3.DatabaseError


def _unaccent_lower(text):
    """Remove acentos e passa para minúsculas (usada como função SQL)."""
    if text is None:
        return None
    nfkd = unicodedata.normalize("NFD", str(text))
    return "".join(c for c in nfkd if unicodedata.category(c) != "Mn").lower()


def _translate(sql):
    """Converte placeholders ``%s`` (mysql.connector) para ``?`` (sqlite3)."""
    return sql.replace("%s", "?")


class _Cursor:
    """Cursor com a interface usada pelo projeto (execute/fetch*/lastrowid)."""

    def __init__(self, sqlite_cursor, dictionary=False):
        self._cur = sqlite_cursor
        self._dictionary = dictionary

    def execute(self, sql, params=None):
        self._cur.execute(_translate(sql), tuple(params) if params else ())
        return self

    def executemany(self, sql, seq_params):
        self._cur.executemany(_translate(sql), [tuple(p) for p in seq_params])
        return self

    def _to_dict(self, row):
        cols = [d[0] for d in self._cur.description]
        return dict(zip(cols, row))

    def fetchone(self):
        row = self._cur.fetchone()
        if row is None:
            return None
        return self._to_dict(row) if self._dictionary else row

    def fetchall(self):
        rows = self._cur.fetchall()
        if self._dictionary:
            return [self._to_dict(r) for r in rows]
        return rows

    def fetchmany(self, size=1):
        rows = self._cur.fetchmany(size)
        if self._dictionary:
            return [self._to_dict(r) for r in rows]
        return rows

    @property
    def description(self):
        return self._cur.description

    @property
    def lastrowid(self):
        return self._cur.lastrowid

    @property
    def rowcount(self):
        return self._cur.rowcount

    def close(self):
        try:
            self._cur.close()
        except sqlite3.Error:
            pass

    def __iter__(self):
        for row in self._cur:
            yield self._to_dict(row) if self._dictionary else row


class _Connection:
    """Conexão que imita a interface do mysql.connector usada no projeto."""

    def __init__(self, path):
        # check_same_thread=False: a conexão é compartilhada entre threads
        # (ex.: verificador de lembretes em background) e serializada por um
        # lock na camada Database.
        self._conn = sqlite3.connect(path, check_same_thread=False, timeout=30)
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.create_function(
            "unaccent", 1, _unaccent_lower, deterministic=True
        )
        self._closed = False

    def cursor(self, dictionary=False):
        return _Cursor(self._conn.cursor(), dictionary=dictionary)

    def executescript(self, script):
        """Executa um script SQL com múltiplas instruções (usado no setup)."""
        self._conn.executescript(script)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._closed = True
        self._conn.close()

    def is_connected(self):
        return not self._closed


def connect(path):
    """Abre (ou cria) o banco SQLite no caminho informado."""
    return _Connection(path)
