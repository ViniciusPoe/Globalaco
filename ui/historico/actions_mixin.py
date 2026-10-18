# -*- coding: utf-8 -*-
"""Acoes da tela de historico."""

import logging
from tkinter import messagebox, simpledialog

from config import COND_PAGAMENTO_DEFAULT, PRAZO_ENTREGA_DEFAULT, SECAO_COTACAO_RASCUNHO
from utils import fmt_num_cotacao, parse_float

log = logging.getLogger(__name__)


class HistoricoActionsMixin:
    def _solicitar_comissao_pedido(self, cot):
        numero = fmt_num_cotacao(cot.get("numero", ""))
        cliente = (cot.get("razao_social") or "").strip()
        percentual_atual = float(cot.get("comissao_percentual", 0) or 0)
        valor_inicial = f"{percentual_atual:.2f}".replace(".", ",") if percentual_atual else ""
        detalhe = f"\nCliente: {cliente}" if cliente else ""

        while True:
            valor = simpledialog.askstring(
                "Comissao do Pedido",
                (
                    f"Informe a % de comissao para o pedido N {numero}.{detalhe}\n\n"
                    "Exemplo: 3 ou 3,5\n"
                    "Se deixar vazio, sera salvo como 0%."
                ),
                parent=getattr(self, "_historico_page", self),
                initialvalue=valor_inicial,
            )
            if valor is None:
                return None
            valor = valor.strip()
            if not valor:
                return 0.0
            percentual = parse_float(valor, default=None)
            if percentual is None:
                messagebox.showwarning(
                    "Aviso",
                    "Percentual de comissao invalido. Use apenas numeros, por exemplo 3 ou 3,5.",
                )
                continue
            if percentual < 0:
                messagebox.showwarning(
                    "Aviso",
                    "O percentual de comissao nao pode ser negativo.",
                )
                continue
            return percentual

    def _editar_cotacao_hist(self):
        cid = self._get_cotacao_selecionada()
        if not cid:
            messagebox.showwarning("Aviso", "Selecione uma cotacao para editar.")
            return

        try:
            dados = self._coletar_dados_cotacao_por_id(cid)
        except Exception as e:
            log.exception("Falha ao coletar dados da cotacao %s", cid)
            messagebox.showerror("Erro", f"Falha ao coletar dados da cotacao:\n{e}")
            return
        if not dados:
            return

        itens = []
        for item_atual in dados.get("itens", []):
            item = dict(item_atual)
            item["base_preco_unitario"] = item.get("preco_unitario", 0)
            itens.append(item)

        campos = (
            "cnpj",
            "razao_social",
            "endereco",
            "bairro",
            "cidade",
            "uf",
            "cep",
            "inscricao_estadual",
            "telefone",
            "celular",
            "email",
            "contato_nome",
            "contato_telefone",
            "vendedor",
            "planilha",
        )
        section_dados = {campo: dados.get(campo, "") for campo in campos}
        section_dados.update(
            {
                "cond_pagamento": dados.get("cond_pagamento", COND_PAGAMENTO_DEFAULT),
                "prazo_entrega": dados.get("prazo_entrega", PRAZO_ENTREGA_DEFAULT),
                "frete": dados.get("frete", ""),
                "transportadora": dados.get("transportadora", ""),
                "itens": itens,
                "desconto_excecoes": [],
            }
        )
        try:
            self.db.salvar_secao(SECAO_COTACAO_RASCUNHO, section_dados)
        except Exception as e:
            log.exception("Falha ao preparar cotacao para edicao")
            messagebox.showerror("Erro", f"Falha ao preparar edicao da cotacao:\n{e}")
            return
        self.cotacao_editando_id = cid
        self._show_page("cotacao")
        messagebox.showinfo(
            "Editar",
            (
                f"Cotacao N {fmt_num_cotacao(dados.get('numero', ''))} carregada. "
                "Altere o que precisar e salve/exporte novamente."
            ),
        )

    def _reexportar_cotacao_hist(self):
        cid = self._get_cotacao_selecionada()
        if not cid:
            messagebox.showwarning("Aviso", "Selecione uma cotacao para reexportar.")
            return
        try:
            self._exportar_cotacao_existente(cid, enviar=False)
        except Exception as e:
            log.exception("Falha ao reexportar cotacao %s", cid)
            messagebox.showerror("Erro", f"Falha ao reexportar cotacao:\n{e}")

    def _remover_cotacao_hist(self):
        cid = self._get_cotacao_selecionada()
        if not cid:
            messagebox.showwarning("Aviso", "Selecione uma cotacao para remover.")
            return

        try:
            cot = self.db.obter_cotacao(cid)
        except Exception as e:
            log.exception("Falha ao obter cotacao %s", cid)
            messagebox.showerror("Erro", f"Falha ao obter cotacao:\n{e}")
            return
        if not cot:
            return

        numero = fmt_num_cotacao(cot.get("numero", ""))
        if not messagebox.askyesno(
            "Confirmacao",
            (
                f"Deseja realmente REMOVER a cotacao N {numero}?\n\n"
                "Essa acao nao pode ser desfeita."
            ),
        ):
            return

        try:
            self.db.remover_cotacao(cid)
        except Exception as e:
            log.exception("Falha ao remover cotacao %s", cid)
            messagebox.showerror("Erro", f"Falha ao remover cotacao:\n{e}")
            return
        self._carregar_historico()

    def _marcar_pedido_hist(self):
        cid = self._get_cotacao_selecionada()
        if not cid:
            messagebox.showwarning(
                "Aviso",
                "Selecione uma cotacao para marcar como pedido.",
            )
            return

        try:
            cot = self.db.obter_cotacao(cid)
        except Exception as e:
            log.exception("Falha ao obter cotacao %s", cid)
            messagebox.showerror("Erro", f"Falha ao obter cotacao:\n{e}")
            return
        if not cot:
            return
        if cot.get("status") == "pedido":
            messagebox.showinfo(
                "Informacao",
                "Essa cotacao ja esta marcada como pedido.",
            )
            return
        if not messagebox.askyesno(
            "Confirmacao",
            "Deseja marcar esta cotacao como PEDIDO?",
        ):
            return

        percentual = self._solicitar_comissao_pedido(cot)
        if percentual is None:
            return

        try:
            self.db.marcar_pedido(cid, comissao_percentual=percentual)
        except Exception as e:
            log.exception("Falha ao marcar pedido %s", cid)
            messagebox.showerror("Erro", f"Falha ao marcar como pedido:\n{e}")
            return
        self._carregar_historico()

    def _cotacao_observacoes_hist(self):
        from ui.observacoes_dialog import abrir_dialog_observacoes

        cid = self._get_cotacao_selecionada()
        if not cid:
            messagebox.showwarning("Aviso", "Selecione uma cotacao para abrir as observacoes.")
            return

        try:
            cot = self.db.obter_cotacao(cid)
        except Exception as e:
            log.exception("Falha ao obter cotacao %s", cid)
            messagebox.showerror("Erro", f"Falha ao obter cotacao:\n{e}")
            return
        if not cot:
            return

        numero = fmt_num_cotacao(cot.get("numero", ""))
        cliente = (cot.get("razao_social") or "").strip()
        cnpj = (cot.get("cnpj") or "").strip()
        detalhe = []
        if cliente:
            detalhe.append(f"Cliente: {cliente}")
        if cnpj:
            detalhe.append(f"CNPJ: {cnpj}")

        win = abrir_dialog_observacoes(
            parent=getattr(self, "_historico_page", self),
            entity_id=cid,
            entity_label=f"Cotacao N {numero}",
            entity_detail="   |   ".join(detalhe) if detalhe else None,
            db_listar_fn=self.db.listar_observacoes,
            db_adicionar_fn=self.db.adicionar_observacao,
            db_remover_fn=self.db.remover_observacao,
            filtro_callback=self._abrir_filtro_grid,
            db=self.db,
            entidade_tipo="cotacao",
            entity_name=f"{numero} - {cliente}".strip(" -"),
        )
        if win is not None:
            win.bind(
                "<Destroy>",
                lambda e, w=win: self._carregar_historico() if e.widget is w else None,
                add="+",
            )

    def _reprovar_cotacao_hist(self):
        cid = self._get_cotacao_selecionada()
        if not cid:
            messagebox.showwarning("Aviso", "Selecione uma cotacao para reprovar.")
            return

        try:
            cot = self.db.obter_cotacao(cid)
        except Exception as e:
            log.exception("Falha ao obter cotacao %s", cid)
            messagebox.showerror("Erro", f"Falha ao obter cotacao:\n{e}")
            return
        if not cot:
            return
        if cot.get("status") == "cancelada":
            messagebox.showinfo(
                "Informacao",
                "Esta cotacao ja esta reprovada.",
            )
            return
        if cot.get("status") == "pedido":
            messagebox.showinfo(
                "Informacao",
                "Nao e possivel reprovar uma cotacao que ja virou pedido.",
            )
            return
        if not messagebox.askyesno(
            "Confirmacao",
            "Deseja reprovar esta cotacao?\n\nEla sera marcada como Reprovada.",
        ):
            return

        try:
            self.db.cancelar_cotacao(cid)
        except Exception as e:
            log.exception("Falha ao reprovar cotacao %s", cid)
            messagebox.showerror("Erro", f"Falha ao reprovar cotacao:\n{e}")
            return
        self._carregar_historico()

    def _copiar_cotacao_hist(self):
        cid = self._get_cotacao_selecionada()
        if not cid:
            messagebox.showwarning("Aviso", "Selecione uma cotacao para copiar.")
            return

        try:
            dados = self._coletar_dados_cotacao_por_id(cid)
        except Exception as e:
            log.exception("Falha ao coletar dados da cotacao %s", cid)
            messagebox.showerror("Erro", f"Falha ao coletar dados da cotacao:\n{e}")
            return
        if not dados:
            return

        try:
            cot_original = self.db.obter_cotacao(cid)
        except Exception as e:
            log.exception("Falha ao obter cotacao original %s", cid)
            messagebox.showerror("Erro", f"Falha ao obter cotacao original:\n{e}")
            return
        num_original = cot_original.get("numero", "") if cot_original else ""
        if not messagebox.askyesno(
            "Copiar Cotacao",
            (
                f"Deseja criar uma copia da cotacao N {fmt_num_cotacao(num_original)}?\n\n"
                "Uma nova cotacao sera criada com os mesmos dados\n"
                "do cliente e itens, com novo numero."
            ),
        ):
            return

        itens_originais = dados.get("itens", [])
        campos_cliente = (
            "cnpj",
            "razao_social",
            "endereco",
            "bairro",
            "cidade",
            "uf",
            "cep",
            "inscricao_estadual",
            "telefone",
            "celular",
            "email",
            "contato_nome",
            "contato_telefone",
            "cond_pagamento",
            "prazo_entrega",
            "frete",
            "transportadora",
        )
        novo_dados = {campo: dados.get(campo, "") for campo in campos_cliente}
        novo_dados.update(
            {
                "vendedor": dados.get("vendedor") or getattr(self, "vendedor_atual", ""),
                "planilha": dados.get("planilha") or getattr(self, "planilha_nome", ""),
                "status": "pendente",
            }
        )

        try:
            novo_id = self.db.criar_cotacao(novo_dados)
            for item in itens_originais:
                self.db.adicionar_item(
                    novo_id,
                    item.get("item_numero", 0),
                    item.get("quantidade", 0),
                    item.get("unidade", "UN"),
                    item.get("descricao", ""),
                    item.get("preco_unitario", 0),
                    item.get("preco_total", 0),
                )

            nova_cot = self.db.obter_cotacao(novo_id)
        except Exception as e:
            log.exception("Falha ao criar copia da cotacao %s", cid)
            messagebox.showerror("Erro", f"Falha ao criar copia da cotacao:\n{e}")
            return
        novo_num = nova_cot.get("numero", "") if nova_cot else ""
        self._carregar_historico()

        itens_copia = []
        for item_atual in itens_originais:
            item = dict(item_atual)
            item["base_preco_unitario"] = item.get("preco_unitario", 0)
            itens_copia.append(item)

        section_dados = dict(novo_dados)
        section_dados["itens"] = itens_copia
        section_dados["desconto_excecoes"] = []
        try:
            self.db.salvar_secao(SECAO_COTACAO_RASCUNHO, section_dados)
        except Exception as e:
            log.exception("Falha ao preparar copia para edicao")
            messagebox.showerror(
                "Erro",
                f"Cotacao copiada, mas falhou ao carregar a copia para edicao:\n{e}",
            )
            return
        self.cotacao_editando_id = novo_id
        self._show_page("cotacao")
        messagebox.showinfo(
            "Cotacao Copiada",
            (
                f"Cotacao N {fmt_num_cotacao(num_original)} copiada com sucesso!\n\n"
                f"Nova cotacao N {fmt_num_cotacao(novo_num)} criada e carregada para edicao."
            ),
        )
