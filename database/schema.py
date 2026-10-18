# -*- coding: utf-8 -*-
"""Schema do banco (SQLite).

O schema completo é definido em ``schema_sqlite.sql`` (gerado a partir do banco
real durante a migração MySQL -> SQLite). O ``.db`` distribuído já vem populado
e na versão atual, portanto ``_create_tables`` só roda em um banco novo/vazio, e
``_migrate`` é um no-op (as migrações históricas do MySQL não se aplicam).
"""

from env_config import project_base_dir

from database.common import log

# Incremente ao alterar o schema para forçar re-execução em bancos antigos.
_SCHEMA_VERSION = 13


class DatabaseSchemaMixin:

    def _ensure_schema(self):
        """Executa _create_tables + _migrate apenas se a versão mudou."""
        conn = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(
                "CREATE TABLE IF NOT EXISTS _schema_version ("
                "  id INTEGER PRIMARY KEY, version INTEGER NOT NULL"
                ")"
            )
            cur.execute("SELECT version FROM _schema_version WHERE id=1")
            row = cur.fetchone()
            if row and row[0] >= _SCHEMA_VERSION:
                log.debug("Schema já na versão %s — pulando.", row[0])
                return
            conn.commit()
        finally:
            self._return_conn(conn)

        self._create_tables()
        self._migrate()

        conn = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(
                "REPLACE INTO _schema_version (id, version) VALUES (1, %s)",
                (_SCHEMA_VERSION,),
            )
            conn.commit()
            log.info("Schema atualizado para versão %s.", _SCHEMA_VERSION)
        finally:
            self._return_conn(conn)

    def _create_tables(self):
        """Cria o schema a partir de ``schema_sqlite.sql`` (banco novo/vazio).

        O banco distribuído já vem estruturado e populado, então normalmente
        este método é ignorado (versão já atual em ``_ensure_schema``).
        """
        schema_file = project_base_dir() / "schema_sqlite.sql"
        if not schema_file.exists():
            log.warning(
                "schema_sqlite.sql não encontrado (%s); banco vazio não "
                "será estruturado.", schema_file,
            )
            return
        ddl = schema_file.read_text(encoding="utf-8")
        conn = self._get_conn()
        try:
            conn.executescript(ddl)
            conn.commit()
        finally:
            self._return_conn(conn)

    def _migrate(self):
        """No-op no SQLite (schema completo vem de schema_sqlite.sql)."""
        return

    def _ensure_transportadora_cidades_unique(self, cursor):
        """No-op no SQLite (constraint já definida no schema)."""
        return

    def _ensure_indexes(self, cursor):
        """No-op no SQLite (índices já definidos no schema)."""
        return
