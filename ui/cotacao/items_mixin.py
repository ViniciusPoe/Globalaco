# -*- coding: utf-8 -*-
"""Itens da cotação, tree, desconto e acréscimo."""

from datetime import datetime
from tkinter import messagebox

from ui.components import ScrollablePageShell
from ui.cotacao.item_tags import row_tags_for_item, tree_row_values
from utils import clear_entries, fmt_money, get_base_price, parse_float_strict


class CotacaoItemsMixin:
    def _coletar_dados_cotacao(self):
        dados = {
            "data": datetime.now().strftime("%d/%m/%Y"),
            "cnpj": self.cnpj_entry.get().strip(),
            "itens": self.cotacao_itens,
            "desconto_excecoes": list(self.desconto_excecoes),
            "acrescimo_excecoes": list(self.acrescimo_excecoes),
        }
        for k, e in self.client_fields.items():
            dados[k] = e.get().strip()
        for k, w in self.cond_fields.items():
            dados[k] = w.get().strip()
        if hasattr(self, "fornecedor_prioritario_cb"):
            dados["fornecedor_prioritario"] = (
                self.fornecedor_prioritario_cb.get() or ""
            )
        dados["vendedor"] = getattr(self, "vendedor_atual", "") or ""
        dados["planilha"] = getattr(self, "planilha_nome", "") or ""
        return dados

    def _adicionar_item(self):
        desc = self.prod_search.get().strip()
        if not desc:
            messagebox.showwarning("Aviso", "Informe a descrição do produto.")
            return
        try:
            qty = parse_float_strict(self.prod_qty.get())
            price = parse_float_strict(self.prod_price.get())
        except ValueError:
            messagebox.showwarning("Aviso", "Quantidade ou preço inválido.")
            return
        if qty <= 0:
            messagebox.showwarning("Aviso", "Quantidade deve ser maior que zero.")
            return
        if price < 0:
            messagebox.showwarning("Aviso", "Preço não pode ser negativo.")
            return
        if self.editando_item_idx is not None:
            item = self.cotacao_itens[self.editando_item_idx]
            item["quantidade"] = qty
            item["unidade"] = self.prod_unit.get()
            item["descricao"] = desc
            item["preco_unitario"] = price
            item["base_preco_unitario"] = price
            item["preco_total"] = round(qty * price, 2)
            if getattr(self, "_autocomplete_fornecedor", ""):
                item["fornecedor"] = self._autocomplete_fornecedor
                item["nome_produto"] = getattr(
                    self, "_autocomplete_nome_produto", ""
                )
                item["bitola"] = getattr(self, "_autocomplete_bitola", "")
            self.editando_item_idx = None
            self.btn_adicionar_item.configure(
                text="+ Adicionar", command=self._adicionar_item
            )
            self._atualizar_tree_itens()
            clear_entries(self.prod_search, self.prod_qty, self.prod_price)
            self.autocomplete_frame.grid_remove()
            ScrollablePageShell._clear_priority(self.autocomplete_listbox)
            messagebox.showinfo("Edição", "Item atualizado.")
            return
        fornecedor = getattr(self, "_autocomplete_fornecedor", "")
        nome_prod = getattr(self, "_autocomplete_nome_produto", "")
        bitola_prod = getattr(self, "_autocomplete_bitola", "")
        item = {
            "item_numero": len(self.cotacao_itens) + 1,
            "quantidade": qty,
            "unidade": self.prod_unit.get(),
            "descricao": desc,
            "preco_unitario": price,
            "preco_total": qty * price,
            "base_preco_unitario": price,
            "fornecedor": fornecedor,
            "nome_produto": nome_prod,
            "bitola": bitola_prod,
        }
        self.cotacao_itens.append(item)
        idx = len(self.cotacao_itens) - 1
        tag = row_tags_for_item(item, idx)
        self.items_tree.insert(
            "", "end", values=tree_row_values(item), tags=tag,
        )
        self._atualizar_total()
        clear_entries(self.prod_search, self.prod_qty, self.prod_price)
        self.autocomplete_frame.grid_remove()
        self._autocomplete_fornecedor = ""
        self._autocomplete_nome_produto = ""
        self._autocomplete_bitola = ""

    def _editar_item_cotacao(self):
        sel = self.items_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Aviso", "Selecione um item na tabela para editar."
            )
            return
        idx = self.items_tree.index(sel[0])
        if idx < 0 or idx >= len(self.cotacao_itens):
            return
        item = self.cotacao_itens[idx]
        clear_entries(self.prod_search, self.prod_qty, self.prod_price)
        self.prod_search.insert(0, item.get("descricao", ""))
        self.prod_qty.insert(
            0, f"{item['quantidade']:.2f}".replace(".", ",")
        )
        self.prod_unit.set(item.get("unidade", "UN"))
        self.prod_price.insert(
            0, f"{item['preco_unitario']:.2f}".replace(".", ",")
        )
        self.editando_item_idx = idx
        self.btn_adicionar_item.configure(
            text="Atualizar", command=self._adicionar_item
        )
        self.autocomplete_frame.grid_remove()

    def _remover_item(self):
        sel = self.items_tree.selection()
        if not sel:
            return
        idx = self.items_tree.index(sel[0])
        removido_num = self.cotacao_itens[idx]["item_numero"]
        self.items_tree.delete(sel[0])
        self.cotacao_itens.pop(idx)
        if self.editando_item_idx is not None:
            if self.editando_item_idx == idx:
                self.editando_item_idx = None
                self.btn_adicionar_item.configure(
                    text="+ Adicionar", command=self._adicionar_item
                )
            elif self.editando_item_idx > idx:
                self.editando_item_idx -= 1
        for i, item in enumerate(self.cotacao_itens, 1):
            item["item_numero"] = i
        # Reajustar exceções após remoção (remover item e renumerar)
        for attr in ("desconto_excecoes", "acrescimo_excecoes"):
            exc = getattr(self, attr)
            setattr(self, attr, {
                (n - 1) if n > removido_num else n
                for n in exc if n != removido_num
            })
        self._atualizar_tree_itens()
        self._atualizar_label_modificador("desconto")
        self._atualizar_label_modificador("acréscimo")

    def _atualizar_total(self):
        total = sum(i["preco_total"] for i in self.cotacao_itens)
        self.total_label.configure(text=f"Total: {fmt_money(total)}")

    def _atualizar_tree_itens(self):
        for row in self.items_tree.get_children():
            self.items_tree.delete(row)
        for idx, item in enumerate(self.cotacao_itens):
            tag = row_tags_for_item(item, idx)
            self.items_tree.insert(
                "", "end", values=tree_row_values(item), tags=tag,
            )
        self._atualizar_total()

    # ── Modificador genérico (desconto / acréscimo) ──────────────────────

    def _get_mod_config(self, tipo):
        """Retorna (entry, excecoes_set, label) para o tipo dado."""
        if tipo == "desconto":
            return (
                getattr(self, "desconto_pct_entry", None),
                self.desconto_excecoes,
                getattr(self, "desconto_excecoes_label", None),
            )
        return (
            getattr(self, "acrescimo_pct_entry", None),
            self.acrescimo_excecoes,
            getattr(self, "acrescimo_excecoes_label", None),
        )

    def _aplicar_modificador(self, tipo):
        """Aplica desconto ou acréscimo aos itens da cotação."""
        entry, excecoes, _ = self._get_mod_config(tipo)
        is_desconto = tipo == "desconto"

        txt = entry.get().strip().replace(",", ".") if entry else ""
        if not txt:
            messagebox.showwarning(
                "Aviso", f"Informe o percentual de {tipo} (ex: 1, 2 ou 3).",
            )
            return
        try:
            pct = float(txt)
        except ValueError:
            messagebox.showwarning("Aviso", "Percentual inválido.")
            return
        if is_desconto and (pct <= 0 or pct >= 100):
            messagebox.showwarning(
                "Aviso", "Informe um percentual entre 0 e 100 (ex: 1, 2, 3).",
            )
            return
        if not is_desconto and pct <= 0:
            messagebox.showwarning("Aviso", "Informe um percentual maior que 0.")
            return
        if not self.cotacao_itens:
            messagebox.showwarning(
                "Aviso", f"Adicione itens à cotação antes de aplicar {tipo}.",
            )
            return

        # Avisa se o modificador oposto já está ativo (entrada não vazia)
        outro_tipo = "acréscimo" if is_desconto else "desconto"
        outro_entry, _, _ = self._get_mod_config(outro_tipo)
        outro_txt = (outro_entry.get().strip() if outro_entry else "").replace(",", ".")
        if outro_txt:
            try:
                outro_pct = float(outro_txt)
            except ValueError:
                outro_pct = 0.0
            if outro_pct > 0:
                if not messagebox.askyesno(
                    "Atenção",
                    f"Já existe um {outro_tipo} de {outro_pct}% aplicado.\n\n"
                    f"Deseja aplicar {tipo} de {pct}% mesmo assim?\n"
                    f"(Os preços base serão usados como referência.)",
                ):
                    return

        fator = (1.0 - pct / 100.0) if is_desconto else (1.0 + pct / 100.0)
        for item in self.cotacao_itens:
            if item["item_numero"] in excecoes:
                continue
            base = get_base_price(item)
            item["preco_unitario"] = round(base * fator, 2)
            item["preco_total"] = round(
                item["preco_unitario"] * item["quantidade"], 2
            )
        self._atualizar_tree_itens()
        titulo = tipo.capitalize()
        messagebox.showinfo(
            titulo,
            f"{titulo} de {pct}% aplicado aos itens (exceto os marcados).",
        )

    def _limpar_modificador(self, tipo):
        """Remove desconto ou acréscimo, restaurando preços base."""
        entry, _, _ = self._get_mod_config(tipo)
        if not self.cotacao_itens:
            return
        for item in self.cotacao_itens:
            base = get_base_price(item)
            item["preco_unitario"] = base
            item["preco_total"] = round(base * item["quantidade"], 2)
        self._atualizar_tree_itens()
        if entry:
            entry.delete(0, "end")
        titulo = tipo.capitalize()
        messagebox.showinfo(titulo, f"{titulo} removido; preços restaurados.")

    def _excluir_itens_do_modificador(self, tipo):
        """Marca itens selecionados como exceção ao modificador."""
        _, excecoes, _ = self._get_mod_config(tipo)
        sel = self.items_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Aviso",
                f"Selecione na tabela o(s) item(ns) que NÃO devem receber {tipo}.",
            )
            return
        for item_id in sel:
            vals = self.items_tree.item(item_id, "values")
            if vals:
                try:
                    excecoes.add(int(vals[0]))
                except (ValueError, IndexError):
                    pass
        self._atualizar_label_modificador(tipo)
        messagebox.showinfo(
            "Exceções", f"Item(ns) marcado(s) para não receber {tipo}.",
        )

    def _limpar_excecoes_modificador(self, tipo):
        """Limpa todas as exceções do modificador."""
        _, excecoes, _ = self._get_mod_config(tipo)
        excecoes.clear()
        self._atualizar_label_modificador(tipo)
        messagebox.showinfo("Exceções", f"Lista de exceções de {tipo} limpa.")

    def _atualizar_label_modificador(self, tipo):
        """Atualiza o label de exceções do modificador."""
        _, excecoes, label = self._get_mod_config(tipo)
        if not label:
            return
        if not excecoes:
            label.configure(text="")
        else:
            nums = sorted(excecoes)
            label.configure(
                text=f"Itens sem {tipo}: {', '.join(map(str, nums))}"
            )

    # ── Wrappers públicos (chamados pelos botões da UI) ──────────────────

    def _aplicar_desconto(self):
        self._aplicar_modificador("desconto")

    def _limpar_desconto(self):
        self._limpar_modificador("desconto")

    def _excluir_itens_do_desconto(self):
        self._excluir_itens_do_modificador("desconto")

    def _limpar_excecoes_desconto(self):
        self._limpar_excecoes_modificador("desconto")

    def _atualizar_label_excecoes(self):
        self._atualizar_label_modificador("desconto")

    def _aplicar_acrescimo(self):
        self._aplicar_modificador("acréscimo")

    def _limpar_acrescimo(self):
        self._limpar_modificador("acréscimo")

    def _excluir_itens_do_acrescimo(self):
        self._excluir_itens_do_modificador("acréscimo")

    def _limpar_excecoes_acrescimo(self):
        self._limpar_excecoes_modificador("acréscimo")

    def _atualizar_label_excecoes_acrescimo(self):
        self._atualizar_label_modificador("acréscimo")
