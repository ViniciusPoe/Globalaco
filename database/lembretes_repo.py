# -*- coding: utf-8 -*-
"""Repositório de lembretes (alertas programados)."""

from database.common import _dt

_TIPO_LABEL = {
    "cliente": "Cliente",
    "fornecedor": "Representante",
    "cadastro_fornecedor": "Fornecedor",
    "cotacao": "Cotacao",
    "transportadora": "Transportadora",
}


def tipo_legivel(entidade_tipo):
    return _TIPO_LABEL.get(entidade_tipo, entidade_tipo)


class DatabaseLembretesRepoMixin:
    def adicionar_lembrete(self, entidade_tipo, entidade_id, entidade_nome, data_lembrete, titulo):
        return self._execute(
            "INSERT INTO lembretes "
            "(entidade_tipo, entidade_id, entidade_nome, observacao_id, data_lembrete, titulo) "
            "VALUES (%s, %s, %s, 0, %s, %s)",
            (entidade_tipo, int(entidade_id), (entidade_nome or "").strip(), data_lembrete, titulo),
        )

    def listar_lembretes_pendentes(self):
        return self._fetch_all(
            "SELECT * FROM lembretes WHERE notificado=0 AND data_lembrete <= %s "
            "ORDER BY data_lembrete",
            (_dt.now().strftime("%Y-%m-%d %H:%M:%S"),),
        )

    def marcar_lembrete_notificado(self, lembrete_id):
        self._execute(
            "UPDATE lembretes SET notificado=1 WHERE id=%s",
            (lembrete_id,),
        )

    def remover_lembrete(self, lembrete_id):
        self._execute("DELETE FROM lembretes WHERE id=%s", (lembrete_id,))

    def listar_lembretes_entidade(self, entidade_tipo, entidade_id):
        return self._fetch_all(
            "SELECT * FROM lembretes WHERE entidade_tipo=%s AND entidade_id=%s "
            "ORDER BY data_lembrete",
            (entidade_tipo, int(entidade_id)),
        )

    def lembretes_no_mesmo_horario(self, data_lembrete):
        """Retorna lembretes pendentes na mesma data e hora (qualquer entidade)."""
        return self._fetch_all(
            "SELECT * FROM lembretes WHERE notificado=0 AND data_lembrete=%s",
            (data_lembrete,),
        )
