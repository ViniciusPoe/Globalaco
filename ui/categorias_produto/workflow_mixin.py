# -*- coding: utf-8 -*-
"""Modos novo/editar e visibilidade do formulário de categorias."""

from tkinter import messagebox

from ui.components import mostrar_form_sem_encolher_lista, ocultar_form_restaurando_lista
from utils import clear_entries


class CategoriasProdutoWorkflowMixin:
    def _pcat_mostrar_form(self):
        mostrar_form_sem_encolher_lista(
            self.pcat_form_container,
            lista_frame=getattr(self, "pcat_lista_frame", None),
            page=getattr(self, "_produtos_page", None),
            pady=(0, 10),
        )

    def _pcat_ocultar_form(self):
        if hasattr(self, "pcat_form_container"):
            ocultar_form_restaurando_lista(
                self.pcat_form_container,
                lista_frame=getattr(self, "pcat_lista_frame", None),
                page=getattr(self, "_produtos_page", None),
            )

    def _pcat_encerrar_formulario(self):
        self.pcat_mode = "novo"
        self.pcat_editing_id = None
        self._pcat_reset_form()
        self._pcat_ocultar_form()

    def _pcat_reset_form(self):
        clear_entries(self.pcat_nome_entry)
        self._pcat_refill_parent_combo(exclude_ids=set())
        self.pcat_parent_cb.set("(Raiz)")
        if hasattr(self, "pcat_status_label"):
            self.pcat_status_label.configure(text="Clique em Novo para cadastrar")

    def _pcat_modo_novo(self):
        self.pcat_mode = "novo"
        self.pcat_editing_id = None
        self._pcat_reset_form()
        self.pcat_status_label.configure(text="Novo cadastro — preencha e salve")
        self._pcat_mostrar_form()

    def _pcat_modo_editar(self):
        sel = self.pcat_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Aviso",
                "Selecione uma categoria na árvore para editar.",
            )
            return
        cid = int(sel[0])
        row = self.db.obter_categoria_produto(cid)
        if not row:
            return

        self.pcat_mode = "editar"
        self.pcat_editing_id = cid
        clear_entries(self.pcat_nome_entry)
        self.pcat_nome_entry.insert(0, row.get("nome", "") or "")

        excl = {cid} | self.db.categoria_produto_ids_descendentes(cid)
        self._pcat_refill_parent_combo(exclude_ids=excl)

        p = row.get("parent_id")
        if p is None:
            self.pcat_parent_cb.set("(Raiz)")
        else:
            pid = int(p)
            path = self.db.categoria_produto_caminho(pid)
            label = path or str(pid)
            vals = list(self.pcat_parent_cb.cget("values"))
            if label not in vals:
                self.pcat_parent_cb.set("(Raiz)")
            else:
                self.pcat_parent_cb.set(label)

        self.pcat_status_label.configure(
            text=f"Editando (ID {cid}) — altere os dados e salve",
        )
        self._pcat_mostrar_form()

    def _pcat_cancelar(self):
        self._pcat_encerrar_formulario()
