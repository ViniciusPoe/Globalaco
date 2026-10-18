# -*- coding: utf-8 -*-
"""Persistência e árvore da página Categorias de produto."""

import logging
from tkinter import messagebox

from ui.grid_column_filter import grid_filtro_preparar_recarga

log = logging.getLogger(__name__)


class CategoriasProdutoCrudMixin:
    def _pcat_parent_id_atual(self):
        label = (self.pcat_parent_cb.get() or "").strip()
        mp = getattr(self, "_pcat_parent_label_to_id", {})
        if label not in mp:
            return None
        return mp[label]

    def _pcat_refill_parent_combo(self, exclude_ids: set | None = None):
        exclude_ids = exclude_ids or set()
        try:
            all_paths = self.db.categorias_produto_todos_caminhos()
        except Exception as e:
            log.error("Falha ao listar categorias (combo): %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar categorias:\n{e}")
            return
        mp: dict = {"(Raiz)": None}
        paths: list[tuple[str, int]] = []
        for rid, path in all_paths.items():
            if rid in exclude_ids:
                continue
            if not path:
                continue
            paths.append((path, rid))
        paths.sort(key=lambda x: x[0].lower())
        labels = ["(Raiz)"] + [p for p, _ in paths]
        for path, rid in paths:
            mp[path] = rid
        self._pcat_parent_label_to_id = mp
        self.pcat_parent_cb.configure(values=labels)

    def _pcat_carregar_arvore(self):
        if not hasattr(self, "pcat_tree"):
            return
        tree = self.pcat_tree
        grid_filtro_preparar_recarga(tree)
        try:
            rows = self.db.listar_todas_categorias_produto()
        except Exception as e:
            log.error("Falha ao listar categorias (árvore): %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar categorias:\n{e}")
            return
        by_parent: dict = {}
        for r in rows:
            p = r.get("parent_id")
            by_parent.setdefault(p, []).append(r)
        for lst in by_parent.values():
            lst.sort(key=lambda x: (x.get("ordem") or 0, (x.get("nome") or "").lower()))

        def walk(parent_key, parent_iid):
            for r in by_parent.get(parent_key, []):
                iid = str(r["id"])
                tree.insert(parent_iid, "end", iid=iid, text=r.get("nome") or "")
                walk(r["id"], iid)

        walk(None, "")
        if hasattr(self, "_prod_rebuild_categoria_ui_picker"):
            self._prod_rebuild_categoria_ui_picker()

    def _pcat_salvar(self):
        nome = self.pcat_nome_entry.get().strip()
        if not nome:
            messagebox.showwarning("Aviso", "Informe o nome da categoria.")
            return
        parent_id = self._pcat_parent_id_atual()

        try:
            if self.pcat_mode == "editar" and self.pcat_editing_id:
                ok, err = self.db.atualizar_categoria_produto(
                    self.pcat_editing_id,
                    nome,
                    parent_id,
                )
                if not ok:
                    messagebox.showwarning("Aviso", err or "Não foi possível salvar.")
                    return
                messagebox.showinfo("Sucesso", "Categoria atualizada.")
            else:
                self.db.adicionar_categoria_produto(nome, parent_id)
                messagebox.showinfo("Sucesso", "Categoria cadastrada.")
        except Exception as e:
            log.error("Falha ao salvar categoria: %s", e)
            messagebox.showerror("Erro", f"Falha ao salvar categoria:\n{e}")
            return

        self._pcat_carregar_arvore()
        self._pcat_encerrar_formulario()

    def _pcat_excluir(self):
        sel = self.pcat_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Aviso",
                "Selecione uma categoria na árvore para excluir.",
            )
            return
        cid = int(sel[0])
        try:
            row = self.db.obter_categoria_produto(cid)
        except Exception as e:
            log.error("Falha ao obter categoria %s: %s", cid, e)
            messagebox.showerror("Erro", f"Falha ao obter categoria:\n{e}")
            return
        if not row:
            return
        try:
            nfil = self.db.contar_filhos_categoria_produto(cid)
        except Exception as e:
            log.error("Falha ao contar filhos categoria %s: %s", cid, e)
            messagebox.showerror("Erro", f"Falha ao verificar subcategorias:\n{e}")
            return
        # Média 8: contar produtos que perderão categoria (esta + descendentes)
        ids_afetados = {cid} | self.db.categoria_produto_ids_descendentes(cid)
        total_produtos = 0
        for cid_aff in ids_afetados:
            try:
                total_produtos += self.db.contar_produtos_por_categoria(cid_aff)
            except Exception:
                pass

        msg = f"Excluir «{row.get('nome')}»?"
        if nfil:
            msg += f"\n({nfil} subcategoria(s) também serão removidas.)"
        if total_produtos:
            msg += (
                f"\n\nATENÇÃO: {total_produtos} produto(s) ficará(ão) sem categoria "
                "após esta exclusão."
            )
        if not messagebox.askyesno("Confirmação", msg):
            return
        try:
            self.db.remover_categoria_produto(cid)
        except Exception as e:
            log.error("Falha ao remover categoria %s: %s", cid, e)
            messagebox.showerror("Erro", f"Falha ao remover categoria:\n{e}")
            return
        self._pcat_encerrar_formulario()
        self._pcat_carregar_arvore()
        messagebox.showinfo("Sucesso", "Categoria removida.")
