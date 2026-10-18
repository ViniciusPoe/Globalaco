# -*- coding: utf-8 -*-
"""Rascunho automático em cotacao_secoes (BD)."""

import logging

import customtkinter as ctk

from config import SECAO_COTACAO_RASCUNHO
from ui.cotacao.item_tags import row_tags_for_item, tree_row_values
from utils import set_entry

_log = logging.getLogger(__name__)


class CotacaoPersistenceMixin:
    def _salvar_secao_cotacao(self):
        if hasattr(self, "cnpj_entry"):
            try:
                dados = self._coletar_dados_cotacao()
                dados["cotacao_editando_id"] = getattr(self, "cotacao_editando_id", None)
                self.db.salvar_secao(
                    SECAO_COTACAO_RASCUNHO,
                    dados,
                )
            except Exception as e:
                _log.warning("Falha ao salvar seção cotação: %s", e)

    def _restaurar_secao_cotacao(self):
        try:
            dados = self.db.carregar_secao(SECAO_COTACAO_RASCUNHO)
        except Exception as e:
            _log.warning("Falha ao carregar seção cotação: %s", e)
            return
        if not dados:
            return
        self.cnpj_entry.insert(0, dados.get("cnpj", ""))
        for k, e in self.client_fields.items():
            val = dados.get(k, "")
            e.insert(0, val)
        for k, w in self.cond_fields.items():
            if not dados.get(k):
                continue
            if isinstance(w, ctk.CTkComboBox):
                w.set(dados[k])
            else:
                set_entry(w, dados[k])
        self.cotacao_editando_id = dados.get("cotacao_editando_id", None)
        self.cotacao_itens = list(dados.get("itens", []))
        self.desconto_excecoes = set(dados.get("desconto_excecoes", []))
        self.acrescimo_excecoes = set(dados.get("acrescimo_excecoes", []))
        if hasattr(self, "fornecedor_prioritario_cb") and dados.get(
            "fornecedor_prioritario"
        ):
            vals = list(self.fornecedor_prioritario_cb.cget("values"))
            if dados["fornecedor_prioritario"] in vals:
                self.fornecedor_prioritario_cb.set(
                    dados["fornecedor_prioritario"]
                )
        for item in self.cotacao_itens:
            if "base_preco_unitario" not in item:
                item["base_preco_unitario"] = item.get("preco_unitario", 0.0)
        for idx, item in enumerate(self.cotacao_itens):
            tag = row_tags_for_item(item, idx)
            self.items_tree.insert(
                "",
                "end",
                values=tree_row_values(item),
                tags=tag,
            )
        self._atualizar_total()
        self._atualizar_label_excecoes()
        self._atualizar_label_excecoes_acrescimo()

    def _limpar_secao_cotacao(self):
        try:
            self.db.remover_secao(SECAO_COTACAO_RASCUNHO)
        except Exception as e:
            _log.warning("Falha ao remover seção cotação: %s", e)
