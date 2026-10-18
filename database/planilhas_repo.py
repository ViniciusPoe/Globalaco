# -*- coding: utf-8 -*-
"""Repositório de planilhas modelo."""


class DatabasePlanilhasRepoMixin:
    def listar_planilhas_modelo(self):
        return self._fetch_all("SELECT * FROM planilhas_modelo ORDER BY id")

    def obter_planilha_modelo(self, nome):
        return self._fetch_one("SELECT * FROM planilhas_modelo WHERE nome=%s", (nome,))

    def obter_planilha_modelo_por_id(self, id):
        return self._fetch_one("SELECT * FROM planilhas_modelo WHERE id=%s", (id,))

    def adicionar_planilha_modelo(self, nome, arquivo_xls):
        return self._execute(
            "INSERT INTO planilhas_modelo (nome, arquivo_xls) VALUES (%s,%s)",
            (nome, arquivo_xls),
        )

    def atualizar_planilha_modelo(self, id, nome, arquivo_xls):
        self._execute(
            "UPDATE planilhas_modelo SET nome=%s, arquivo_xls=%s WHERE id=%s",
            (nome, arquivo_xls, id),
        )

    def remover_planilha_modelo(self, id):
        self._execute("DELETE FROM planilhas_modelo WHERE id=%s", (id,))
