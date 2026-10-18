# -*- coding: utf-8 -*-
"""Execução da importação para a cotação."""

import re
from tkinter import messagebox

from config import NOMES_COM_GRAU, SECAO_COTACAO_RASCUNHO


class ImportacaoWorkflowMixin:
    def _executar_importacao(self):
        texto = self.importacao_texto.get("1.0", "end").strip()
        linhas = [line.strip() for line in texto.splitlines() if line.strip()]
        if not linhas:
            messagebox.showwarning(
                "Aviso",
                "Digite ou cole pelo menos uma linha para importar.",
            )
            return

        novos_itens = []
        erros = []
        self._importacao_avisos = []

        for num_linha, line in enumerate(linhas, 1):
            parsed = self._parse_linha_importacao(line)
            if not parsed or (
                not parsed.get("nome_raw") and not parsed.get("bitola")
            ):
                erros.append(f"Linha {num_linha}: não foi possível interpretar.")
                continue

            nome_raw = (parsed.get("nome_raw") or "").strip()
            nome_norm = self._aplicar_nomenclaturas(nome_raw)
            bitola = parsed.get("bitola") or ""
            quantidade = parsed["quantidade"]
            grau = None

            first_word = (nome_norm.split() or [""])[0].lower()
            if first_word in NOMES_COM_GRAU:
                grau_match = re.search(r"\b(\d+)\b", nome_norm)
                if grau_match:
                    grau = grau_match.group(1)

            if quantidade <= 0:
                erros.append(f"Linha {num_linha}: quantidade inválida.")
                continue

            unidade_informada = parsed.get("unidade")
            nome_norm, grau = self._aplicar_defaults_importacao(nome_norm, grau)
            produto = self._match_produto_importacao(nome_norm, bitola, grau)
            if not produto:
                desc_sug = f"{nome_norm} {bitola}".strip() or "Item desconhecido"
                if not nome_norm:
                    motivo = "Não foi possível identificar o nome do produto."
                elif not bitola:
                    motivo = f"Produto '{nome_norm}' não encontrado (sem bitola)."
                else:
                    motivo = (
                        f"Produto '{nome_norm}' com bitola {bitola} não encontrado."
                    )
                erros.append(f"Linha {num_linha}: {motivo} ({desc_sug})")
                continue

            descricao = (
                f"{produto.get('nome_produto', '')} {produto.get('bitola', '')}"
            ).strip()
            preco = float(produto.get("preco_unitario") or 0)
            unidade = (
                unidade_informada
                if unidade_informada and unidade_informada != "UN"
                else produto.get("unidade") or "UN"
            )
            preco_total = round(quantidade * preco, 2)
            novos_itens.append(
                {
                    "item_numero": 0,
                    "quantidade": quantidade,
                    "unidade": unidade,
                    "descricao": descricao,
                    "preco_unitario": preco,
                    "preco_total": preco_total,
                    "base_preco_unitario": preco,
                    "fornecedor": (produto.get("fornecedor") or "").strip(),
                    "nome_produto": (produto.get("nome_produto") or "").strip(),
                    "bitola": (produto.get("bitola") or "").strip(),
                }
            )

        if not novos_itens:
            msg = "Nenhum item válido para importar."
            if erros:
                msg += "\n\n" + "\n".join(erros[:10])
                if len(erros) > 10:
                    msg += f"\n... e mais {len(erros) - 10}."
            messagebox.showwarning("Aviso", msg)
            return

        # Agrupar novos_itens: se mesmo produto+bitola aparece 2x, somar qtd
        agrupados: dict[tuple, dict] = {}
        for item in novos_itens:
            chave = (item["nome_produto"], item["bitola"])
            if chave in agrupados:
                agrupados[chave]["quantidade"] += item["quantidade"]
                agrupados[chave]["preco_total"] = round(
                    agrupados[chave]["quantidade"] * agrupados[chave]["preco_unitario"], 2
                )
            else:
                agrupados[chave] = item
        novos_itens = list(agrupados.values())

        dados = self.db.carregar_secao(SECAO_COTACAO_RASCUNHO) or {}
        itens_atuais = list(dados.get("itens", []))

        # Se item já existe na cotação, somar quantidade
        for item in novos_itens:
            chave = (item["nome_produto"], item["bitola"])
            existente = next(
                (it for it in itens_atuais
                 if it.get("nome_produto") == chave[0] and it.get("bitola") == chave[1]),
                None,
            )
            if existente:
                existente["quantidade"] += item["quantidade"]
                existente["preco_total"] = round(
                    existente["quantidade"] * existente["preco_unitario"], 2
                )
            else:
                item["item_numero"] = len(itens_atuais) + 1
                itens_atuais.append(item)
        dados["itens"] = itens_atuais
        self.db.salvar_secao(SECAO_COTACAO_RASCUNHO, dados)
        self._show_page("cotacao")

        msg = f"{len(novos_itens)} item(ns) importado(s) e adicionado(s) à cotação."
        if erros:
            msg += "\n\nLinhas não reconhecidas:\n" + "\n".join(erros[:8])
            if len(erros) > 8:
                msg += f"\n... e mais {len(erros) - 8}."
        avisos = getattr(self, "_importacao_avisos", [])
        if avisos:
            msg += "\n\nAvisos de empate (verifique os itens):\n" + "\n".join(avisos[:5])
            if len(avisos) > 5:
                msg += f"\n... e mais {len(avisos) - 5}."
        messagebox.showinfo("Importação", msg)
