# -*- coding: utf-8 -*-
"""Repositorio de transportadoras e cidades atendidas."""

import re

from sqlite_adapter import errors as mysql_errors

from database.common import _dt


def normalizar_lista_cidades(cidades) -> list[str]:
    """Normaliza lista de cidades, removendo vazios e duplicatas."""
    vistas: set[str] = set()
    saida: list[str] = []
    for cidade in cidades or []:
        txt = re.sub(r"\s+", " ", str(cidade or "").strip())
        if not txt:
            continue
        chave = txt.casefold()
        if chave in vistas:
            continue
        vistas.add(chave)
        saida.append(txt)
    return saida


class DatabaseTransportadorasRepoMixin:
    def listar_transportadoras(self):
        return self._fetch_all(
            "SELECT "
            "t.id, t.nome, t.cnpj, t.email, t.telefone, t.endereco, t.whatsapp, "
            "COALESCE((SELECT GROUP_CONCAT(cidade, ' | ') FROM "
            "(SELECT DISTINCT cidade FROM transportadora_cidades "
            "WHERE transportadora_id = t.id ORDER BY cidade)), '') "
            "AS cidades_entrega "
            "FROM transportadoras t "
            "ORDER BY t.id"
        )

    def listar_nomes_transportadoras(self):
        return self._fetch_column(
            "SELECT nome FROM transportadoras ORDER BY nome",
        )

    def obter_transportadora(self, transportadora_id):
        return self._fetch_one(
            "SELECT id, nome, cnpj, email, telefone, endereco, whatsapp "
            "FROM transportadoras WHERE id=%s",
            (transportadora_id,),
        )

    def listar_cidades_transportadora(self, transportadora_id):
        return self._fetch_column(
            "SELECT cidade FROM transportadora_cidades "
            "WHERE transportadora_id=%s ORDER BY cidade",
            (transportadora_id,),
        )

    def listar_cidades_transportadora_rows(self, transportadora_id):
        return self._fetch_all(
            "SELECT id, cidade FROM transportadora_cidades "
            "WHERE transportadora_id=%s ORDER BY cidade",
            (transportadora_id,),
        )

    def adicionar_transportadora(
        self,
        nome,
        cnpj="",
        email="",
        telefone="",
        endereco="",
        cidades_entrega=None,
        whatsapp="",
    ):
        cidades = normalizar_lista_cidades(cidades_entrega)
        with self._cursor(commit=True) as cur:
            cur.execute(
                "INSERT INTO transportadoras "
                "(nome, cnpj, email, telefone, endereco, whatsapp) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    (nome or "").strip(),
                    (cnpj or "").strip(),
                    (email or "").strip(),
                    (telefone or "").strip(),
                    (endereco or "").strip(),
                    (whatsapp or "").strip(),
                ),
            )
            tid = cur.lastrowid
            self._salvar_cidades_transportadora(cur, tid, cidades)
            return tid

    def atualizar_transportadora(
        self,
        transportadora_id,
        nome,
        cnpj="",
        email="",
        telefone="",
        endereco="",
        cidades_entrega=None,
        whatsapp="",
    ):
        cidades = normalizar_lista_cidades(cidades_entrega)
        with self._cursor(commit=True) as cur:
            cur.execute(
                "UPDATE transportadoras "
                "SET nome=%s, cnpj=%s, email=%s, telefone=%s, endereco=%s, whatsapp=%s "
                "WHERE id=%s",
                (
                    (nome or "").strip(),
                    (cnpj or "").strip(),
                    (email or "").strip(),
                    (telefone or "").strip(),
                    (endereco or "").strip(),
                    (whatsapp or "").strip(),
                    transportadora_id,
                ),
            )
            cur.execute(
                "DELETE FROM transportadora_cidades WHERE transportadora_id=%s",
                (transportadora_id,),
            )
            self._salvar_cidades_transportadora(cur, transportadora_id, cidades)

    def remover_transportadora(self, transportadora_id):
        self._execute("DELETE FROM transportadoras WHERE id=%s", (transportadora_id,))

    def buscar_transportadoras_por_cidade(self, cidade):
        termo = f"%{(cidade or '').strip()}%"
        return self._fetch_all(
            "SELECT "
            "t.id, t.nome, t.cnpj, t.email, t.telefone, t.endereco, t.whatsapp, "
            "COALESCE((SELECT GROUP_CONCAT(cidade, ' | ') FROM "
            "(SELECT DISTINCT cidade FROM transportadora_cidades "
            "WHERE transportadora_id = t.id ORDER BY cidade)), '') "
            "AS cidades_entrega "
            "FROM transportadoras t "
            "WHERE EXISTS (SELECT 1 FROM transportadora_cidades tcm "
            "WHERE tcm.transportadora_id = t.id "
            "AND unaccent(tcm.cidade) LIKE unaccent(%s)) "
            "ORDER BY t.nome",
            (termo,),
        )

    def adicionar_cidade_transportadora(self, transportadora_id, cidade):
        cidade = re.sub(r"\s+", " ", str(cidade or "").strip())
        if not cidade:
            return None
        try:
            return self._execute(
                "INSERT INTO transportadora_cidades (transportadora_id, cidade) "
                "VALUES (%s, %s)",
                (transportadora_id, cidade),
            )
        except mysql_errors.IntegrityError:
            raise ValueError(f"A cidade '{cidade}' já está cadastrada para esta transportadora.")

    def atualizar_cidade_transportadora(self, cidade_id, cidade):
        cidade = re.sub(r"\s+", " ", str(cidade or "").strip())
        self._execute(
            "UPDATE transportadora_cidades SET cidade=%s WHERE id=%s",
            (cidade, cidade_id),
        )

    def remover_cidade_transportadora(self, cidade_id):
        self._execute(
            "DELETE FROM transportadora_cidades WHERE id=%s",
            (cidade_id,),
        )

    def _salvar_cidades_transportadora(self, cursor, transportadora_id, cidades):
        for cidade in cidades:
            cursor.execute(
                "INSERT INTO transportadora_cidades (transportadora_id, cidade) "
                "VALUES (%s, %s)",
                (transportadora_id, cidade),
            )

    # --- Observações de transportadoras ---

    def adicionar_observacao_transportadora(self, transportadora_id, texto):
        with self._cursor(commit=True) as cur:
            cur.execute(
                "INSERT INTO transportadora_observacoes "
                "(transportadora_id, texto, created_at) VALUES (%s, %s, %s)",
                (transportadora_id, texto, _dt.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
            return cur.lastrowid

    def listar_observacoes_transportadora(self, transportadora_id):
        return self._fetch_all(
            "SELECT * FROM transportadora_observacoes WHERE transportadora_id=%s "
            "ORDER BY created_at DESC",
            (transportadora_id,),
        )

    def remover_observacao_transportadora(self, obs_id):
        self._execute("DELETE FROM transportadora_observacoes WHERE id=%s", (obs_id,))

    def ids_transportadoras_com_observacao(self):
        rows = self._fetch_all("SELECT DISTINCT transportadora_id FROM transportadora_observacoes")
        return {int(r["transportadora_id"]) for r in rows}
