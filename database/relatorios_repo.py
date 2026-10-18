# -*- coding: utf-8 -*-
"""Repositório de relatórios."""


class DatabaseRelatoriosRepoMixin:
    def relatorio_cotacoes(self, data_ini=None, data_fim=None, vendedor=None, planilha=None, cliente=None):
        sql = """
            SELECT c.*, COALESCE(t.valor_total, 0) AS valor_total
            FROM cotacoes c
            LEFT JOIN (
                SELECT cotacao_id, SUM(preco_total) AS valor_total
                FROM cotacao_itens GROUP BY cotacao_id
            ) t ON t.cotacao_id = c.id
            WHERE 1=1
        """
        params = []
        if data_ini:
            sql += " AND c.created_at >= %s"
            params.append(f"{data_ini} 00:00:00")
        if data_fim:
            sql += " AND c.created_at <= %s"
            params.append(f"{data_fim} 23:59:59")
        if vendedor:
            sql += " AND c.vendedor = %s"
            params.append(vendedor)
        if planilha:
            sql += " AND c.planilha = %s"
            params.append(planilha)
        if cliente:
            sql += " AND unaccent(c.razao_social) LIKE unaccent(%s)"
            params.append(f"%{cliente}%")
        sql += " ORDER BY c.created_at DESC"
        return self._fetch_all(sql, params)

    def relatorio_comissao_pedidos(self, ano, mes, vendedor=None):
        sql = """
            SELECT
                c.*,
                COALESCE(c.pedido_em, c.created_at) AS data_pedido,
                COALESCE(t.valor_total, 0) AS valor_total
            FROM cotacoes c
            LEFT JOIN (
                SELECT cotacao_id, SUM(preco_total) AS valor_total
                FROM cotacao_itens
                GROUP BY cotacao_id
            ) t ON t.cotacao_id = c.id
            WHERE c.status = 'pedido'
              AND CAST(strftime('%Y', COALESCE(c.pedido_em, c.created_at))
                       AS INTEGER) = %s
              AND CAST(strftime('%m', COALESCE(c.pedido_em, c.created_at))
                       AS INTEGER) = %s
        """
        params = [int(ano), int(mes)]
        if vendedor:
            sql += " AND c.vendedor = %s"
            params.append(vendedor)
        sql += " ORDER BY COALESCE(c.pedido_em, c.created_at) DESC, c.id DESC"
        return self._fetch_all(sql, params)

    def relatorio_comissao_anos(self):
        rows = self._fetch_all(
            "SELECT DISTINCT "
            "CAST(strftime('%Y', COALESCE(pedido_em, created_at)) AS INTEGER) "
            "AS ano "
            "FROM cotacoes "
            "WHERE status = 'pedido' "
            "ORDER BY ano DESC"
        )
        return [int(r["ano"]) for r in rows if r.get("ano") is not None]

    def relatorio_filtros_distintos(self):
        """Retorna vendedores e planilhas distintos como duas queries separadas."""
        vendedores = [
            r["vendedor"]
            for r in self._fetch_all(
                "SELECT DISTINCT vendedor FROM cotacoes "
                "WHERE vendedor IS NOT NULL AND vendedor != '' "
                "ORDER BY vendedor"
            )
        ]
        planilhas = [
            r["planilha"]
            for r in self._fetch_all(
                "SELECT DISTINCT planilha FROM cotacoes "
                "WHERE planilha IS NOT NULL AND planilha != '' "
                "ORDER BY planilha"
            )
        ]
        return vendedores, planilhas

    def relatorio_vendedores_distintos(self):
        return self._distinct_values("vendedor")

    def relatorio_planilhas_distintas(self):
        return self._distinct_values("planilha")

    def relatorio_clientes_distintos(self):
        return self._distinct_values("razao_social")
