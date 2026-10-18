# -*- coding: utf-8 -*-
"""Repositório de cotações, itens e observações."""

from config import COND_PAGAMENTO_DEFAULT, FRETE_DEFAULT, PRAZO_ENTREGA_DEFAULT
from database.common import MySQLError, _dt, log, mysql_errors


class DatabaseCotacoesRepoMixin:
    @staticmethod
    def _prefixo_numero_cotacao_dia(when=None):
        t = when or _dt.now()
        return f"{t.month:02d}{t.day:02d}"

    def proximo_numero_cotacao(self):
        prefix = self._prefixo_numero_cotacao_dia()
        with self._cursor() as cur:
            cur.execute("SELECT last_seq FROM cotacao_numero_seq WHERE prefix=%s", (prefix,))
            row = cur.fetchone()
            if row:
                seq = int(row[0]) + 1
            else:
                cur.execute(
                    """
                    SELECT COALESCE(
                        MAX(CAST(substr(numero, 8) AS INTEGER)),
                        0
                    ) FROM cotacoes
                    WHERE numero LIKE %s
                    """,
                    (f"{prefix} - %",),
                )
                (mx,) = cur.fetchone()
                seq = int(mx or 0) + 1
        return f"{prefix} - {seq:03d}"

    def _reservar_numero_cotacao(self):
        prefix = self._prefixo_numero_cotacao_dia()
        for _ in range(12):
            conn = self._get_conn()
            cur = conn.cursor()
            try:
                # A conexão SQLite é serializada por lock (core), então o
                # SELECT + UPDATE já é atômico entre threads (sem FOR UPDATE).
                cur.execute("SELECT last_seq FROM cotacao_numero_seq WHERE prefix=%s", (prefix,))
                row = cur.fetchone()
                if row:
                    next_seq = int(row[0]) + 1
                    cur.execute("UPDATE cotacao_numero_seq SET last_seq=%s WHERE prefix=%s", (next_seq, prefix))
                else:
                    cur.execute(
                        """
                        SELECT COALESCE(
                            MAX(CAST(substr(numero, 8) AS INTEGER)),
                            0
                        ) FROM cotacoes
                        WHERE numero LIKE %s
                        """,
                        (f"{prefix} - %",),
                    )
                    (mx,) = cur.fetchone()
                    next_seq = int(mx or 0) + 1
                    try:
                        cur.execute(
                            "INSERT INTO cotacao_numero_seq (prefix, last_seq) VALUES (%s, %s)",
                            (prefix, next_seq),
                        )
                    except mysql_errors.IntegrityError:
                        conn.rollback()
                        continue
                conn.commit()
                return f"{prefix} - {next_seq:03d}"
            except Exception:
                try:
                    conn.rollback()
                except MySQLError:
                    log.debug("Rollback após erro em reserva de número", exc_info=True)
                raise
            finally:
                try:
                    cur.close()
                except MySQLError:
                    log.debug("Falha ao fechar cursor em reserva de número", exc_info=True)
                self._return_conn(conn)
        raise RuntimeError("Não foi possível reservar número de cotação (muitas colisões).")

    def criar_cotacao(self, dados):
        numero = self._reservar_numero_cotacao()
        with self._cursor(commit=True) as cur:
            cur.execute(
                """
                INSERT INTO cotacoes (
                    numero, cnpj, razao_social, endereco, bairro, cidade, uf,
                    cep, inscricao_estadual, telefone, celular, email,
                    contato_nome, contato_telefone, cond_pagamento, prazo_entrega,
                    frete, transportadora, vendedor, planilha, status, created_at
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s
                )
                """,
                (
                    numero,
                    dados.get("cnpj", ""),
                    dados.get("razao_social", ""),
                    dados.get("endereco", ""),
                    dados.get("bairro", ""),
                    dados.get("cidade", ""),
                    dados.get("uf", ""),
                    dados.get("cep", ""),
                    dados.get("inscricao_estadual", ""),
                    dados.get("telefone", ""),
                    dados.get("celular", ""),
                    dados.get("email", ""),
                    dados.get("contato_nome", ""),
                    dados.get("contato_telefone", ""),
                    dados.get("cond_pagamento", COND_PAGAMENTO_DEFAULT),
                    dados.get("prazo_entrega", PRAZO_ENTREGA_DEFAULT),
                    dados.get("frete", FRETE_DEFAULT),
                    dados.get("transportadora", ""),
                    dados.get("vendedor", ""),
                    dados.get("planilha", ""),
                    dados.get("status", "pendente"),
                    _dt.now().strftime("%Y-%m-%d %H:%M:%S"),
                ),
            )
            return cur.lastrowid

    def atualizar_cotacao(self, id, dados):
        with self._cursor(commit=True) as cur:
            cur.execute(
                """
                UPDATE cotacoes SET
                    cnpj=%s, razao_social=%s, endereco=%s, bairro=%s,
                    cidade=%s, uf=%s, cep=%s, inscricao_estadual=%s,
                    telefone=%s, celular=%s, email=%s,
                    contato_nome=%s, contato_telefone=%s,
                    cond_pagamento=%s, prazo_entrega=%s,
                    frete=%s, transportadora=%s,
                    vendedor=%s, planilha=%s
                WHERE id=%s
                """,
                (
                    dados.get("cnpj", ""),
                    dados.get("razao_social", ""),
                    dados.get("endereco", ""),
                    dados.get("bairro", ""),
                    dados.get("cidade", ""),
                    dados.get("uf", ""),
                    dados.get("cep", ""),
                    dados.get("inscricao_estadual", ""),
                    dados.get("telefone", ""),
                    dados.get("celular", ""),
                    dados.get("email", ""),
                    dados.get("contato_nome", ""),
                    dados.get("contato_telefone", ""),
                    dados.get("cond_pagamento", ""),
                    dados.get("prazo_entrega", ""),
                    dados.get("frete", ""),
                    dados.get("transportadora", ""),
                    dados.get("vendedor", ""),
                    dados.get("planilha", ""),
                    id,
                ),
            )

    def _atualizar_status(self, id, status):
        self._execute("UPDATE cotacoes SET status=%s WHERE id=%s", (status, id))

    def concluir_cotacao(self, id):
        # Compatibilidade com chamadas legadas do fluxo antigo.
        self._atualizar_status(id, "pendente")

    def marcar_pedido(self, id, comissao_percentual=None):
        if comissao_percentual is None:
            self._execute(
                "UPDATE cotacoes SET status=%s, pedido_em=%s WHERE id=%s",
                ("pedido", _dt.now().strftime("%Y-%m-%d %H:%M:%S"), id),
            )
            return
        self._execute(
            "UPDATE cotacoes SET status=%s, pedido_em=%s, comissao_percentual=%s WHERE id=%s",
            (
                "pedido",
                _dt.now().strftime("%Y-%m-%d %H:%M:%S"),
                float(comissao_percentual or 0),
                id,
            ),
        )

    def atualizar_comissao_percentual(self, id, percentual):
        self._execute(
            "UPDATE cotacoes SET comissao_percentual=%s WHERE id=%s",
            (float(percentual or 0), id),
        )

    def cancelar_cotacao(self, id):
        self._atualizar_status(id, "cancelada")

    def reabrir_cotacao(self, id):
        self._atualizar_status(id, "pendente")

    def remover_cotacao(self, id):
        with self._cursor(commit=True) as cur:
            cur.execute("DELETE FROM cotacao_observacoes WHERE cotacao_id=%s", (id,))
            cur.execute("DELETE FROM cotacao_itens WHERE cotacao_id=%s", (id,))
            cur.execute("DELETE FROM cotacoes WHERE id=%s", (id,))

    def listar_cotacoes(self, status=None, limite=500):
        if status:
            count_sql = "SELECT COUNT(*) FROM cotacoes WHERE status=%s"
            count_params = [status]
            sql = "SELECT * FROM cotacoes WHERE status=%s ORDER BY created_at DESC"
            params = [status]
        else:
            count_sql = "SELECT COUNT(*) FROM cotacoes"
            count_params = []
            sql = "SELECT * FROM cotacoes ORDER BY created_at DESC"
            params = []
        total_row = self._fetch_one(count_sql, count_params or None, dictionary=False)
        total = total_row[0] if total_row else 0
        if limite:
            sql += " LIMIT %s"
            params.append(limite)
        rows = self._fetch_all(sql, params or None)
        return rows, total

    def obter_cotacao(self, id):
        return self._fetch_one("SELECT * FROM cotacoes WHERE id=%s", (id,))

    def adicionar_item(self, cotacao_id, item_numero, quantidade, unidade, descricao, preco_unitario, preco_total=None):
        if preco_total is None:
            preco_total = quantidade * preco_unitario
        with self._cursor(commit=True) as cur:
            cur.execute(
                """
                INSERT INTO cotacao_itens
                    (cotacao_id, item_numero, quantidade, unidade,
                     descricao, preco_unitario, preco_total)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (cotacao_id, item_numero, quantidade, unidade, descricao, preco_unitario, preco_total),
            )
            return cur.lastrowid

    def remover_item(self, id):
        self._execute("DELETE FROM cotacao_itens WHERE id=%s", (id,))

    def remover_itens_da_cotacao(self, cotacao_id):
        self._execute("DELETE FROM cotacao_itens WHERE cotacao_id=%s", (cotacao_id,))

    def listar_itens(self, cotacao_id):
        return self._fetch_all(
            "SELECT * FROM cotacao_itens WHERE cotacao_id=%s ORDER BY item_numero",
            (cotacao_id,),
        )

    def adicionar_observacao(self, cotacao_id, texto):
        with self._cursor(commit=True) as cur:
            cur.execute(
                "INSERT INTO cotacao_observacoes (cotacao_id, texto, created_at) VALUES (%s, %s, %s)",
                (cotacao_id, texto, _dt.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
            return cur.lastrowid

    def listar_observacoes(self, cotacao_id):
        return self._fetch_all(
            "SELECT * FROM cotacao_observacoes WHERE cotacao_id=%s ORDER BY created_at DESC",
            (cotacao_id,),
        )

    def remover_observacao(self, obs_id):
        self._execute("DELETE FROM cotacao_observacoes WHERE id=%s", (obs_id,))

    def atualizar_observacao(self, obs_id, novo_texto):
        self._execute(
            "UPDATE cotacao_observacoes SET texto=%s WHERE id=%s",
            (novo_texto, obs_id),
        )

    def ids_cotacoes_com_observacao(self):
        rows = self._fetch_all("SELECT DISTINCT cotacao_id FROM cotacao_observacoes")
        return {int(r["cotacao_id"]) for r in rows}

    # ── Operações atômicas (transação única) ─────────────────────────────

    def salvar_cotacao_com_itens(self, dados, itens, cotacao_id=None):
        """Salva/atualiza cotação E seus itens em uma única transação.

        Se cotacao_id for fornecido, atualiza; senão, cria nova.
        Retorna (cotacao_id, criado_agora).
        """
        with self._cursor(commit=True) as cur:
            if cotacao_id:
                cur.execute(
                    """
                    UPDATE cotacoes SET
                        cnpj=%s, razao_social=%s, endereco=%s, bairro=%s,
                        cidade=%s, uf=%s, cep=%s, inscricao_estadual=%s,
                        telefone=%s, celular=%s, email=%s,
                        contato_nome=%s, contato_telefone=%s,
                        cond_pagamento=%s, prazo_entrega=%s,
                        frete=%s, transportadora=%s,
                        vendedor=%s, planilha=%s
                    WHERE id=%s
                    """,
                    (
                        dados.get("cnpj", ""), dados.get("razao_social", ""),
                        dados.get("endereco", ""), dados.get("bairro", ""),
                        dados.get("cidade", ""), dados.get("uf", ""),
                        dados.get("cep", ""), dados.get("inscricao_estadual", ""),
                        dados.get("telefone", ""), dados.get("celular", ""),
                        dados.get("email", ""), dados.get("contato_nome", ""),
                        dados.get("contato_telefone", ""),
                        dados.get("cond_pagamento", ""),
                        dados.get("prazo_entrega", ""),
                        dados.get("frete", ""), dados.get("transportadora", ""),
                        dados.get("vendedor", ""), dados.get("planilha", ""),
                        cotacao_id,
                    ),
                )
                criado = False
            else:
                numero = self._reservar_numero_cotacao()
                cur.execute(
                    """
                    INSERT INTO cotacoes (
                        numero, cnpj, razao_social, endereco, bairro, cidade, uf,
                        cep, inscricao_estadual, telefone, celular, email,
                        contato_nome, contato_telefone, cond_pagamento, prazo_entrega,
                        frete, transportadora, vendedor, planilha, status, created_at
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s
                    )
                    """,
                    (
                        numero,
                        dados.get("cnpj", ""), dados.get("razao_social", ""),
                        dados.get("endereco", ""), dados.get("bairro", ""),
                        dados.get("cidade", ""), dados.get("uf", ""),
                        dados.get("cep", ""), dados.get("inscricao_estadual", ""),
                        dados.get("telefone", ""), dados.get("celular", ""),
                        dados.get("email", ""), dados.get("contato_nome", ""),
                        dados.get("contato_telefone", ""),
                        dados.get("cond_pagamento", COND_PAGAMENTO_DEFAULT),
                        dados.get("prazo_entrega", PRAZO_ENTREGA_DEFAULT),
                        dados.get("frete", FRETE_DEFAULT),
                        dados.get("transportadora", ""),
                        dados.get("vendedor", ""), dados.get("planilha", ""),
                        dados.get("status", "pendente"),
                        _dt.now().strftime("%Y-%m-%d %H:%M:%S"),
                    ),
                )
                cotacao_id = cur.lastrowid
                criado = True

            # Substituir itens na mesma transação
            cur.execute(
                "DELETE FROM cotacao_itens WHERE cotacao_id=%s", (cotacao_id,),
            )
            for item in itens:
                pt = item.get("preco_total", item["quantidade"] * item["preco_unitario"])
                cur.execute(
                    """
                    INSERT INTO cotacao_itens
                        (cotacao_id, item_numero, quantidade, unidade,
                         descricao, preco_unitario, preco_total)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        cotacao_id, item["item_numero"], item["quantidade"],
                        item["unidade"], item["descricao"],
                        item["preco_unitario"], pt,
                    ),
                )

            return cotacao_id, criado
