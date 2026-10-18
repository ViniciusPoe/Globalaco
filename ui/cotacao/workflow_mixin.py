# -*- coding: utf-8 -*-
"""Salvar, exportar e enviar cotacoes."""

import unicodedata
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

from config import COND_PAGAMENTO_DEFAULT, COTACAO_EXPORT_ROOT, FRETE_OPTIONS, PRAZO_ENTREGA_DEFAULT
from crypto_util import decriptar
from ui.cotacao.lazy_loaders import lazy_export
from utils import clear_entries, fmt_num_cotacao, set_entry
from validators import validar_email, validar_telefone


_SUFIXOS_JURIDICOS = {
    "LTDA", "ME", "EPP", "EIRELI", "SA", "SS", "MICROEMPRESA",
    "SLU", "UNIPESSOAL",
}
_PALAVRAS_GENERICAS = {
    "SOLUCOES", "SOLUCAO", "COMERCIO", "COMERCIAL", "INDUSTRIA", "INDUSTRIAL",
    "SERVICOS", "SERVICO", "DISTRIBUICAO", "DISTRIBUIDORA", "MATERIAIS",
    "EQUIPAMENTOS", "PRODUTOS", "REPRESENTACOES", "REPRESENTACAO",
    "IMPORTACAO", "EXPORTACAO", "CONSTRUTORA", "CONSTRUCAO", "TECNOLOGIA",
    "ENGENHARIA", "TRANSPORTES", "TRANSPORTE", "FABRICACAO", "MANUTENCAO",
    "ATACADO", "VAREJO", "SISTEMAS", "INFORMATICA", "CONSULTORIA",
}
_CONECTORES = {"DE", "DO", "DA", "DOS", "DAS", "EM", "E", "A", "O", "AO", "AOS"}


def _sem_acentos(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )


def _nome_pasta_cliente(nome_safe: str) -> str:
    """Extrai até 2 palavras que representam o nome fantasia da empresa.

    Ignora sufixos jurídicos (LTDA, ME…), palavras genéricas de segmento
    (SOLUCOES, COMERCIO…) e conectores (DE, DA…), encontrando o trecho
    distintivo do nome. Garante no máximo 40 caracteres.

    Exemplos:
      "EXTINTEC -"                        → "EXTINTEC"
      "TERWAN SOLUCOES EM ELETRICIDADE…"  → "TERWAN"
      "SOLUCOES DE COMERCIO MANUARA"      → "MANUARA"
      "GLOBAL ACO MATERIAIS"              → "GLOBAL ACO"
    """
    # Remove separadores soltos no final (traços, pontos, espaços)
    nome_safe = nome_safe.rstrip("-. _").strip()
    if not nome_safe:
        return "SemCliente"

    nome_safe = _sem_acentos(nome_safe)
    palavras = nome_safe.upper().split()

    # Remove sufixos jurídicos do fim
    while palavras and palavras[-1] in _SUFIXOS_JURIDICOS:
        palavras.pop()

    # Pula palavras genéricas/conectores do início para achar o nome distintivo
    idx = 0
    while idx < len(palavras) and palavras[idx] in _PALAVRAS_GENERICAS | _CONECTORES:
        idx += 1

    # Se todas as palavras eram genéricas, usa as 2 primeiras do original
    if idx >= len(palavras):
        idx = 0

    # Coleta palavras a partir do nome distintivo.
    # Letras isoladas (iniciais como "W", "J") não contam para o limite de 2
    # palavras reais — acumulam como prefixo até aparecer uma palavra de verdade.
    resultado = []
    palavras_reais = 0
    for palavra in palavras[idx:]:
        if palavra in _CONECTORES:
            continue
        resultado.append(palavra)
        if len(palavra) > 1:
            palavras_reais += 1
        if palavras_reais == 2:
            break

    nome = " ".join(resultado) if resultado else " ".join(palavras[:2])
    # Preserva o case original (ex: "Extintec" em vez de "EXTINTEC")
    nome_orig_upper = nome_safe.upper()
    if nome_orig_upper.startswith(nome):
        nome = nome_safe[: len(nome)]
    return nome[:40].strip()


