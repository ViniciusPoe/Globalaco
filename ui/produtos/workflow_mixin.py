# -*- coding: utf-8 -*-
"""Modos novo/editar/múltipla, autocomplete e copiar produto."""

from tkinter import messagebox

from config import UNIDADES


class ProdutosWorkflowMixin:
    def _modo_novo_produto(self):
        self.prod_mode = "novo"
        self.prod_editing_id = None
        self._reset_produtos_form()
        self.prod_nome_label.configure(text="Nome do Produto:")
        if hasattr(self, "prod_nome_combo_multi"):
            self.prod_nome_combo_multi.grid_remove()
        self.prod_nome_entry.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        self.prod_nome_entry.configure(state="normal")
        if hasattr(self, "prod_step1_next_btn") and not self.prod_step1_next_btn.winfo_ismapped():
            self.prod_step1_next_btn.pack(side="right", padx=(5, 0))
        self._mostrar_form_produto()
        self.after(10, self.prod_nome_entry.focus_set)

    def _modo_editar_produto(self):
        sel = self.prod_tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um produto para editar.")
            return
        # Média 6: Treeview em modo extended permite múltipla seleção, mas
        # o formulário de edição suporta apenas um produto por vez.
        if len(sel) > 1:
            messagebox.showwarning(
                "Aviso",
                "Apenas um produto pode ser editado por vez.\n"
                "Somente o primeiro item selecionado será carregado.",
            )
        try:
            prod_id = int(sel[0])
        except (TypeError, ValueError):
            return
        produto = self.db.obter_produto(prod_id)
        if not produto:
            return
        self.prod_mode = "editar"
        self.prod_editing_id = prod_id
        self._reset_produtos_form()
        self.prod_nome_label.configure(text="Nome do Produto:")
        if hasattr(self, "prod_nome_combo_multi"):
            self.prod_nome_combo_multi.grid_remove()
        self.prod_nome_entry.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        self.prod_nome_entry.configure(state="normal")
        self.prod_nome_entry.insert(0, produto.get("nome_produto", ""))
        if hasattr(self, "prod_step1_next_btn") and not self.prod_step1_next_btn.winfo_ismapped():
            self.prod_step1_next_btn.pack(side="right", padx=(5, 0))
        self.prod_unidade_cb.set(produto.get("unidade", "UN") or "UN")
        forn = (produto.get("fornecedor") or "").strip()
        nomes_f = self.db.listar_nomes_fornecedores()
        if forn and forn in nomes_f:
            self.prod_fornecedor_cb.set(forn)
        elif nomes_f:
            self.prod_fornecedor_cb.set(nomes_f[0])
        self._prod_aplicar_categoria_do_produto(produto)
        bitola_atual = produto.get("bitola", "")
        is_reducao = " x " in (bitola_atual or "")
        if is_reducao:
            for cb in self.prod_bitola_checks:
                cb.deselect()
            if getattr(self, "prod_sem_bitola_cb", None):
                self.prod_sem_bitola_cb.deselect()
            self._preparar_passo_precos(
                bitola_preco_map={bitola_atual: produto.get("preco_unitario", 0.0)},
            )
        else:
            for cb in self.prod_bitola_checks:
                if cb.cget("text") == bitola_atual:
                    cb.select()
                else:
                    cb.deselect()
            if getattr(self, "prod_sem_bitola_cb", None):
                if bitola_atual == "" or bitola_atual is None:
                    self.prod_sem_bitola_cb.select()
                else:
                    self.prod_sem_bitola_cb.deselect()
            self._preparar_passo_precos(
                preco_inicial=produto.get("preco_unitario", 0.0),
            )
        self._mostrar_form_produto()
        self.after(10, self.prod_nome_entry.focus_set)

    def _modo_alteracao_multipla(self):
        self.prod_mode = "multi"
        self.prod_editing_id = None
        self._reset_produtos_form()
        self.prod_nome_label.configure(
            text="Nome e Representante (selecione para alteração múltipla):",
        )
        produtos = self.db.listar_produtos()
        pares_nome_forn = sorted(
            set(
                (p.get("nome_produto", "").strip(), p.get("fornecedor", "") or "")
                for p in produtos
                if (p.get("nome_produto") or "").strip()
            ),
            key=lambda x: (x[0], x[1]),
        )
        valores_combo = [f"{n} | {f}" for n, f in pares_nome_forn]
        self._multi_all_values = valores_combo
        self.prod_nome_entry.grid_remove()
        self.prod_nome_combo_multi.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        self.prod_unidade_cb.configure(values=UNIDADES)
        self._mostrar_form_produto()
        if hasattr(self, "prod_step1_next_btn") and self.prod_step1_next_btn.winfo_ismapped():
            self.prod_step1_next_btn.pack_forget()
        if valores_combo:
            self._multi_show_suggestions(valores_combo)

    def _cancelar_operacao_produto(self):
        self.prod_mode = "novo"
        self.prod_editing_id = None
        self._reset_produtos_form()
        self._ocultar_form_produto()

    def _on_multi_nome_select(self, event=None):
        if not hasattr(self, "prod_nome_combo_multi"):
            return
        if isinstance(event, str):
            valor = event.strip()
        else:
            valor = self.prod_nome_combo_multi.get().strip()
        if not valor or " | " not in valor:
            self._limpar_bitolas()
            if hasattr(self, "prod_step2"):
                for w in self.prod_step2.winfo_children():
                    w.destroy()
            self.prod_preco_entries = {}
            self._multi_prod_ids = {}
            return
        nome, fornecedor = valor.split(" | ", 1)
        nome = nome.strip()
        fornecedor = fornecedor.strip()
        if hasattr(self, "prod_fornecedor_cb"):
            nomes_f = self.db.listar_nomes_fornecedores()
            if fornecedor in nomes_f:
                self.prod_fornecedor_cb.set(fornecedor)
            elif nomes_f:
                self.prod_fornecedor_cb.set(nomes_f[0])
        self.prod_nome_entry.delete(0, "end")
        self.prod_nome_entry.insert(0, nome)
        # Guardar o nome original para detectar alteração em _salvar_produtos
        self._multi_nome_original = nome
        # Média 10: usar buscar_produtos para evitar carregar toda a tabela
        try:
            candidatos = self.db.buscar_produtos(nome)
        except Exception:
            candidatos = self.db.listar_produtos()
        selecionados = [
            p for p in candidatos
            if (p.get("nome_produto") or "").strip() == nome
            and ((p.get("fornecedor") or "") or "") == fornecedor
        ]
        if not selecionados:
            return
        unidades_brutas = [(p.get("unidade", "UN") or "UN") for p in selecionados]
        unidades_unicas = list(dict.fromkeys(unidades_brutas))
        unidades_disponiveis = list(UNIDADES)
        for unidade in unidades_unicas:
            if unidade not in unidades_disponiveis:
                unidades_disponiveis.append(unidade)
        self.prod_unidade_cb.configure(values=unidades_disponiveis)
        unidade_atual = (
            unidades_unicas[0]
            if len(unidades_unicas) == 1
            else (unidades_brutas[0] if unidades_brutas else "UN")
        )
        self.prod_unidade_cb.set(unidade_atual or "UN")

        categorias_brutas = []
        for produto in selecionados:
            categoria_id = produto.get("categoria_id")
            if categoria_id in (None, "", 0):
                categorias_brutas.append(None)
                continue
            try:
                categorias_brutas.append(int(categoria_id))
            except (TypeError, ValueError):
                categorias_brutas.append(None)
        categorias_unicas = set(categorias_brutas)
        if len(categorias_unicas) == 1:
            categoria_unica = categorias_brutas[0]
            if categoria_unica is None:
                self._prod_cat_limpar()
            else:
                self._prod_aplicar_categoria_do_produto(
                    {"categoria_id": categoria_unica},
                )
        else:
            self._prod_cat_limpar()

        self._limpar_bitolas()
        tem_reducao = any(" x " in (p.get("bitola", "") or "") for p in selecionados)
        bitola_preco_map = {}
        ids_por_bitola = {}
        if tem_reducao:
            for p in selecionados:
                bitola = p.get("bitola", "") or ""
                if " x " in bitola:
                    maior = bitola.split(" x ")[0].strip()
                else:
                    maior = bitola
                if maior not in bitola_preco_map:
                    bitola_preco_map[maior] = p.get("preco_unitario", 0.0)
                ids_por_bitola.setdefault(maior, []).append(p["id"])
            self._multi_reducao = True
        else:
            for p in selecionados:
                bitola = p.get("bitola", "") or ""
                bitola_preco_map[bitola] = p.get("preco_unitario", 0.0)
                ids_por_bitola.setdefault(bitola, []).append(p["id"])
            self._multi_reducao = False
        for cb in self.prod_bitola_checks:
            if cb.cget("text") in bitola_preco_map:
                cb.select()
            else:
                cb.deselect()
        if getattr(self, "prod_sem_bitola_cb", None):
            if "" in bitola_preco_map:
                self.prod_sem_bitola_cb.select()
            else:
                self.prod_sem_bitola_cb.deselect()
        self._multi_prod_ids = ids_por_bitola
        self._preparar_passo_precos(bitola_preco_map=bitola_preco_map)

    def _on_multi_search(self, event=None):
        termo = self.prod_nome_combo_multi.get().strip().lower()
        if not termo:
            self._multi_show_suggestions(self._multi_all_values)
            return
        filtradas = [v for v in self._multi_all_values if termo in v.lower()]
        self._multi_show_suggestions(filtradas)

    def _multi_show_suggestions(self, valores):
        self._multi_autocomplete_listbox.delete(0, "end")
        for v in valores:
            self._multi_autocomplete_listbox.insert("end", v)
        if valores:
            self._multi_autocomplete_frame.grid(
                row=1, column=1, sticky="ew", padx=(10, 0), pady=(2, 0),
            )
        else:
            self._multi_autocomplete_frame.grid_remove()

    def _on_multi_autocomplete_select(self, event=None):
        sel = self._multi_autocomplete_listbox.curselection()
        if not sel:
            return
        valor = self._multi_autocomplete_listbox.get(sel[0])
        self.prod_nome_combo_multi.delete(0, "end")
        self.prod_nome_combo_multi.insert(0, valor)
        self._multi_autocomplete_frame.grid_remove()
        self._on_multi_nome_select(valor)

    def _on_multi_autocomplete_hover(self, event):
        if not self._multi_autocomplete_listbox.size():
            return
        index = self._multi_autocomplete_listbox.nearest(event.y)
        if index < 0:
            return
        self._multi_autocomplete_listbox.selection_clear(0, "end")
        self._multi_autocomplete_listbox.selection_set(index)

    def _on_unidade_change(self, choice: str):
        if self.prod_mode != "multi":
            return

    def _get_fornecedor_atual(self):
        if not hasattr(self, "prod_fornecedor_cb"):
            return ""
        return (self.prod_fornecedor_cb.get() or "").strip()

    def _copiar_produto(self):
        sel = self.prod_tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um produto para copiar.")
            return
        try:
            prod_id = int(sel[0])
        except (TypeError, ValueError):
            return
        produto = self.db.obter_produto(prod_id)
        if not produto:
            return
        self.prod_mode = "novo"
        self.prod_editing_id = None
        self._reset_produtos_form()
        self.prod_nome_label.configure(text="Nome do Produto:")
        if hasattr(self, "prod_nome_combo_multi"):
            self.prod_nome_combo_multi.grid_remove()
        self.prod_nome_entry.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        self.prod_nome_entry.configure(state="normal")
        self.prod_nome_entry.insert(0, produto.get("nome_produto", ""))
        self.prod_unidade_cb.set(produto.get("unidade") or "UN")
        forn = (produto.get("fornecedor") or "").strip()
        nomes_f = self.db.listar_nomes_fornecedores()
        if forn and forn in nomes_f:
            self.prod_fornecedor_cb.set(forn)
        elif nomes_f:
            self.prod_fornecedor_cb.set(nomes_f[0])
        self._prod_aplicar_categoria_do_produto(produto)
        bitola_atual = produto.get("bitola", "")
        is_reducao = " x " in (bitola_atual or "")
        if is_reducao:
            # Produto de redução: nenhum checkbox corresponde ao par "A x B".
            # Pré-selecionar as duas bitolas componentes para que o formulário
            # fique em estado válido e o usuário possa salvar uma cópia.
            partes = [p.strip() for p in bitola_atual.split(" x ", 1)]
            for cb in self.prod_bitola_checks:
                if cb.cget("text") in partes:
                    cb.select()
                else:
                    cb.deselect()
            if getattr(self, "prod_sem_bitola_cb", None):
                self.prod_sem_bitola_cb.deselect()
            # Acionar lógica de redução simples se exatamente 2 componentes
            if (
                len(partes) == 2
                and getattr(self, "prod_reducao_simples_check", None)
            ):
                self.prod_reducao_simples_check.configure(state="normal")
                self.prod_reducao_simples_check.select()
                self._on_reducao_simples_toggle()
        else:
            for cb in self.prod_bitola_checks:
                if cb.cget("text") == bitola_atual:
                    cb.select()
                else:
                    cb.deselect()
            if getattr(self, "prod_sem_bitola_cb", None):
                if bitola_atual == "" or bitola_atual is None:
                    self.prod_sem_bitola_cb.select()
                else:
                    self.prod_sem_bitola_cb.deselect()
        self._mostrar_form_produto()
        self._preparar_passo_precos(
            bitola_preco_map={bitola_atual or "": produto.get("preco_unitario", 0.0)},
        )
        self.after(10, self.prod_nome_entry.focus_set)
        messagebox.showinfo(
            "Copiar",
            "Dados do produto foram colocados no cadastro. Altere o nome "
            "(ou outros campos) e salve para criar um novo produto.",
        )
