# -*- coding: utf-8 -*-
"""Árvore de categorias de produto (tipo > subcategorias)."""


class DatabaseProdutoCategoriasRepoMixin:
    def listar_todas_categorias_produto(self):
        return self._fetch_all(
            "SELECT id, parent_id, nome, ordem FROM produto_categorias "
            "ORDER BY COALESCE(parent_id, 0), ordem ASC, nome ASC",
        )

    def listar_filhos_categoria_produto(self, parent_id):
        if parent_id is None:
            return self._fetch_all(
                "SELECT id, parent_id, nome, ordem FROM produto_categorias "
                "WHERE parent_id IS NULL ORDER BY ordem ASC, nome ASC",
            )
        return self._fetch_all(
            "SELECT id, parent_id, nome, ordem FROM produto_categorias "
            "WHERE parent_id=%s ORDER BY ordem ASC, nome ASC",
            (int(parent_id),),
        )

    def contar_filhos_categoria_produto(self, cat_id: int) -> int:
        row = self._fetch_one(
            "SELECT COUNT(*) AS n FROM produto_categorias WHERE parent_id=%s",
            (int(cat_id),),
        )
        if not row:
            return 0
        return int(row.get("n") or 0)

    def categoria_produto_tem_filhos(self, cat_id: int) -> bool:
        return self.contar_filhos_categoria_produto(cat_id) > 0

    def obter_categoria_produto(self, cat_id: int):
        return self._fetch_one(
            "SELECT id, parent_id, nome, ordem FROM produto_categorias WHERE id=%s",
            (int(cat_id),),
        )

    def _proxima_ordem_categoria_produto(self, parent_id):
        if parent_id is None:
            row = self._fetch_one(
                "SELECT COALESCE(MAX(ordem), -1) + 1 AS o FROM produto_categorias "
                "WHERE parent_id IS NULL",
            )
        else:
            row = self._fetch_one(
                "SELECT COALESCE(MAX(ordem), -1) + 1 AS o FROM produto_categorias "
                "WHERE parent_id=%s",
                (int(parent_id),),
            )
        return int(row["o"]) if row else 0

    def adicionar_categoria_produto(self, nome: str, parent_id=None):
        nome = (nome or "").strip()
        if not nome:
            return None
        ordem = self._proxima_ordem_categoria_produto(parent_id)
        pid = None if parent_id is None else int(parent_id)
        return self._execute(
            "INSERT INTO produto_categorias (parent_id, nome, ordem) VALUES (%s,%s,%s)",
            (pid, nome[:255], ordem),
        )

    def renomear_categoria_produto(self, cat_id: int, nome: str):
        nome = (nome or "").strip()
        if not nome:
            return False
        self._execute(
            "UPDATE produto_categorias SET nome=%s WHERE id=%s",
            (nome[:255], int(cat_id)),
        )
        return True

    def categoria_produto_ids_descendentes(self, cat_id: int) -> set[int]:
        """IDs de todas as subcategorias diretas ou indiretas (não inclui `cat_id`)."""
        raiz = int(cat_id)
        # Carrega toda a árvore em uma única query e percorre em memória.
        todas = self.listar_todas_categorias_produto()
        filhos_map: dict[int | None, list[int]] = {}
        for c in todas:
            pid = c.get("parent_id")
            pk = int(pid) if pid is not None else None
            filhos_map.setdefault(pk, []).append(int(c["id"]))

        out: set[int] = set()
        stack = [raiz]
        while stack:
            cur = stack.pop()
            for cid in filhos_map.get(cur, []):
                if cid not in out and cid != raiz:
                    out.add(cid)
                    stack.append(cid)
        return out

    def atualizar_categoria_produto(self, cat_id: int, nome: str, parent_id=None):
        """Atualiza nome e, se válido, o pai. Retorna (ok, mensagem_erro)."""
        nome = (nome or "").strip()
        if not nome:
            return False, "Informe o nome."
        cid = int(cat_id)
        row = self.obter_categoria_produto(cid)
        if not row:
            return False, "Categoria não encontrada."
        new_parent = None if parent_id is None else int(parent_id)
        if new_parent == cid:
            return False, "A categoria não pode ser pai dela mesma."
        desc = self.categoria_produto_ids_descendentes(cid)
        if new_parent is not None and new_parent in desc:
            return (
                False,
                "Não é possível colocar esta categoria dentro de uma subcategoria dela.",
            )
        op = row.get("parent_id")
        old_parent = None if op is None else int(op)
        if new_parent == old_parent:
            ordem = int(row.get("ordem") or 0)
        else:
            ordem = self._proxima_ordem_categoria_produto(new_parent)
        self._execute(
            "UPDATE produto_categorias SET nome=%s, parent_id=%s, ordem=%s WHERE id=%s",
            (nome[:255], new_parent, ordem, cid),
        )
        return True, ""

    def remover_categoria_produto(self, cat_id: int):
        self._execute("DELETE FROM produto_categorias WHERE id=%s", (int(cat_id),))

    def categoria_produto_caminho(self, cat_id: int | None) -> str:
        if not cat_id:
            return ""
        todos = self.categorias_produto_todos_caminhos()
        return todos.get(int(cat_id), "")

    def categorias_produto_todos_caminhos(self) -> dict[int, str]:
        """Retorna {cat_id: "Pai › Filho › Neto"} para TODAS as categorias.

        Uma única query, todo o cálculo é feito em memória.
        """
        todas = self.listar_todas_categorias_produto()
        por_id = {int(c["id"]): c for c in todas}
        cache: dict[int, str] = {}

        def _caminho(cid: int) -> str:
            if cid in cache:
                return cache[cid]
            partes: list[str] = []
            cur = cid
            seen: set[int] = set()
            while cur and cur not in seen:
                seen.add(cur)
                row = por_id.get(cur)
                if not row:
                    break
                partes.append((row.get("nome") or "").strip())
                p = row.get("parent_id")
                cur = int(p) if p is not None else 0
            path = " › ".join(reversed(partes))
            cache[cid] = path
            return path

        for cid in por_id:
            _caminho(cid)
        return cache

    def categoria_produto_valida_para_produto(self, cat_id: int | None) -> bool:
        """True se None (sem categoria) ou categoria folha (sem filhos)."""
        if cat_id is None:
            return True
        return not self.categoria_produto_tem_filhos(int(cat_id))
