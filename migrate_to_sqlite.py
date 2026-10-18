# -*- coding: utf-8 -*-
"""Converte o banco MySQL/RDS para um arquivo SQLite local (globalaco.db).

Uso (com o RDS online e o .env preenchido com as credenciais MySQL):

    python migrate_to_sqlite.py

O script:
1. Lê o schema real de cada tabela no MySQL (SHOW CREATE TABLE) e traduz para
   DDL SQLite (tipos, AUTO_INCREMENT, índices, chaves estrangeiras).
2. Copia todos os dados via parâmetros (sem problemas de escaping).
3. Gera:
   - ``globalaco.db``   -> banco SQLite pronto para uso pelo app;
   - ``schema_sqlite.sql`` -> DDL do schema (usado pelo app em banco vazio).
4. Roda integrity_check e foreign_key_check e imprime o resultado.

Se ``globalaco.db`` já existir, é movido para ``globalaco.db.bak``.
"""

import datetime
import decimal
import json
import os
import re
import sqlite3
import sys

import mysql.connector

from db_config import mysql_config_from_env

OUT_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "globalaco.db")
OUT_SCHEMA = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "schema_sqlite.sql"
)

_INT_TYPES = {"int", "tinyint", "smallint", "mediumint", "bigint", "bit", "year"}
_REAL_TYPES = {"double", "float", "decimal", "numeric", "real", "dec"}
_BLOB_TYPES = {"blob", "tinyblob", "mediumblob", "longblob", "binary", "varbinary"}


# ── Tradução de DDL ──────────────────────────────────────────────────────────

def _split_defs(body):
    """Divide o corpo do CREATE TABLE em definições no nível superior (vírgulas
    fora de parênteses)."""
    parts, depth, cur = [], 0, ""
    for ch in body:
        if ch == "(":
            depth += 1
            cur += ch
        elif ch == ")":
            depth -= 1
            cur += ch
        elif ch == "," and depth == 0:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return parts


def _strip_prefix_len(cols):
    """Remove comprimentos de prefixo de índice: `col`(191) -> `col`."""
    return re.sub(r"\(\d+\)", "", cols)


def _translate_column(defn):
    """Traduz uma definição de coluna MySQL para SQLite.

    Retorna (col_sql, is_autoincrement, nome_coluna).
    """
    m = re.match(r"`([^`]+)`\s+(.*)", defn, re.S)
    colname, rest = m.group(1), m.group(2)
    is_ai = bool(re.search(r"\bAUTO_INCREMENT\b", rest, re.I))

    # Remove cláusulas específicas do MySQL.
    rest = re.sub(r"\s+COLLATE\s+\w+", "", rest, flags=re.I)
    rest = re.sub(r"\s+CHARACTER SET\s+\w+", "", rest, flags=re.I)
    rest = re.sub(r"\s+COMMENT\s+'(?:[^'\\]|\\.)*'", "", rest, flags=re.I)
    rest = re.sub(
        r"\s+ON UPDATE CURRENT_TIMESTAMP(?:\(\d+\))?", "", rest, flags=re.I
    )
    rest = re.sub(r"\s+AUTO_INCREMENT\b", "", rest, flags=re.I)
    rest = re.sub(r"\bunsigned\b", "", rest, flags=re.I)

    tokens = rest.split(None, 1)
    type_token = tokens[0]
    remainder = tokens[1].strip() if len(tokens) > 1 else ""

    base = re.match(r"(\w+)", type_token).group(1).lower()
    if base in _INT_TYPES:
        sqlite_type = "INTEGER"
    elif base in _REAL_TYPES:
        sqlite_type = "REAL"
    elif base in _BLOB_TYPES:
        sqlite_type = "BLOB"
    else:  # varchar, char, text, enum, set, json, date, datetime, timestamp...
        sqlite_type = "TEXT"

    # Defaults temporais: usa horário local (consistente com date('now',
    # 'localtime') usado nas queries e com o formato de string do app).
    remainder = re.sub(
        r"DEFAULT\s+CURRENT_TIMESTAMP(?:\(\d+\))?",
        "DEFAULT (datetime('now','localtime'))",
        remainder,
        flags=re.I,
    )

    if is_ai:
        return f"`{colname}` INTEGER PRIMARY KEY AUTOINCREMENT", True, colname

    col_sql = f"`{colname}` {sqlite_type}"
    if remainder:
        col_sql += " " + remainder
    return col_sql, False, colname


def _parse_key(defn):
    """Extrai (nome, colunas) de uma linha KEY/UNIQUE KEY."""
    m = re.search(r"KEY\s+`([^`]+)`\s*\((.*)\)\s*$", defn, re.I | re.S)
    return m.group(1), _strip_prefix_len(m.group(2))


