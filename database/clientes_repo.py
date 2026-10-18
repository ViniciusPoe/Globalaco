# -*- coding: utf-8 -*-
"""Repositório de clientes (cadastro geral)."""

import re

from sqlite_adapter import errors as mysql_errors

from database.common import _dt
from empresa_busca.dedup import chave_dedup_global


def chave_nome_empresa_importacao(nome: str) -> str:
    """Chave para comparar nomes de empresa (importação / duplicata)."""
    s = re.sub(r"\s+", " ", (nome or "").strip().casefold())
    return s


class DatabaseClientesRepoMixin:
    def listar_clientes(self):
        return self._fetch_all(
            "SELECT * FROM clientes ORDER BY id",
        )

    def obter_cliente(self, id):
        return self._fetch_one("SELECT * FROM clientes WHERE id=%s", (id,))

    def conjunto_chaves_nome_empresa(self):
        """Nomes já cadastrados, normalizados (trim + minúsculas + espaços únicos)."""
        rows = self._fetch_all("SELECT nome_empresa FROM clientes")
        return {chave_nome_empresa_importacao(r.get("nome_empresa", "")) for r in rows}

    def adicionar_cliente(
        self,
        nome_empresa,
        cnpj_cpf="",
        telefone="",
        email="",
        contato="",
        cidade="",
        whatsapp="",
    ):
        return self._execute(
            "INSERT INTO clientes (nome_empresa, cnpj_cpf, telefone, email, contato, cidade, whatsapp) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (nome_empresa, cnpj_cpf, telefone, email, contato, cidade, whatsapp),
        )

    def atualizar_cliente(
        self,
        id,
        nome_empresa,
        cnpj_cpf="",
        telefone="",
        email="",
        contato="",
        cidade="",
        whatsapp="",
    ):
        self._execute(
            "UPDATE clientes SET nome_empresa=%s, cnpj_cpf=%s, telefone=%s, email=%s, "
            "contato=%s, cidade=%s, whatsapp=%s WHERE id=%s",
            (nome_empresa, cnpj_cpf, telefone, email, contato, cidade, whatsapp, id),
        )

    def remover_cliente(self, id):
        self._execute("DELETE FROM clientes WHERE id=%s", (id,))

    def adicionar_observacao_cliente(self, cliente_id, texto):
        with self._cursor(commit=True) as cur:
            cur.execute(
                "INSERT INTO cliente_observacoes "
                "(cliente_id, texto, created_at) VALUES (%s, %s, %s)",
                (
                    cliente_id,
                    texto,
                    _dt.now().strftime("%Y-%m-%d %H:%M:%S"),
                ),
            )
            return cur.lastrowid

    def listar_observacoes_cliente(self, cliente_id):
        return self._fetch_all(
            "SELECT * FROM cliente_observacoes WHERE cliente_id=%s "
            "ORDER BY created_at DESC",
            (cliente_id,),
        )

    def remover_observacao_cliente(self, obs_id):
        self._execute("DELETE FROM cliente_observacoes WHERE id=%s", (obs_id,))

    def ids_clientes_com_observacao(self):
        rows = self._fetch_all("SELECT DISTINCT cliente_id FROM cliente_observacoes")
        return {int(r["cliente_id"]) for r in rows}

    def obter_chaves_dedup_places(self) -> set[str]:
        """Conjunto de dedup_key já gravadas (cadastro único)."""
        keys = self._fetch_column("SELECT dedup_key FROM empresa_descoberta_places")
        return set(keys)

    def filtrar_novas_descobertas_places(self, linhas):
        """Remove linhas cujo dedup_key já existe em empresa_descoberta_places."""
        linhas = list(linhas or [])
        if not linhas:
            return []
        keys = [chave_dedup_global(r) for r in linhas]
        existentes: set[str] = set()
        chunk = 280
        for i in range(0, len(keys), chunk):
            part = keys[i : i + chunk]
            ph = ",".join(["%s"] * len(part))
            found = self._fetch_all(
                f"SELECT dedup_key FROM empresa_descoberta_places "
                f"WHERE dedup_key IN ({ph})",
                tuple(part),
            )
            existentes.update(f["dedup_key"] for f in found)
        return [r for r, k in zip(linhas, keys) if k not in existentes]

    def listar_todas_descobertas_places(self):
        """Cadastro único global (sem repetir empresa)."""
        return self._fetch_all(
            "SELECT id, nome_empresa AS nome, telefone, site, endereco, cidade "
            "FROM empresa_descoberta_places ORDER BY nome_empresa ASC",
        )

    def salvar_busca_empresas(
        self,
        termo,
        quantidade_solicitada,
        linhas,
        uf_filtro=None,
    ):
        """
        Grava busca + itens novos (já filtrados contra duplicatas globais).
        Insere em empresa_descoberta_places e liga empresa_busca_itens.
        """
        termo = (termo or "").strip()[:500]
        uf_db = None
        if uf_filtro:
            u = str(uf_filtro).strip().upper()
            if len(u) == 2:
                uf_db = u
        ts = _dt.now().strftime("%Y-%m-%d %H:%M:%S")
        linhas = list(linhas or [])
        n = len(linhas)
        with self._cursor(commit=True) as cur:
            cur.execute(
                "INSERT INTO empresa_buscas "
                "(termo, uf_filtro, quantidade_solicitada, total_retornado, criada_em) "
                "VALUES (%s, %s, %s, %s, %s)",
                (termo, uf_db, int(quantidade_solicitada), n, ts),
            )
            bid = cur.lastrowid
            for ordem, row in enumerate(linhas):
                k = chave_dedup_global(row)
                pr = (row.get("place_resource") or "")[:512]
                nome = (row.get("nome") or "")[:500]
                tel = (row.get("telefone") or "")[:100]
                site = (row.get("site") or "")[:500]
                endereco = row.get("endereco") or ""
                cidade = (row.get("cidade") or "")[:200]
                try:
                    cur.execute(
                        "INSERT INTO empresa_descoberta_places "
                        "(dedup_key, place_resource, nome_empresa, telefone, site, "
                        "endereco, cidade) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        (k, pr, nome, tel, site, endereco, cidade),
                    )
                    did = cur.lastrowid
                except mysql_errors.IntegrityError:
                    cur.execute(
                        "SELECT id FROM empresa_descoberta_places WHERE dedup_key=%s",
                        (k,),
                    )
                    row_id = cur.fetchone()
                    if not row_id:
                        raise
                    did = row_id[0]
                cur.execute(
                    "INSERT INTO empresa_busca_itens "
                    "(busca_id, ordem, descoberta_id) VALUES (%s,%s,%s)",
                    (bid, ordem, did),
                )
            return bid

    def listar_empresa_buscas_recentes(self, limite=50):
        return self._fetch_all(
            "SELECT id, termo, uf_filtro, quantidade_solicitada, total_retornado, "
            "criada_em FROM empresa_buscas ORDER BY criada_em DESC, id DESC "
            "LIMIT %s",
            (int(limite),),
        )

    def listar_empresa_busca_itens(self, busca_id):
        return self._fetch_all(
            "SELECT "
            "COALESCE(d.nome_empresa, i.nome_empresa) AS nome, "
            "COALESCE(d.telefone, i.telefone) AS telefone, "
            "COALESCE(d.site, i.site) AS site, "
            "COALESCE(d.endereco, i.endereco) AS endereco, "
            "COALESCE(d.cidade, '') AS cidade, "
            "COALESCE(i.place_resource, d.place_resource, '') AS place_resource "
            "FROM empresa_busca_itens i "
            "LEFT JOIN empresa_descoberta_places d ON i.descoberta_id = d.id "
            "WHERE i.busca_id=%s ORDER BY i.ordem ASC",
            (busca_id,),
        )
