# -*- coding: utf-8 -*-
"""Núcleo da classe Database."""

import threading

import sqlite_adapter

from database.common import DB_PATH, MySQLError, contextmanager, log
from database.clientes_repo import DatabaseClientesRepoMixin
from database.lembretes_repo import DatabaseLembretesRepoMixin
from database.cotacoes_repo import DatabaseCotacoesRepoMixin
from database.fornecedor_places_repo import DatabaseFornecedorPlacesRepoMixin
from database.fornecedores_repo import DatabaseFornecedoresRepoMixin
from database.planilhas_repo import DatabasePlanilhasRepoMixin
from database.propaganda_repo import DatabasePropagandaRepoMixin
from database.produto_categorias_repo import DatabaseProdutoCategoriasRepoMixin
from database.produtos_repo import DatabaseProdutosRepoMixin
from database.relatorios_repo import DatabaseRelatoriosRepoMixin
from database.schema import DatabaseSchemaMixin
from database.transportadoras_repo import DatabaseTransportadorasRepoMixin
from database.vendedores_repo import DatabaseVendedoresRepoMixin


class Database(
    DatabaseSchemaMixin,
    DatabaseProdutosRepoMixin,
    DatabaseProdutoCategoriasRepoMixin,
    DatabaseFornecedoresRepoMixin,
    DatabaseFornecedorPlacesRepoMixin,
    DatabaseCotacoesRepoMixin,
    DatabaseRelatoriosRepoMixin,
    DatabaseVendedoresRepoMixin,
    DatabasePlanilhasRepoMixin,
    DatabaseClientesRepoMixin,
    DatabasePropagandaRepoMixin,
    DatabaseTransportadorasRepoMixin,
    DatabaseLembretesRepoMixin,
):
    # Conexão SQLite única compartilhada, serializada por um lock reentrante.
    # SQLite (arquivo local) não precisa de pool; um único handle basta e evita
    # problemas de escrita concorrente. O lock protege o acesso entre threads
    # (ex.: verificador de lembretes em background).
    _conn = None
    _lock = threading.RLock()

    def __init__(self):
        if Database._conn is None:
            Database._conn = sqlite_adapter.connect(DB_PATH)
        self._ensure_schema()

    def _get_conn(self):
        """Adquire o lock e devolve a conexão compartilhada.

        O lock é liberado em ``_return_conn`` (chamado no finally de cada
        helper), preservando a estrutura de checkout/checkin do código antigo.
        """
        Database._lock.acquire()
        return Database._conn

    def _return_conn(self, conn):
        """Libera o lock da conexão compartilhada."""
        Database._lock.release()

    @contextmanager
    def _cursor(self, dictionary=False, commit=False):
        conn = self._get_conn()
        cursor = conn.cursor(dictionary=dictionary)
        try:
            yield cursor
            if commit:
                conn.commit()
        except Exception:
            if commit:
                try:
                    conn.rollback()
                except MySQLError:
                    log.debug("Rollback após erro no cursor", exc_info=True)
            raise
        finally:
            try:
                cursor.close()
            except Exception:
                log.debug("Falha ao fechar cursor", exc_info=True)
            self._return_conn(conn)

    # ── Helpers genéricos para repos ─────────────────────────────────────

    def _fetch_all(self, sql, params=None, dictionary=True):
        """Executa SELECT e retorna lista de dicts (ou tuplas)."""
        conn = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(sql, params or ())
            if dictionary:
                cols = [d[0] for d in cur.description]
                result = [dict(zip(cols, row)) for row in cur.fetchall()]
            else:
                result = cur.fetchall()
            cur.close()
            return result
        finally:
            self._return_conn(conn)

    def _fetch_one(self, sql, params=None, dictionary=True):
        """Executa SELECT e retorna um dict (ou tupla), ou None."""
        conn = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(sql, params or ())
            row = cur.fetchone()
            if dictionary and row is not None:
                cols = [d[0] for d in cur.description]
                result = dict(zip(cols, row))
            else:
                result = row
            cur.close()
            return result
        finally:
            self._return_conn(conn)

    def _execute(self, sql, params=None):
        """Executa INSERT/UPDATE/DELETE com commit. Retorna lastrowid."""
        with self._cursor(commit=True) as cur:
            cur.execute(sql, params or ())
            return cur.lastrowid

    def _fetch_column(self, sql, params=None):
        """Executa SELECT e retorna lista com o valor da primeira coluna."""
        conn = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(sql, params or ())
            result = [row[0] for row in cur.fetchall()]
            cur.close()
            return result
        finally:
            self._return_conn(conn)

    _DISTINCT_ALLOWED_COLUMNS = frozenset({
        "vendedor", "planilha", "razao_social",
    })
    _DISTINCT_ALLOWED_TABLES = frozenset({
        "cotacoes",
    })

    def _distinct_values(self, column, table="cotacoes"):
        """Retorna valores distintos não-vazios de uma coluna, ordenados."""
        if column not in self._DISTINCT_ALLOWED_COLUMNS:
            raise ValueError(f"Coluna não permitida: {column}")
        if table not in self._DISTINCT_ALLOWED_TABLES:
            raise ValueError(f"Tabela não permitida: {table}")
        return self._fetch_column(
            f"SELECT DISTINCT `{column}` FROM `{table}` "
            f"WHERE `{column}` IS NOT NULL AND `{column}` != '' "
            f"ORDER BY `{column}`"
        )
