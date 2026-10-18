# -*- coding: utf-8 -*-
"""Repositório de fornecedores, nomenclaturas e seções."""

import json

from database.common import _dt


class DatabaseFornecedoresRepoMixin:
    def listar_fornecedores(self):
        return self._fetch_all("SELECT id, nome, telefone, email, whatsapp FROM fornecedores ORDER BY id")

    def listar_nomes_fornecedores(self):
        return self._fetch_column("SELECT nome FROM fornecedores ORDER BY nome")

    def obter_fornecedor_por_id(self, fid):
        return self._fetch_one(
            "SELECT id, nome, telefone, email, whatsapp FROM fornecedores WHERE id=%s",
            (fid,),
        )

    def adicionar_fornecedor(self, nome, telefone="", email="", whatsapp=""):
        """Adiciona fornecedor. Retorna lastrowid ou None se já existe/nome vazio.

        Usa INSERT IGNORE: duplicatas (mesmo nome) retornam None sem erro.
        """
        nome = (nome or "").strip()
        if not nome:
            return None
        rid = self._execute(
            "INSERT OR IGNORE INTO fornecedores (nome, telefone, email, whatsapp) VALUES (%s, %s, %s, %s)",
            (nome.upper(), (telefone or "").strip(), (email or "").strip(), (whatsapp or "").strip()),
        )
        return rid if rid else None

    def atualizar_fornecedor_telefone(self, fid, telefone):
        self._execute(
            "UPDATE fornecedores SET telefone=%s WHERE id=%s",
            (telefone.strip(), fid),
        )

    def atualizar_fornecedor(self, fid, nome, telefone="", email="", whatsapp=""):
        """Atualiza nome, telefone, email e whatsapp.

        Se o nome mudar, sincroniza a coluna produtos.fornecedor.
        Retorna (True, None) ou (False, mensagem_erro).
        """
        nome = (nome or "").strip().upper()
        telefone = (telefone or "").strip()
        email = (email or "").strip()
        whatsapp = (whatsapp or "").strip()
        if not nome:
            return False, "Nome não pode ficar vazio."
        with self._cursor(commit=True) as cur:
            cur.execute("SELECT nome FROM fornecedores WHERE id=%s", (fid,))
            row = cur.fetchone()
            if not row:
                return False, "Registro não encontrado."
            old_nome = row[0]
            if old_nome != nome:
                cur.execute(
                    "SELECT id FROM fornecedores WHERE nome=%s AND id<>%s",
                    (nome, fid),
                )
                if cur.fetchone():
                    return False, "Já existe um registro com esse nome."
                cur.execute(
                    "UPDATE produtos SET fornecedor=%s "
                    "WHERE TRIM(COALESCE(fornecedor,'')) = %s",
                    (nome, old_nome),
                )
            cur.execute(
                "UPDATE fornecedores SET nome=%s, telefone=%s, email=%s, whatsapp=%s WHERE id=%s",
                (nome, telefone, email, whatsapp, fid),
            )
        return True, None

    def remover_fornecedor(self, id):
        """Remove fornecedor. Retorna (True, None) ou (False, mensagem_erro).

        Usa padrão (ok, msg) pois remoção pode falhar por regra de negócio
        (ex: fornecedor com produtos vinculados).
        """
        with self._cursor(commit=True) as cur:
            cur.execute("SELECT nome FROM fornecedores WHERE id=%s", (id,))
            row = cur.fetchone()
            if not row:
                return False, "Registro não encontrado."
            nome = row[0]
            cur.execute(
                "SELECT COUNT(*) FROM produtos WHERE TRIM(COALESCE(fornecedor,''))=%s",
                (nome,),
            )
            (n,) = cur.fetchone()
            if n > 0:
                return False, (
                    f"Existem {n} produto(s) vinculados a este fornecedor."
                    " Altere ou exclua os produtos antes de remover."
                )
            cur.execute("DELETE FROM fornecedores WHERE id=%s", (id,))
            return True, None

    def listar_cadastro_fornecedores(self):
        return self._fetch_all("SELECT * FROM cadastro_fornecedores ORDER BY id")

    def obter_cadastro_fornecedor(self, fid):
        return self._fetch_one("SELECT * FROM cadastro_fornecedores WHERE id=%s", (fid,))

    def adicionar_cadastro_fornecedor(self, nome, telefone="", email="", whatsapp=""):
        return self._execute(
            "INSERT INTO cadastro_fornecedores (nome, telefone, email, whatsapp) VALUES (%s, %s, %s, %s)",
            (nome.strip().upper(), (telefone or "").strip(), (email or "").strip(), (whatsapp or "").strip()),
        )

    def atualizar_cadastro_fornecedor(self, fid, nome, telefone, email="", whatsapp=""):
        self._execute(
            "UPDATE cadastro_fornecedores SET nome=%s, telefone=%s, email=%s, whatsapp=%s WHERE id=%s",
            (nome.strip().upper(), (telefone or "").strip(), (email or "").strip(), (whatsapp or "").strip(), fid),
        )

    def remover_cadastro_fornecedor(self, fid):
        self._execute("DELETE FROM cadastro_fornecedores WHERE id=%s", (fid,))

    def listar_produtos_fornecedor(self, fornecedor_id):
        return self._fetch_all(
            "SELECT * FROM cadastro_fornecedor_produtos WHERE fornecedor_id=%s ORDER BY id",
            (fornecedor_id,),
        )

    def adicionar_produto_fornecedor(self, fornecedor_id, descricao):
        return self._execute(
            "INSERT INTO cadastro_fornecedor_produtos (fornecedor_id, descricao) VALUES (%s, %s)",
            (fornecedor_id, descricao.strip()),
        )

    def atualizar_produto_fornecedor(self, prod_id, descricao):
        self._execute(
            "UPDATE cadastro_fornecedor_produtos SET descricao=%s WHERE id=%s",
            (descricao.strip(), prod_id),
        )

    def remover_produto_fornecedor(self, prod_id):
        self._execute("DELETE FROM cadastro_fornecedor_produtos WHERE id=%s", (prod_id,))

    # --- Observações de representantes (tabela fornecedores) ---

    def adicionar_observacao_fornecedor(self, fornecedor_id, texto):
        with self._cursor(commit=True) as cur:
            cur.execute(
                "INSERT INTO fornecedor_observacoes "
                "(fornecedor_id, texto, created_at) VALUES (%s, %s, %s)",
                (fornecedor_id, texto, _dt.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
            return cur.lastrowid

    def listar_observacoes_fornecedor(self, fornecedor_id):
        return self._fetch_all(
            "SELECT * FROM fornecedor_observacoes WHERE fornecedor_id=%s "
            "ORDER BY created_at DESC",
            (fornecedor_id,),
        )

    def remover_observacao_fornecedor(self, obs_id):
        self._execute("DELETE FROM fornecedor_observacoes WHERE id=%s", (obs_id,))

    def ids_fornecedores_com_observacao(self):
        rows = self._fetch_all("SELECT DISTINCT fornecedor_id FROM fornecedor_observacoes")
        return {int(r["fornecedor_id"]) for r in rows}

    # --- Observações de cadastro de fornecedores ---

    def adicionar_observacao_cadastro_fornecedor(self, cadastro_fornecedor_id, texto):
        with self._cursor(commit=True) as cur:
            cur.execute(
                "INSERT INTO cadastro_fornecedor_observacoes "
                "(cadastro_fornecedor_id, texto, created_at) VALUES (%s, %s, %s)",
                (cadastro_fornecedor_id, texto, _dt.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
            return cur.lastrowid

    def listar_observacoes_cadastro_fornecedor(self, cadastro_fornecedor_id):
        return self._fetch_all(
            "SELECT * FROM cadastro_fornecedor_observacoes WHERE cadastro_fornecedor_id=%s "
            "ORDER BY created_at DESC",
            (cadastro_fornecedor_id,),
        )

    def remover_observacao_cadastro_fornecedor(self, obs_id):
        self._execute("DELETE FROM cadastro_fornecedor_observacoes WHERE id=%s", (obs_id,))

    def ids_cadastro_fornecedores_com_observacao(self):
        rows = self._fetch_all("SELECT DISTINCT cadastro_fornecedor_id FROM cadastro_fornecedor_observacoes")
        return {int(r["cadastro_fornecedor_id"]) for r in rows}

    # --- Nomenclaturas ---

    def listar_nomenclaturas(self):
        return self._fetch_all("SELECT termo, reconhecer_como FROM nomenclaturas ORDER BY termo")

    def adicionar_nomenclatura(self, termo, reconhecer_como):
        self._execute(
            "INSERT INTO nomenclaturas (termo, reconhecer_como) VALUES (%s, %s)"
            " ON CONFLICT(termo) DO UPDATE SET"
            " reconhecer_como=excluded.reconhecer_como",
            (termo.strip().lower(), reconhecer_como.strip()),
        )

    def remover_nomenclatura(self, termo):
        self._execute(
            "DELETE FROM nomenclaturas WHERE termo=%s",
            (termo.strip().lower(),),
        )

    def salvar_secao(self, chave, dados):
        payload = json.dumps(dados)
        self._execute(
            "INSERT INTO cotacao_secoes (chave, dados) VALUES (%s, %s)"
            " ON CONFLICT(chave) DO UPDATE SET dados=excluded.dados,"
            " atualizada_em=datetime('now','localtime')",
            (chave, payload),
        )

    def carregar_secao(self, chave):
        with self._cursor() as cur:
            cur.execute("SELECT dados FROM cotacao_secoes WHERE chave=%s", (chave,))
            row = cur.fetchone()
            if not row:
                return None
            try:
                return json.loads(row[0])
            except (json.JSONDecodeError, TypeError):
                return None

    def remover_secao(self, chave):
        self._execute("DELETE FROM cotacao_secoes WHERE chave=%s", (chave,))
