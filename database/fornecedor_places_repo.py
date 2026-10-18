# -*- coding: utf-8 -*-
"""Places: buscas por produto (fornecedores) — cadastro e histórico separados de clientes."""

from sqlite_adapter import errors as mysql_errors

from database.common import _dt
from empresa_busca.dedup import chave_dedup_global


class DatabaseFornecedorPlacesRepoMixin:
    def obter_chaves_dedup_fornecedor_places(
        self,
        produto_termo: str | None = None,
    ) -> set[str]:
        """
        Retorna chaves dedup de fornecedores já descobertos.

        Se ``produto_termo`` for informado, retorna apenas as chaves de
        empresas já encontradas para esse produto específico — permitindo
        que a mesma empresa apareça em buscas de produtos diferentes.
        """
        if produto_termo:
            keys = self._fetch_column(
                "SELECT DISTINCT d.dedup_key "
                "FROM fornecedor_places_descobertas d "
                "INNER JOIN fornecedor_places_busca_itens i ON i.descoberta_id = d.id "
                "INNER JOIN fornecedor_places_buscas b ON b.id = i.busca_id "
                "WHERE b.termo = %s",
                (produto_termo.strip()[:500],),
            )
        else:
            keys = self._fetch_column(
                "SELECT dedup_key FROM fornecedor_places_descobertas",
            )
        return set(keys)

    def filtrar_novas_fornecedor_places(
        self,
        linhas,
        produto_termo: str | None = None,
    ):
        """
        Filtra linhas que já existem no banco.

        Se ``produto_termo`` for informado, só filtra empresas que já foram
        encontradas para esse mesmo produto (mesma empresa para produto
        diferente passa).
        """
        linhas = list(linhas or [])
        if not linhas:
            return []
        keys = [chave_dedup_global(r) for r in linhas]

        if produto_termo:
            # Só bloqueia empresas já vinculadas a este produto
            existentes: set[str] = set()
            chunk = 280
            for i in range(0, len(keys), chunk):
                part = keys[i : i + chunk]
                ph = ",".join(["%s"] * len(part))
                found = self._fetch_all(
                    f"SELECT DISTINCT d.dedup_key "
                    f"FROM fornecedor_places_descobertas d "
                    f"INNER JOIN fornecedor_places_busca_itens i ON i.descoberta_id = d.id "
                    f"INNER JOIN fornecedor_places_buscas b ON b.id = i.busca_id "
                    f"WHERE b.termo = %s AND d.dedup_key IN ({ph})",
                    (produto_termo.strip()[:500], *part),
                )
                existentes.update(f["dedup_key"] for f in found)
        else:
            existentes = set()
            chunk = 280
            for i in range(0, len(keys), chunk):
                part = keys[i : i + chunk]
                ph = ",".join(["%s"] * len(part))
                found = self._fetch_all(
                    f"SELECT dedup_key FROM fornecedor_places_descobertas "
                    f"WHERE dedup_key IN ({ph})",
                    tuple(part),
                )
                existentes.update(f["dedup_key"] for f in found)
        return [r for r, k in zip(linhas, keys) if k not in existentes]

    def listar_todas_fornecedor_places_descobertas(self):
        return self._fetch_all(
            "SELECT d.id, d.nome_empresa AS nome, d.telefone, d.site, d.endereco, "
            "d.cidade, "
            "COALESCE("
            "(SELECT GROUP_CONCAT(sb.termo, ' · ') "
            "FROM ("
            " SELECT b.termo AS termo, MAX(b.criada_em) AS ultimo "
            " FROM fornecedor_places_busca_itens si "
            " INNER JOIN fornecedor_places_buscas b ON b.id = si.busca_id "
            " WHERE si.descoberta_id = d.id "
            " GROUP BY b.termo ORDER BY ultimo DESC"
            ") sb), '') AS produto "
            "FROM fornecedor_places_descobertas d "
            "ORDER BY d.nome_empresa ASC",
        )

    def salvar_busca_fornecedor_places(
        self,
        produto_termo,
        quantidade_solicitada,
        linhas,
        uf_filtro=None,
    ):
        produto_termo = (produto_termo or "").strip()[:500]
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
                "INSERT INTO fornecedor_places_buscas "
                "(termo, uf_filtro, quantidade_solicitada, total_retornado, criada_em) "
                "VALUES (%s, %s, %s, %s, %s)",
                (produto_termo, uf_db, int(quantidade_solicitada), n, ts),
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
                        "INSERT INTO fornecedor_places_descobertas "
                        "(dedup_key, place_resource, nome_empresa, telefone, site, "
                        "endereco, cidade) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        (k, pr, nome, tel, site, endereco, cidade),
                    )
                    did = cur.lastrowid
                except mysql_errors.IntegrityError:
                    cur.execute(
                        "SELECT id FROM fornecedor_places_descobertas "
                        "WHERE dedup_key=%s",
                        (k,),
                    )
                    row_id = cur.fetchone()
                    if not row_id:
                        raise
                    did = row_id[0]
                cur.execute(
                    "INSERT INTO fornecedor_places_busca_itens "
                    "(busca_id, ordem, descoberta_id) VALUES (%s,%s,%s)",
                    (bid, ordem, did),
                )
            return bid

    def listar_fornecedor_places_buscas_recentes(self, limite=50):
        return self._fetch_all(
            "SELECT id, termo, uf_filtro, quantidade_solicitada, total_retornado, "
            "criada_em FROM fornecedor_places_buscas ORDER BY criada_em DESC, id DESC "
            "LIMIT %s",
            (int(limite),),
        )

    def listar_fornecedor_places_busca_itens(self, busca_id):
        return self._fetch_all(
            "SELECT "
            "COALESCE(d.nome_empresa, i.nome_empresa) AS nome, "
            "COALESCE(d.telefone, i.telefone) AS telefone, "
            "COALESCE(d.site, i.site) AS site, "
            "COALESCE(d.endereco, i.endereco) AS endereco, "
            "COALESCE(d.cidade, '') AS cidade, "
            "COALESCE(i.place_resource, d.place_resource, '') AS place_resource, "
            "COALESCE(b.termo, '') AS produto "
            "FROM fornecedor_places_busca_itens i "
            "LEFT JOIN fornecedor_places_descobertas d ON i.descoberta_id = d.id "
            "LEFT JOIN fornecedor_places_buscas b ON b.id = i.busca_id "
            "WHERE i.busca_id=%s ORDER BY i.ordem ASC",
            (busca_id,),
        )
