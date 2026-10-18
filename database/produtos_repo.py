# -*- coding: utf-8 -*-
"""Repositório de produtos."""


def _normalizar_nome_produto(nome_produto):
    return " ".join((nome_produto or "").split())


class DatabaseProdutosRepoMixin:
    def _buscar_produto_por_chave_normalizada(
        self,
        nome_produto,
        bitola,
        fornecedor="",
        *,
        excluir_id=None,
    ):
        nome_norm = _normalizar_nome_produto(nome_produto).casefold()
        bitola_norm = (bitola or "").strip()
        fornecedor_norm = (fornecedor or "").strip()
        sql = (
            "SELECT id, nome_produto, bitola, fornecedor, categoria_id "
            "FROM produtos "
            "WHERE TRIM(COALESCE(bitola,''))=%s "
            "AND TRIM(COALESCE(fornecedor,''))=%s"
        )
        params = [bitola_norm, fornecedor_norm]
        if excluir_id is not None:
            sql += " AND id<>%s"
            params.append(int(excluir_id))
        for row in self._fetch_all(sql, params):
            row_nome_norm = _normalizar_nome_produto(
                row.get("nome_produto", ""),
            ).casefold()
            if row_nome_norm == nome_norm:
                return row
        return None

    def adicionar_produto(
        self,
        nome_produto,
        bitola,
        unidade,
        preco_unitario,
        fornecedor="",
        categoria_id=None,
    ):
        nome_norm = _normalizar_nome_produto(nome_produto)
        bitola_norm = (bitola or "").strip()
        fornecedor_norm = (fornecedor or "").strip()
        existente = self._buscar_produto_por_chave_normalizada(
            nome_norm,
            bitola_norm,
            fornecedor_norm,
        )
        cid = None if categoria_id is None else int(categoria_id)
        if existente:
            cid_final = (
                cid if cid is not None else existente.get("categoria_id")
            )
            self._execute(
                "UPDATE produtos SET nome_produto=%s, bitola=%s, unidade=%s, "
                "preco_unitario=%s, fornecedor=%s, categoria_id=%s WHERE id=%s",
                (
                    nome_norm,
                    bitola_norm,
                    unidade,
                    preco_unitario,
                    fornecedor_norm,
                    cid_final,
                    int(existente["id"]),
                ),
            )
            return int(existente["id"])
        return self._execute(
            "INSERT INTO produtos (nome_produto, bitola, unidade, preco_unitario, "
            "fornecedor, categoria_id) VALUES (%s, %s, %s, %s, %s, %s)",
            (nome_norm, bitola_norm, unidade, preco_unitario, fornecedor_norm, cid),
        )

    def atualizar_produto(
        self,
        id,
        nome_produto,
        bitola,
        unidade,
        preco_unitario,
        fornecedor="",
        categoria_id=None,
    ):
        nome_norm = _normalizar_nome_produto(nome_produto)
        bitola_norm = (bitola or "").strip()
        fornecedor_norm = (fornecedor or "").strip()
        cid = None if categoria_id is None else int(categoria_id)
        existente = self._buscar_produto_por_chave_normalizada(
            nome_norm,
            bitola_norm,
            fornecedor_norm,
            excluir_id=id,
        )
        if existente:
            cid_final = (
                cid if cid is not None else existente.get("categoria_id")
            )
            with self._cursor(commit=True) as cur:
                cur.execute(
                    "UPDATE produtos SET nome_produto=%s, bitola=%s, unidade=%s, "
                    "preco_unitario=%s, fornecedor=%s, categoria_id=%s WHERE id=%s",
                    (
                        nome_norm,
                        bitola_norm,
                        unidade,
                        preco_unitario,
                        fornecedor_norm,
                        cid_final,
                        int(existente["id"]),
                    ),
                )
                cur.execute("DELETE FROM produtos WHERE id=%s", (int(id),))
            return int(existente["id"])
        self._execute(
            "UPDATE produtos SET nome_produto=%s, bitola=%s, unidade=%s,"
            " preco_unitario=%s, fornecedor=%s, categoria_id=%s WHERE id=%s",
            (nome_norm, bitola_norm, unidade, preco_unitario, fornecedor_norm, cid, id),
        )
        return int(id)

    def remover_produto(self, id):
        self._execute("DELETE FROM produtos WHERE id=%s", (id,))

    def listar_produtos(self):
        return self._fetch_all("SELECT * FROM produtos ORDER BY id")

    def buscar_produtos(self, termo, limite=200):
        like = f"%{termo}%"
        # unaccent(x) (função registrada no adaptador) baixa para minúsculas e
        # remove acentos dos dois lados -> busca case/acento-insensitive.
        sql = (
            "SELECT * FROM produtos "
            "WHERE unaccent(nome_produto) LIKE unaccent(%s) "
            "   OR unaccent(bitola) LIKE unaccent(%s) "
            "ORDER BY nome_produto, bitola"
        )
        params = [like, like]
        if limite:
            sql += " LIMIT %s"
            params.append(limite)
        return self._fetch_all(sql, params)

    def obter_produto(self, id):
        return self._fetch_one("SELECT * FROM produtos WHERE id=%s", (id,))

    def contar_produtos_por_categoria(self, categoria_id: int) -> int:
        row = self._fetch_one(
            "SELECT COUNT(*) AS n FROM produtos WHERE categoria_id=%s",
            (int(categoria_id),),
        )
        if not row:
            return 0
        return int(row.get("n") or 0)

    def buscar_fornecedores_produto(self, nome_produto, bitola):
        return self._fetch_all(
            "SELECT * FROM produtos WHERE TRIM(nome_produto)=%s AND TRIM(COALESCE(bitola,''))=%s ORDER BY fornecedor",
            (nome_produto.strip(), (bitola or "").strip()),
        )
