# -*- coding: utf-8 -*-
"""Modelos de mensagem e histórico de envios de propaganda."""

from database.common import _dt


class DatabasePropagandaRepoMixin:
    def listar_propaganda_modelos(self):
        return self._fetch_all(
            "SELECT id, titulo, tipo, assunto_email, corpo_email, corpo_whatsapp, "
            "atualizado_em FROM propaganda_modelos ORDER BY titulo ASC",
        )

    def salvar_propaganda_modelo(
        self,
        titulo,
        tipo,
        assunto_email,
        corpo_email,
        corpo_whatsapp,
    ):
        titulo = (titulo or "").strip()[:120]
        if not titulo:
            return None
        tipo = (tipo or "ambos").strip().lower()
        if tipo not in ("email", "whatsapp", "ambos"):
            tipo = "ambos"
        return self._execute(
            "INSERT INTO propaganda_modelos "
            "(titulo, tipo, assunto_email, corpo_email, corpo_whatsapp) "
            "VALUES (%s,%s,%s,%s,%s)",
            (
                titulo,
                tipo,
                (assunto_email or "")[:255],
                corpo_email or "",
                corpo_whatsapp or "",
            ),
        )

    def remover_propaganda_modelo(self, mid):
        self._execute(
            "DELETE FROM propaganda_modelos WHERE id=%s",
            (int(mid),),
        )

    def propaganda_data_ultimo_envio(self, vendedor_id, cliente_id, canal):
        row = self._fetch_one(
            "SELECT MAX(criada_em) AS m FROM propaganda_envios "
            "WHERE vendedor_id=%s AND cliente_id=%s AND canal=%s",
            (int(vendedor_id), int(cliente_id), canal),
        )
        if not row:
            return None
        return row.get("m")

    def propaganda_whatsapp_enviados_hoje(self, vendedor_id):
        row = self._fetch_one(
            "SELECT COUNT(*) AS n FROM propaganda_envios "
            "WHERE vendedor_id=%s AND canal='whatsapp' "
            "AND DATE(criada_em) = date('now','localtime')",
            (int(vendedor_id),),
        )
        if not row:
            return 0
        return int(row.get("n") or 0)

    def propaganda_envios_mes_atual(self, vendedor_id):
        """Retorna envios do mês corrente para um vendedor: (cliente_id, canal, ultima)."""
        return self._fetch_all(
            "SELECT cliente_id, canal, MAX(criada_em) AS ultima "
            "FROM propaganda_envios "
            "WHERE vendedor_id=%s "
            "AND strftime('%Y', criada_em) = strftime('%Y','now','localtime') "
            "AND strftime('%m', criada_em) = strftime('%m','now','localtime') "
            "GROUP BY cliente_id, canal",
            (int(vendedor_id),),
        )

    # ── Treinamento I.A. ──────────────────────────────────────────────────

    def listar_treinamento_ia(self, tipo=None):
        if tipo and tipo in ("email", "whatsapp"):
            return self._fetch_all(
                "SELECT id, tipo, titulo, texto, created_at "
                "FROM propaganda_ia_treinamento WHERE tipo=%s ORDER BY id",
                (tipo,),
            )
        return self._fetch_all(
            "SELECT id, tipo, titulo, texto, created_at "
            "FROM propaganda_ia_treinamento ORDER BY id",
        )

    def adicionar_treinamento_ia(self, tipo, titulo, texto):
        tipo = (tipo or "").strip().lower()
        if tipo not in ("email", "whatsapp"):
            raise ValueError("Tipo deve ser 'email' ou 'whatsapp'.")
        return self._execute(
            "INSERT INTO propaganda_ia_treinamento (tipo, titulo, texto) "
            "VALUES (%s,%s,%s)",
            (tipo, (titulo or "").strip()[:120], (texto or "").strip()),
        )

    def remover_treinamento_ia(self, tid):
        self._execute(
            "DELETE FROM propaganda_ia_treinamento WHERE id=%s",
            (int(tid),),
        )

    def propaganda_registrar_envio(self, vendedor_id, cliente_id, canal):
        canal = (canal or "").strip().lower()
        if canal not in ("email", "whatsapp"):
            raise ValueError("canal inválido")
        ts = _dt.now().strftime("%Y-%m-%d %H:%M:%S")
        self._execute(
            "INSERT INTO propaganda_envios "
            "(vendedor_id, cliente_id, canal, criada_em) "
            "VALUES (%s,%s,%s,%s)",
            (int(vendedor_id), int(cliente_id), canal, ts),
        )