def mysql_ddl_to_sqlite(create_sql, table):
    """Converte o SHOW CREATE TABLE do MySQL em (create_stmt, [index_stmts])."""
    create_sql = re.sub(r"/\*.*?\*/", "", create_sql, flags=re.S)
    i1 = create_sql.index("(")
    i2 = create_sql.rindex(")")
    body = create_sql[i1 + 1:i2]

    col_lines, fk_lines, index_stmts = [], [], []
    pk_line = None
    autoinc_col = None

    for d in _split_defs(body):
        du = d.upper()
        if du.startswith("PRIMARY KEY"):
            pk_line = d
        elif du.startswith("UNIQUE KEY") or du.startswith("UNIQUE INDEX"):
            name, cols = _parse_key(d)
            index_stmts.append(
                f"CREATE UNIQUE INDEX IF NOT EXISTS `{table}_{name}` "
                f"ON `{table}` ({cols});"
            )
        elif du.startswith("KEY") or du.startswith("INDEX"):
            name, cols = _parse_key(d)
            index_stmts.append(
                f"CREATE INDEX IF NOT EXISTS `{table}_{name}` "
                f"ON `{table}` ({cols});"
            )
        elif du.startswith("CONSTRAINT") or du.startswith("FOREIGN KEY"):
            fk_lines.append(d)
        else:
            col_sql, is_ai, colname = _translate_column(d)
            if is_ai:
                autoinc_col = colname
            col_lines.append(col_sql)

    table_constraints = []
    if pk_line:
        cols_raw = re.search(r"PRIMARY KEY\s*\((.*)\)", pk_line, re.I).group(1)
        pk_cols = [
            c.strip().strip("`")
            for c in _strip_prefix_len(cols_raw).split(",")
        ]
        # Se a PK é a coluna AUTO_INCREMENT única, já foi embutida na coluna.
        if not (autoinc_col and pk_cols == [autoinc_col]):
            table_constraints.append(
                f"PRIMARY KEY ({_strip_prefix_len(cols_raw)})"
            )
    table_constraints += fk_lines

    all_defs = col_lines + table_constraints
    create_stmt = (
        f"CREATE TABLE IF NOT EXISTS `{table}` (\n  "
        + ",\n  ".join(all_defs)
        + "\n);"
    )
    return create_stmt, index_stmts


# ── Cópia de dados ───────────────────────────────────────────────────────────

def _coerce(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, decimal.Decimal):
        return float(v)
    if isinstance(v, datetime.datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, datetime.date):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, datetime.time):
        return v.strftime("%H:%M:%S")
    if isinstance(v, datetime.timedelta):
        return str(v)
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, (bytes, bytearray)):
        try:
            return bytes(v).decode("utf-8")
        except UnicodeDecodeError:
            return bytes(v)
    return v


def main():
    cfg = mysql_config_from_env()
    if cfg is None:
        print(
            "ERRO: credenciais MySQL não encontradas no .env "
            "(GLOBALACO_DB_HOST/PORT/USER/PASSWORD/NAME).",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"Conectando no MySQL {cfg['host']}:{cfg['port']} ...")
    myconn = mysql.connector.connect(connect_timeout=15, **cfg)
    mycur = myconn.cursor()

    if os.path.exists(OUT_DB):
        bak = OUT_DB + ".bak"
        print(f"{OUT_DB} já existe -> movendo para {bak}")
        if os.path.exists(bak):
            os.remove(bak)
        os.rename(OUT_DB, bak)

    sconn = sqlite3.connect(OUT_DB)
    sconn.execute("PRAGMA foreign_keys=OFF")

    mycur.execute("SHOW TABLES")
    tables = [r[0] for r in mycur.fetchall()]
    print(f"{len(tables)} tabela(s): {', '.join(tables)}\n")

    all_schema = ["PRAGMA foreign_keys=OFF;\n"]
    total_rows = 0

    for table in tables:
        mycur.execute(f"SHOW CREATE TABLE `{table}`")
        create_sql = mycur.fetchone()[1]
        create_stmt, index_stmts = mysql_ddl_to_sqlite(create_sql, table)

        sconn.execute(create_stmt)
        for stmt in index_stmts:
            sconn.execute(stmt)

        all_schema.append(create_stmt)
        all_schema.extend(index_stmts)
        all_schema.append("")

        mycur.execute(f"SELECT * FROM `{table}`")
        rows = mycur.fetchall()
        if rows:
            cols = [d[0] for d in mycur.description]
            collist = ", ".join(f"`{c}`" for c in cols)
            placeholders = ", ".join("?" * len(cols))
            insert = (
                f"INSERT INTO `{table}` ({collist}) VALUES ({placeholders})"
            )
            sconn.executemany(
                insert, [tuple(_coerce(v) for v in row) for row in rows]
            )
        total_rows += len(rows)
        print(f"  {table:<32} {len(rows):>6} linha(s)")

    sconn.commit()

    # Validação.
    print("\nValidando...")
    integ = sconn.execute("PRAGMA integrity_check").fetchone()[0]
    print(f"  integrity_check: {integ}")
    sconn.execute("PRAGMA foreign_keys=ON")
    fk_problems = sconn.execute("PRAGMA foreign_key_check").fetchall()
    print(f"  foreign_key_check: {len(fk_problems)} problema(s)")
    if fk_problems:
        for p in fk_problems[:10]:
            print(f"    {p}")

    with open(OUT_SCHEMA, "w", encoding="utf-8") as f:
        f.write("\n".join(all_schema))

    sconn.close()
    mycur.close()
    myconn.close()

    print(f"\nOK! {len(tables)} tabela(s), {total_rows} linha(s).")
    print(f"  Banco:  {OUT_DB}")
    print(f"  Schema: {OUT_SCHEMA}")


if __name__ == "__main__":
    try:
        main()
    except mysql.connector.Error as e:
        print(f"\nERRO MySQL: {e}", file=sys.stderr)
        print(
            "O RDS precisa estar online para a conversão. "
            "Verifique o status da instância.",
            file=sys.stderr,
        )
        sys.exit(1)
