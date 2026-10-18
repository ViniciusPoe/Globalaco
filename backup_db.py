# -*- coding: utf-8 -*-
"""Backup completo do banco Global Aço para um arquivo .sql portátil.

Uso:
    python backup_db.py

- Lê as credenciais do .env (mesma config do sistema; senha nunca é digitada
  nem exibida).
- Gera um arquivo backup_globalaco_AAAAMMDD_HHMMSS.sql na raiz do projeto,
  com CREATE TABLE + INSERTs de todas as tabelas.
- O arquivo resultante pode ser restaurado em qualquer MySQL:
      mysql -h HOST -u USER -p NOME_DO_BANCO < backup_globalaco_....sql
"""

import datetime
import sys

import mysql.connector

from db_config import DB_CONFIG


def _quote(value):
    """Formata um valor Python como literal SQL."""
    if value is None:
        return "NULL"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, (bytes, bytearray)):
        return "0x" + value.hex()
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
        return "'" + str(value) + "'"
    # str e demais tipos: escapa aspas e barras invertidas
    text = str(value).replace("\\", "\\\\").replace("'", "\\'")
    return "'" + text + "'"


def main():
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = f"backup_globalaco_{stamp}.sql"

    print(f"Conectando em {DB_CONFIG['host']}:{DB_CONFIG['port']} ...")
    conn = mysql.connector.connect(connect_timeout=15, **DB_CONFIG)
    cur = conn.cursor()

    cur.execute("SHOW TABLES")
    tables = [row[0] for row in cur.fetchall()]
    print(f"{len(tables)} tabela(s) encontrada(s): {', '.join(tables)}")

    total_rows = 0
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("SET FOREIGN_KEY_CHECKS=0;\n")
        f.write("SET NAMES utf8mb4;\n\n")

        for table in tables:
            print(f"  -> exportando {table} ...", end="", flush=True)
            # Estrutura
            cur.execute(f"SHOW CREATE TABLE `{table}`")
            create_sql = cur.fetchone()[1]
            f.write(f"DROP TABLE IF EXISTS `{table}`;\n")
            f.write(create_sql + ";\n\n")

            # Dados
            cur.execute(f"SELECT * FROM `{table}`")
            rows = cur.fetchall()
            if rows:
                cols = [d[0] for d in cur.description]
                col_list = ", ".join(f"`{c}`" for c in cols)
                for row in rows:
                    values = ", ".join(_quote(v) for v in row)
                    f.write(f"INSERT INTO `{table}` ({col_list}) VALUES ({values});\n")
                f.write("\n")
            total_rows += len(rows)
            print(f" {len(rows)} linha(s)")

        f.write("SET FOREIGN_KEY_CHECKS=1;\n")

    cur.close()
    conn.close()
    print(f"\nOK! Backup salvo em: {out_path}")
    print(f"Total: {len(tables)} tabela(s), {total_rows} linha(s).")


if __name__ == "__main__":
    try:
        main()
    except mysql.connector.Error as e:
        print(f"\nERRO ao conectar/exportar: {e}", file=sys.stderr)
        print("Se a conta AWS ainda estiver encerrada, o banco fica inacessivel "
              "(timeout). Reative a conta antes de rodar este backup.", file=sys.stderr)
        sys.exit(1)
