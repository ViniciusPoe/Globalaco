# -*- coding: utf-8 -*-
"""
Migração do banco local MySQL para AWS RDS.

Uso: python tools/migrate_to_rds.py

Lê todos os dados do banco local (192.168.1.20) e insere no RDS da AWS.
As tabelas são criadas automaticamente pelo schema.py do sistema.
"""

import os
import mysql.connector
import sys

# ── Configurações (via variáveis de ambiente) ─────────────────────────────────

LOCAL = {
    "host": os.environ.get("MIGRATE_LOCAL_HOST", "localhost"),
    "port": int(os.environ.get("MIGRATE_LOCAL_PORT", "3306")),
    "user": os.environ.get("MIGRATE_LOCAL_USER", ""),
    "password": os.environ.get("MIGRATE_LOCAL_PASSWORD", ""),
    "database": os.environ.get("MIGRATE_LOCAL_DATABASE", ""),
}

RDS = {
    "host": os.environ.get("MIGRATE_RDS_HOST", ""),
    "port": int(os.environ.get("MIGRATE_RDS_PORT", "3306")),
    "user": os.environ.get("MIGRATE_RDS_USER", ""),
    "password": os.environ.get("MIGRATE_RDS_PASSWORD", ""),
    "database": os.environ.get("MIGRATE_RDS_DATABASE", ""),
}

# Ordem de migração respeita foreign keys (tabelas-pai primeiro)
TABELAS = [
    "produtos",
    "cotacoes",
    "cotacao_itens",
    "cotacao_numero_seq",
    "cotacao_secoes",
    "cotacao_observacoes",
    "nomenclaturas",
    "produto_categorias",
    "fornecedores",
    "vendedores",
    "planilhas_modelo",
    "clientes",
    "cliente_observacoes",
    "cadastro_fornecedores",
    "cadastro_fornecedor_produtos",
    "empresa_descoberta_places",
    "empresa_buscas",
    "empresa_busca_itens",
    "fornecedor_places_descobertas",
    "fornecedor_places_buscas",
    "fornecedor_places_busca_itens",
    "propaganda_modelos",
    "propaganda_envios",
]


_TABELAS_PERMITIDAS = frozenset(TABELAS)


def get_table_columns(cursor, table):
    if table not in _TABELAS_PERMITIDAS:
        raise ValueError(f"Tabela não permitida: {table!r}")
    safe_table = "`" + table.replace("`", "``") + "`"
    cursor.execute(f"SHOW COLUMNS FROM {safe_table}")
    return [row[0] for row in cursor.fetchall()]


def _validar_config(cfg, nome):
    """Valida que as credenciais foram informadas via variável de ambiente."""
    faltando = [k for k in ("host", "user", "password", "database") if not cfg.get(k)]
    if faltando:
        print(f"ERRO: Configure as variáveis de ambiente para {nome}.")
        print(f"  Faltando: {', '.join(f'MIGRATE_{nome}_{k.upper()}' for k in faltando)}")
        sys.exit(1)


def migrate():
    _validar_config(LOCAL, "LOCAL")
    _validar_config(RDS, "RDS")
    print("Conectando ao banco LOCAL...")
    local_conn = mysql.connector.connect(**LOCAL)
    local_cur = local_conn.cursor()

    print("Conectando ao banco RDS (AWS)...")
    rds_conn = mysql.connector.connect(**RDS)
    rds_cur = rds_conn.cursor()

    # Descobre quais tabelas existem no banco local
    local_cur.execute("SHOW TABLES")
    local_tables = {row[0] for row in local_cur.fetchall()}

    # Desabilita checagem de FK no RDS para inserir em qualquer ordem
    rds_cur.execute("SET FOREIGN_KEY_CHECKS = 0")

    for tabela in TABELAS:
        if tabela not in local_tables:
            print(f"  [{tabela}] não existe no banco local — pulando.")
            continue

        # Verifica se a tabela existe no RDS (o schema.py já deve ter criado)
        rds_cur.execute("SHOW TABLES LIKE %s", (tabela,))
        if not rds_cur.fetchone():
            print(f"  [{tabela}] não existe no RDS — pulando (rode o app uma vez para criar as tabelas).")
            continue

        # Pega colunas do banco local
        local_cols = get_table_columns(local_cur, tabela)
        # Pega colunas do RDS
        rds_cols = get_table_columns(rds_cur, tabela)
        # Usa apenas colunas que existem em ambos
        cols = [c for c in local_cols if c in rds_cols]

        if not cols:
            print(f"  [{tabela}] sem colunas em comum — pulando.")
            continue

        cols_str = ", ".join(f"`{c}`" for c in cols)
        placeholders = ", ".join(["%s"] * len(cols))

        # Lê dados do local
        local_cur.execute(f"SELECT {cols_str} FROM `{tabela}`")
        rows = local_cur.fetchall()

        if not rows:
            print(f"  [{tabela}] 0 registros — pulando.")
            continue

        # Limpa tabela no RDS antes de inserir (evita duplicatas)
        rds_cur.execute(f"DELETE FROM `{tabela}`")

        # Insere em lotes
        batch_size = 500
        insert_sql = f"INSERT INTO `{tabela}` ({cols_str}) VALUES ({placeholders})"
        total = len(rows)

        for i in range(0, total, batch_size):
            batch = rows[i:i + batch_size]
            rds_cur.executemany(insert_sql, batch)

        rds_conn.commit()
        print(f"  [{tabela}] {total} registros migrados.")

    # Reabilita FK checks
    rds_cur.execute("SET FOREIGN_KEY_CHECKS = 1")
    rds_conn.commit()

    local_cur.close()
    local_conn.close()
    rds_cur.close()
    rds_conn.close()

    print("\nMigração concluída com sucesso!")
    print("\nPróximo passo: atualize o .env para apontar para o RDS:")
    print(f"  GLOBALACO_DB_HOST={RDS['host']}")
    print(f"  GLOBALACO_DB_USER={RDS['user']}")
    print("  GLOBALACO_DB_PASSWORD=****")
    print(f"  GLOBALACO_DB_NAME={RDS['database']}")


if __name__ == "__main__":
    try:
        migrate()
    except mysql.connector.Error as e:
        print(f"\nERRO MySQL: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nCancelado.")
        sys.exit(1)