class CotacaoWorkflowMixin:
    def _replace_itens_cotacao(self, cid, itens):
        """Substitui itens de uma cotacao (legado; prefira salvar_cotacao_com_itens)."""
        self.db.remover_itens_da_cotacao(cid)
        for item in itens:
            self.db.adicionar_item(
                cid,
                item["item_numero"],
                item["quantidade"],
                item["unidade"],
                item["descricao"],
                item["preco_unitario"],
                item.get("preco_total"),
            )

    def _coletar_dados_cotacao_por_id(self, cotacao_id):
        cot = self.db.obter_cotacao(cotacao_id)
        if not cot:
            return None
        dados = dict(cot)
        dados["itens"] = self.db.listar_itens(cotacao_id)
        return dados

    def _dados_exportacao(self, cotacao_id):
        dados = self._coletar_dados_cotacao_por_id(cotacao_id)
        if not dados:
            return None

        vendedor_salvo = (dados.get("vendedor") or "").strip()
        planilha_salva = (dados.get("planilha") or "").strip()
        vendedor_info = self.db.obter_vendedor(vendedor_salvo) if vendedor_salvo else {}
        vendedor_info = vendedor_info or {}

        dados["vendedor_nome"] = vendedor_salvo
        dados["vendedor_telefone"] = vendedor_info.get("telefone_exibicao", "")
        dados["vendedor_email"] = vendedor_info.get("email", "")

        if planilha_salva:
            modelo = self.db.obter_planilha_modelo(planilha_salva) or {}
            arquivo_xls = (modelo.get("arquivo_xls") or "").strip()
            if arquivo_xls:
                dados["template_path"] = str(Path("templates") / arquivo_xls)
        elif getattr(self, "template_planilha_path", None):
            dados["template_path"] = self.template_planilha_path

        return dados

    def _enviar_cotacao(self, dados, xls_path, pdf_path):
        assunto = (
            f"Cotação Nº {fmt_num_cotacao(dados['numero'])} - "
            f"{dados['razao_social']}"
        )
        nome_vend = (
            (self.vendedor_atual or "").upper()
            if getattr(self, "vendedor_atual", None)
            else "GLOBAL AÇO"
        )
        info = getattr(self, "vendedor_info", {}) or {}
        telefones = info.get("telefone_exibicao", "")
        email_vend = info.get("email", "")
        corpo = (
            f"Prezado(a),\n\n"
            f"Segue cotação Nº {fmt_num_cotacao(dados['numero'])} "
            f"conforme solicitado.\n\n"
            f"Cliente: {dados['razao_social']}\n"
            f"CNPJ: {dados['cnpj']}\n\n"
            f"Atenciosamente,\n"
            f"{nome_vend}\n"
            f"Telefones: {telefones}\n"
            f"E-mail: {email_vend}\n"
            f"Global Aço"
        )
        anexos = [a for a in [xls_path, pdf_path] if a]
        try:
            email_remetente = info.get("email", "")
            smtp_senha_enc = (info.get("smtp_senha") or "").strip()
            email_senha = decriptar(smtp_senha_enc) if smtp_senha_enc else ""
            if email_remetente and email_senha:
                _, _enviar_email = lazy_export()
                _enviar_email(
                    email_remetente,
                    email_senha,
                    email_vend,
                    assunto,
                    corpo,
                    anexos,
                )
        except Exception as e:
            messagebox.showerror("Erro E-mail", str(e))

    def _exportar_cotacao_existente(self, cotacao_id, enviar=False):
        dados = self._dados_exportacao(cotacao_id)
        if not dados:
            raise ValueError("Cotação não encontrada para exportação.")

        desktop = Path.home() / "Desktop"
        planilha_empresa = (dados.get("planilha") or "Global Aço").strip() or "Global Aço"
        cliente_nome = (dados.get("razao_social") or "SemCliente").strip()
        cliente_nome_safe = "".join(
            c for c in cliente_nome if c.isalnum() or c in " _-"
        ).strip()
        cliente_nome_safe = _nome_pasta_cliente(cliente_nome_safe)
        data_cot = dados.get("created_at", "") or ""
        try:
            dt_part = data_cot.split(" ")[0]
            parts = dt_part.split("-")
            ano, mes, dia = parts[0], parts[1], parts[2]
            data_arquivo = f"{dia}.{mes}.{ano[2:]}"
        except Exception:
            now = datetime.now()
            ano = str(now.year)
            mes = f"{now.month:02d}"
            dia = f"{now.day:02d}"
            data_arquivo = now.strftime("%d.%m.%y")

        vendedor = _sem_acentos((dados.get("vendedor") or "").strip() or "SemVendedor")
        planilha_empresa = _sem_acentos(planilha_empresa)
        out = (
            desktop
            / _sem_acentos(COTACAO_EXPORT_ROOT)
            / "SISTEMA"
            / "COTACAO"
            / vendedor.upper()
            / planilha_empresa.upper()
            / cliente_nome_safe
            / ano
            / mes
            / dia
        )
        out.mkdir(parents=True, exist_ok=True)
        base_filename = f"{cliente_nome_safe}_{data_arquivo}"
        xls = str(out / f"{base_filename}.xls")
        _exportar_cotacao, _ = lazy_export()
        _exportar_cotacao(dados, xls, template_path=dados.get("template_path"))
        if enviar:
            self._enviar_cotacao(dados, xls, None)
        else:
            messagebox.showinfo(
                "Sucesso",
                f"Cotação Nº {fmt_num_cotacao(dados['numero'])} "
                f"exportada com sucesso.\n\nExcel: {xls}",
            )
        return xls

    def _salvar_cotacao_para_exportacao(self, dados, cotacao_id=None):
        """Salva cotacao + itens atomicamente (transacao unica)."""
        return self.db.salvar_cotacao_com_itens(
            dados, dados["itens"], cotacao_id=cotacao_id,
        )

    def _salvar_cotacao_para_conclusao(self, dados, cotacao_id=None):
        """Compatibilidade com chamadas legadas."""
        return self._salvar_cotacao_para_exportacao(dados, cotacao_id=cotacao_id)

    def _salvar_exportar_cotacao(self):
        dados = self._coletar_dados_cotacao()
        if not dados["razao_social"] or not dados["itens"]:
            messagebox.showwarning(
                "Aviso", "Preencha cliente e itens antes de exportar."
            )
            return
        if not validar_email(dados.get("email", "")):
            messagebox.showwarning(
                "Aviso", "E-mail inválido. Verifique o formato.",
            )
            return
        if not validar_telefone(dados.get("telefone", "")):
            messagebox.showwarning(
                "Aviso", "Telefone inválido. Use o formato (XX) XXXXX-XXXX."
            )
            return

        cid_edit = getattr(self, "cotacao_editando_id", None)
        try:
            cid, criado_agora = self._salvar_cotacao_para_exportacao(dados, cid_edit)
            try:
                self._exportar_cotacao_existente(cid)
            except Exception:
                if criado_agora:
                    self.db.remover_cotacao(cid)
                raise
            self.db.reabrir_cotacao(cid)
        except Exception as e:
            messagebox.showerror(
                "Erro ao Salvar e Exportar",
                f"Não foi possível salvar/exportar a cotação:\n{e}",
            )
            return
        self.cotacao_editando_id = None
        self._limpar_secao_cotacao()
        self._limpar_cotacao()

    def _concluir_cotacao(self):
        """Compatibilidade com chamadas legadas do fluxo antigo."""
        self._salvar_exportar_cotacao()

    def _limpar_itens_cotacao(self):
        if not self.cotacao_itens:
            messagebox.showinfo("Aviso", "Não há itens para limpar.")
            return
        if not messagebox.askyesno(
            "Confirmar",
            f"Deseja limpar todos os {len(self.cotacao_itens)} itens da cotação?\n\n"
            "Os dados do cliente e condições serão mantidos.",
        ):
            return
        self.cotacao_itens.clear()
        self.desconto_excecoes.clear()
        self.acrescimo_excecoes.clear()
        self.editando_item_idx = None
        for r in self.items_tree.get_children():
            self.items_tree.delete(r)
        for attr in ("desconto_pct_entry", "acrescimo_pct_entry"):
            entry = getattr(self, attr, None)
            if entry:
                entry.delete(0, "end")
        if hasattr(self, "btn_adicionar_item"):
            self.btn_adicionar_item.configure(
                text="+ Adicionar", command=self._adicionar_item,
            )
        self._atualizar_total()
        self._atualizar_label_excecoes()
        self._atualizar_label_excecoes_acrescimo()
        self._salvar_secao_cotacao()

    def _limpar_cotacao(self):
        self.cotacao_editando_id = None
        clear_entries(self.cnpj_entry, *self.client_fields.values())
        self.cnpj_status.configure(text="")
        self.cond_fields["cond_pagamento"].set(COND_PAGAMENTO_DEFAULT)
        set_entry(self.cond_fields["prazo_entrega"], PRAZO_ENTREGA_DEFAULT)
        self.cond_fields["frete"].set(FRETE_OPTIONS[0])
        self.cond_fields["transportadora"].set("")
        self.cotacao_itens.clear()
        self.desconto_excecoes.clear()
        self.acrescimo_excecoes.clear()
        self.editando_item_idx = None
        for r in self.items_tree.get_children():
            self.items_tree.delete(r)
        for attr in ("desconto_pct_entry", "acrescimo_pct_entry"):
            entry = getattr(self, attr, None)
            if entry:
                entry.delete(0, "end")
        if hasattr(self, "btn_adicionar_item"):
            self.btn_adicionar_item.configure(
                text="+ Adicionar", command=self._adicionar_item
            )
        self._atualizar_total()
        self._atualizar_label_excecoes()
        self._atualizar_label_excecoes_acrescimo()
