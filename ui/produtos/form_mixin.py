# -*- coding: utf-8 -*-
"""Visibilidade do formulário, reset e lógica de bitolas."""

from config import FORNECEDOR_PADRAO


class ProdutosFormMixin:
    def _mostrar_form_produto(self):
        if hasattr(self, "prod_form_container"):
            # Congela altura da grid para que não encolha ao abrir o form
            if hasattr(self, "prod_lista_frame"):
                self.update_idletasks()
                h = self.prod_lista_frame.winfo_height()
                if h > 1:
                    self.prod_lista_frame.configure(height=h)
                    self.prod_lista_frame.pack_propagate(False)
                self.prod_form_container.pack_forget()
                self.prod_form_container.pack(
                    fill="x", pady=(0, 15), before=self.prod_lista_frame,
                )
            elif not self.prod_form_container.winfo_ismapped():
                self.prod_form_container.pack(fill="x", pady=(0, 15))
            # Força recálculo do scroll da página
            page = getattr(self, "_produtos_page", None)
            if page:
                shell = getattr(page, "_scroll_shell", None)
                if shell:
                    shell._schedule_sync()

    def _ocultar_form_produto(self):
        if hasattr(self, "prod_form_container"):
            try:
                if self.prod_form_container.winfo_manager() == "pack":
                    self.prod_form_container.pack_forget()
            except Exception:
                pass
        # Descongela grid para expandir livremente com o viewport
        if hasattr(self, "prod_lista_frame"):
            self.prod_lista_frame.pack_propagate(True)
        # Força recálculo do scroll da página
        page = getattr(self, "_produtos_page", None)
        if page:
            shell = getattr(page, "_scroll_shell", None)
            if shell:
                shell._schedule_sync()

    def _reset_produtos_form(self):
        if hasattr(self, "prod_nome_combo_multi"):
            self.prod_nome_combo_multi.delete(0, "end")
            self.prod_nome_combo_multi.grid_remove()
        if hasattr(self, "_multi_autocomplete_frame"):
            self._multi_autocomplete_frame.grid_remove()
        if hasattr(self, "prod_nome_entry"):
            self.prod_nome_entry.delete(0, "end")
        if hasattr(self, "prod_unidade_cb"):
            self.prod_unidade_cb.set("UN")
        if hasattr(self, "prod_fornecedor_cb"):
            nomes = sorted(self.db.listar_nomes_fornecedores())
            self.prod_fornecedor_cb.configure(values=nomes)
            if FORNECEDOR_PADRAO in nomes:
                self.prod_fornecedor_cb.set(FORNECEDOR_PADRAO)
            elif nomes:
                self.prod_fornecedor_cb.set(nomes[0])
        self._limpar_bitolas()
        if getattr(self, "prod_reducao_check", None):
            self.prod_reducao_check.deselect()
            self.prod_reducao_check.configure(state="normal")
        if getattr(self, "prod_reducao_simples_check", None):
            self.prod_reducao_simples_check.deselect()
            self.prod_reducao_simples_check.configure(state="disabled")
        if hasattr(self, "prod_step2"):
            for w in self.prod_step2.winfo_children():
                w.destroy()
        self.prod_preco_entries = {}
        self._multi_prod_ids = {}
        if hasattr(self, "_prod_cat_limpar"):
            self._prod_cat_limpar()

    def _selecionar_todas_bitolas(self):
        for cb in self.prod_bitola_checks:
            cb.select()
        self._on_bitola_selection_change()

    def _limpar_bitolas(self):
        if getattr(self, "prod_sem_bitola_cb", None):
            self.prod_sem_bitola_cb.deselect()
            self.prod_sem_bitola_cb.configure(state="normal")
        for cb in self.prod_bitola_checks:
            cb.deselect()
            cb.configure(state="normal")
        if getattr(self, "prod_reducao_check", None):
            self.prod_reducao_check.configure(state="normal")
        if getattr(self, "prod_reducao_simples_check", None):
            self.prod_reducao_simples_check.deselect()
            self.prod_reducao_simples_check.configure(state="disabled")

    def _contar_bitolas_selecionadas(self):
        return sum(1 for cb in self.prod_bitola_checks if cb.get())

    def _on_bitola_selection_change(self):
        n = self._contar_bitolas_selecionadas()
        sem_cb = getattr(self, "prod_sem_bitola_cb", None)
        if sem_cb:
            if n > 0:
                sem_cb.deselect()
                sem_cb.configure(state="disabled")
            else:
                sem_cb.configure(state="normal")
        if n == 2:
            if not self.prod_reducao_check.get():
                self.prod_reducao_simples_check.configure(state="normal")
        else:
            self.prod_reducao_simples_check.deselect()
            self.prod_reducao_simples_check.configure(state="disabled")
            if getattr(self, "prod_reducao_check", None):
                self.prod_reducao_check.configure(state="normal")

    def _on_sem_bitola_toggle(self):
        sem = self.prod_sem_bitola_cb.get()
        for cb in self.prod_bitola_checks:
            if sem:
                cb.deselect()
                cb.configure(state="disabled")
            else:
                cb.configure(state="normal")
        if sem:
            self.prod_reducao_check.deselect()
            self.prod_reducao_check.configure(state="disabled")
            self.prod_reducao_simples_check.deselect()
            self.prod_reducao_simples_check.configure(state="disabled")
        else:
            self.prod_reducao_check.configure(state="normal")

    def _on_reducao_completa_toggle(self):
        if self.prod_reducao_check.get():
            self.prod_reducao_simples_check.deselect()
            self.prod_reducao_simples_check.configure(state="disabled")
        else:
            if self._contar_bitolas_selecionadas() == 2:
                self.prod_reducao_simples_check.configure(state="normal")

    def _on_reducao_simples_toggle(self):
        if self.prod_reducao_simples_check.get():
            self.prod_reducao_check.deselect()
            self.prod_reducao_check.configure(state="disabled")
        else:
            self.prod_reducao_check.configure(state="normal")
