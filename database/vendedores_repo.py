# -*- coding: utf-8 -*-
"""Repositório de vendedores."""


class DatabaseVendedoresRepoMixin:
    def listar_vendedores(self):
        return self._fetch_all("SELECT * FROM vendedores ORDER BY id")

    def obter_vendedor(self, nome):
        return self._fetch_one("SELECT * FROM vendedores WHERE nome=%s", (nome,))

    def obter_vendedor_por_id(self, id):
        return self._fetch_one("SELECT * FROM vendedores WHERE id=%s", (id,))

    def adicionar_vendedor(self, nome, telefone_exibicao="", email="", whatsapp="", smtp_senha=""):
        return self._execute(
            "INSERT INTO vendedores (nome, telefone_exibicao, email, whatsapp, smtp_senha) VALUES (%s,%s,%s,%s,%s)",
            (nome, telefone_exibicao, email, whatsapp, smtp_senha),
        )

    def atualizar_vendedor(self, id, nome, telefone_exibicao="", email="", whatsapp="", smtp_senha=""):
        self._execute(
            "UPDATE vendedores SET nome=%s, telefone_exibicao=%s, email=%s, whatsapp=%s, smtp_senha=%s WHERE id=%s",
            (nome, telefone_exibicao, email, whatsapp, smtp_senha, id),
        )

    def remover_vendedor(self, id):
        self._execute("DELETE FROM vendedores WHERE id=%s", (id,))
