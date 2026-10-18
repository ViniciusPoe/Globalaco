# -*- coding: utf-8 -*-
"""Lista, filtro, salvar e excluir produtos."""

import logging
from tkinter import messagebox

from config import BITOLAS
from ui.grid_column_filter import grid_filtro_preparar_recarga
from utils import fmt_money, parse_float_strict

log = logging.getLogger(__name__)


class ProdutosCrudMixin:

    @staticmethod
    def _categoria_display(caminho: str) -> str:
        """Exibe categoria de forma compacta: 'Pai › Filho' ou '… › Pai › Filho'."""
        if not caminho:
            return ""
        partes = caminho.split(" › ")
        if len(partes) <= 2:
            return caminho
        return f"… › {partes[-2]} › {partes[-1]}"

    def _carregar_produtos(self):
        if not hasattr(self, "prod_tree"):
            return
        grid_filtro_preparar_recarga(self.prod_tree)
        try:
            produtos = self.db.listar_produtos()
        except Exception as e:
            log.error("Falha ao listar produtos: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar produtos:\n{e}")
            return
        # Uma única query para todos os caminhos de categoria
        try:
            cat_cache = self.db.categorias_produto_todos_caminhos()
        except Exception:
            cat_cache = {}
        # Mapeamento display → caminho completo para tooltip
        self.prod_tree._cat_full_paths = {}
        for idx, p in enumerate(produtos):
            row_tag = "even" if (idx % 2 == 0) else "odd"
            cat_id = p.get("categoria_id")
            full_path = cat_cache.get(int(cat_id), "") if cat_id else ""
            cat_txt = self._categoria_display(full_path)
            if cat_txt and cat_txt != full_path:
                self.prod_tree._cat_full_paths[cat_txt] = full_path
            self.prod_tree.insert(
                "",
                "end",
                iid=str(p["id"]),
                values=(
                    idx + 1,
                    p["nome_produto"],
                    cat_txt,
                    p.get("bitola", ""),
                    p.get("unidade", ""),
                    p.get("fornecedor", ""),
                    fmt_money(p.get("preco_unitario", 0.0)),
                ),
                tags=(row_tag,),
            )

    def _on_produto_select(self, event=None):
        sel = self.prod_tree.selection()
        if not sel:
            self.prod_editing_id = None
            return
        try:
            self.prod_editing_id = int(sel[0])
        except (TypeError, ValueError):
            self.prod_editing_id = None

    def _salvar_produtos(self):
        cat_id = getattr(self, "prod_categoria_id", None)
        if self.prod_mode != "multi" and cat_id is not None:
            if not self.db.categoria_produto_valida_para_produto(cat_id):
                messagebox.showwarning(
                    "Categoria",
                    "Selecione uma categoria final (sem subcategorias). "
                    "Se ela ganhou filhos depois, escolha uma subcategoria.",
                )
                return
        nome = (
            self.prod_nome_entry.get().strip()
            if hasattr(self, "prod_nome_entry")
            else ""
        )
        unidade = (
            self.prod_unidade_cb.get().strip()
            if hasattr(self, "prod_unidade_cb")
            else "UN"
        )
        if not nome:
            messagebox.showwarning("Aviso", "Informe o nome do produto.")
            return
        if not self.prod_preco_entries:
            messagebox.showwarning("Aviso", "Nenhuma bitola para salvar.")
            return
        if self.prod_mode == "editar" and self.prod_editing_id:
            fornecedor = self._get_fornecedor_atual()
            # Valida todos os preços antes de gravar qualquer coisa
            precos_validados = {}
            for bitola, entry in self.prod_preco_entries.items():
                preco_txt = entry.get().strip()
                try:
                    precos_validados[bitola] = parse_float_strict(preco_txt)
                except ValueError:
                    messagebox.showwarning(
                        "Aviso",
                        f"Preço inválido para a bitola {bitola}.",
                    )
                    return
            # Itera sobre todos os pares bitola/preço
            # O primeiro item corresponde ao prod_editing_id; demais são
            # bitolas adicionais que não se aplicam ao modo editar singular,
            # mas garantimos que ao menos o registro correto seja atualizado.
            bitola, preco = next(iter(precos_validados.items()))
            try:
                self.db.atualizar_produto(
                    self.prod_editing_id,
                    nome,
                    bitola,
                    unidade,
                    preco,
                    fornecedor,
                    categoria_id=cat_id,
                )
            except Exception as e:
                log.error("Falha ao atualizar produto: %s", e)
                messagebox.showerror("Erro", f"Falha ao atualizar produto:\n{e}")
                return
            messagebox.showinfo("Sucesso", "Produto atualizado com sucesso.")
        elif self.prod_mode == "multi":
            if not getattr(self, "_multi_prod_ids", None):
                messagebox.showwarning(
                    "Aviso",
                    "Nenhum produto carregado para alteração múltipla.",
                )
                return
            # Alta 5: confirmar antes de renomear em massa
            nome_original = getattr(self, "_multi_nome_original", None)
            if nome_original is not None and nome != nome_original:
                total_afetados = sum(
                    len(ids) for ids in self._multi_prod_ids.values()
                )
                if not messagebox.askyesno(
                    "Confirmar renomeação em massa",
                    f"O nome será alterado de «{nome_original}» para «{nome}».\n"
                    f"Isso afetará {total_afetados} produto(s). Deseja continuar?",
                ):
                    return
            is_reducao = getattr(self, "_multi_reducao", False)
            for bitola_key, entry in self.prod_preco_entries.items():
                preco_txt = entry.get().strip()
                novo_preco = None
                if preco_txt:
                    try:
                        novo_preco = parse_float_strict(preco_txt)
                    except ValueError:
                        messagebox.showwarning(
                            "Aviso",
                            f"Preço inválido para a bitola {bitola_key}.",
                        )
                        return
                ids = self._multi_prod_ids.get(bitola_key, [])
                for pid in ids:
                    try:
                        p = self.db.obter_produto(pid)
                    except Exception as e:
                        log.error("Falha ao obter produto %s: %s", pid, e)
                        messagebox.showerror("Erro", f"Falha ao obter produto:\n{e}")
                        return
                    if not p:
                        continue
                    preco_atual = p.get("preco_unitario", 0.0)
                    preco_final = novo_preco if novo_preco is not None else preco_atual
                    unidade_final = unidade or (p.get("unidade", "UN") or "UN")
                    fornecedor = self._get_fornecedor_atual()
                    bitola_salvar = (
                        (p.get("bitola", "") or "") if is_reducao else bitola_key
                    )
                    # Usa a categoria selecionada no form; se nenhuma foi
                    # escolhida, mantém a categoria atual do produto.
                    cat_final = cat_id if cat_id is not None else p.get("categoria_id")
                    try:
                        self.db.atualizar_produto(
                            pid,
                            nome,
                            bitola_salvar,
                            unidade_final,
                            preco_final,
                            fornecedor,
                            categoria_id=cat_final,
                        )
                    except Exception as e:
                        log.error("Falha ao atualizar produto %s: %s", pid, e)
                        messagebox.showerror("Erro", f"Falha ao atualizar produto:\n{e}")
                        return
            messagebox.showinfo("Sucesso", "Produtos atualizados com sucesso.")
        else:
            aplicar_reducao = (
                getattr(self, "prod_reducao_check", None)
                and self.prod_reducao_check.get()
            )
            aplicar_reducao_simples = (
                getattr(self, "prod_reducao_simples_check", None)
                and self.prod_reducao_simples_check.get()
            )
            precos_por_bitola = {}
            for bitola, entry in self.prod_preco_entries.items():
                preco_txt = entry.get().strip()
                try:
                    preco = parse_float_strict(preco_txt)
                except ValueError:
                    messagebox.showwarning(
                        "Aviso",
                        f"Preço inválido para a bitola {bitola}.",
                    )
                    return
                precos_por_bitola[bitola] = preco
            fornecedor = self._get_fornecedor_atual()
            if aplicar_reducao:
                bitolas_selecionadas = [b for b in BITOLAS if b in precos_por_bitola]
                # Gerar reduções: para cada bitola selecionada, combinar com
                # TODAS as bitolas menores da lista global (não só as selecionadas).
                # A menor bitola (1/4") não gera reduções pois não há nada menor.
                # Preço é sempre da bitola maior. Não cria produtos simples.
                total_reducoes = 0
                for bitola_maior in bitolas_selecionadas:
                    preco_maior = precos_por_bitola[bitola_maior]
                    idx_maior = BITOLAS.index(bitola_maior)
                    menores = BITOLAS[:idx_maior]
                    for bitola_menor in menores:
                        desc_reducao = f"{bitola_maior} x {bitola_menor}"
                        try:
                            self.db.adicionar_produto(
                                nome,
                                desc_reducao,
                                unidade,
                                preco_maior,
                                fornecedor,
                                categoria_id=cat_id,
                            )
                            total_reducoes += 1
                        except Exception as e:
                            log.error("Falha ao adicionar produto redução: %s", e)
                            messagebox.showerror("Erro", f"Falha ao cadastrar produto:\n{e}")
                            return
                if total_reducoes == 0:
                    messagebox.showwarning(
                        "Aviso",
                        "Nenhuma redução gerada. A menor bitola (1/4\") "
                        "não possui reduções possíveis.",
                    )
                    return
                messagebox.showinfo(
                    "Sucesso",
                    f"{total_reducoes} produto(s) de redução cadastrados com sucesso.",
                )
            elif aplicar_reducao_simples:
                menor = getattr(self, "_reducao_simples_menor", None)
                bitolas_selecionadas = list(precos_por_bitola.keys())
                if bitolas_selecionadas and menor:
                    maior = bitolas_selecionadas[0]
                    preco = precos_por_bitola[maior]
                    desc_reducao = f"{maior} x {menor}"
                    try:
                        self.db.adicionar_produto(
                            nome,
                            desc_reducao,
                            unidade,
                            preco,
                            fornecedor,
                            categoria_id=cat_id,
                        )
                    except Exception as e:
                        log.error("Falha ao adicionar produto redução simples: %s", e)
                        messagebox.showerror("Erro", f"Falha ao cadastrar produto:\n{e}")
                        return
                    messagebox.showinfo(
                        "Sucesso",
                        f"Produto de redução simples '{nome} {desc_reducao}' "
                        "cadastrado com sucesso.",
                    )
                else:
                    messagebox.showwarning(
                        "Aviso",
                        "Selecione exatamente 2 bitolas para redução simples.",
                    )
                    return
            else:
                for bitola, preco in precos_por_bitola.items():
                    try:
                        self.db.adicionar_produto(
                            nome,
                            bitola,
                            unidade,
                            preco,
                            fornecedor,
                            categoria_id=cat_id,
                        )
                    except Exception as e:
                        log.error("Falha ao adicionar produto: %s", e)
                        messagebox.showerror("Erro", f"Falha ao cadastrar produto:\n{e}")
                        return
                messagebox.showinfo("Sucesso", "Produtos cadastrados com sucesso.")
        self._carregar_produtos()
        self.prod_mode = "novo"
        self.prod_editing_id = None
        self._reset_produtos_form()
        self._ocultar_form_produto()

    def _remover_produto_db(self):
        sel = self.prod_tree.selection() if hasattr(self, "prod_tree") else ()
        if not sel:
            messagebox.showwarning(
                "Aviso",
                "Selecione ao menos um produto para remover.",
            )
            return
        qtd = len(sel)
        msg = f"Deseja realmente remover {qtd} produto(s) selecionado(s)?"
        if not messagebox.askyesno("Confirmação", msg):
            return
        for item in sel:
            try:
                prod_id = int(item)
            except (TypeError, ValueError):
                continue
            try:
                self.db.remover_produto(prod_id)
            except Exception as e:
                log.error("Falha ao remover produto %s: %s", prod_id, e)
                messagebox.showerror("Erro", f"Falha ao remover produto:\n{e}")
                return
        self._carregar_produtos()
        self.prod_mode = "novo"
        self.prod_editing_id = None
        self._reset_produtos_form()
        self._ocultar_form_produto()
