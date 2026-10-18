# -*- coding: utf-8 -*-
"""CRUD da tela de transportadoras."""

import logging
from tkinter import messagebox

log = logging.getLogger(__name__)

from ui.components import (
    limpar_campo_invalido,
    marcar_campo_invalido,
    obter_selecionado_tree,
    preencher_tree_simples,
)
from validators import (
    formatar_cnpj,
    validar_cnpj_opcional,
    validar_email,
    validar_telefone,
)


class TransportadorasCrudMixin:
    def _transp_colunas_grid(self, row):
        return (
            row["id"],
            row.get("nome", "") or "",
            row.get("cnpj", "") or "",
            row.get("email", "") or "",
            row.get("telefone", "") or "",
            row.get("whatsapp", "") or "",
            row.get("endereco", "") or "",
            "Sim" if int(row["id"]) in self._transp_obs_ids else "",
            row.get("cidades_entrega", "") or "",
        )

    def _transp_carregar_lista(self):
        if not hasattr(self, "transp_tree"):
            return
        try:
            rows = self.db.listar_transportadoras()
        except Exception as e:
            log.error("Falha ao listar transportadoras: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar transportadoras:\n{e}")
            return
        try:
            self._transp_obs_ids = self.db.ids_transportadoras_com_observacao()
        except Exception:
            self._transp_obs_ids = set()
        preencher_tree_simples(
            self.transp_tree,
            rows,
            colunas_fn=self._transp_colunas_grid,
        )

    def _transp_abrir_cidades(self):
        tid = obter_selecionado_tree(self.transp_tree)
        if not tid:
            messagebox.showwarning(
                "Aviso",
                "Selecione uma transportadora para ver as cidades.",
            )
            return
        try:
            row = self.db.obter_transportadora(tid)
        except Exception as e:
            log.error("Falha ao obter transportadora: %s", e)
            messagebox.showerror("Erro", f"Falha ao obter transportadora:\n{e}")
            return
        if not row:
            return
        self._abrir_janela_cidades_transportadora(
            self._transportadoras_page,
            tid,
            row.get("nome", "") or "",
        )

    def _transp_salvar(self):
        nome = self.transp_nome_entry.get().strip()
        if not nome:
            marcar_campo_invalido(self.transp_nome_entry)
            messagebox.showwarning("Aviso", "Informe o nome da transportadora.")
            return
        limpar_campo_invalido(self.transp_nome_entry)

        cnpj_raw = self.transp_cnpj_entry.get().strip()
        if not validar_cnpj_opcional(cnpj_raw):
            marcar_campo_invalido(self.transp_cnpj_entry)
            messagebox.showwarning("Aviso", "CNPJ inválido.")
            return
        limpar_campo_invalido(self.transp_cnpj_entry)
        cnpj_fmt = formatar_cnpj(cnpj_raw) if cnpj_raw else ""

        email = self.transp_email_entry.get().strip()
        if not validar_email(email):
            marcar_campo_invalido(self.transp_email_entry)
            messagebox.showwarning("Aviso", "E-mail em formato inválido.")
            return
        limpar_campo_invalido(self.transp_email_entry)

        telefone = self.transp_tel_entry.get().strip()
        if telefone and not validar_telefone(telefone):
            marcar_campo_invalido(self.transp_tel_entry)
            messagebox.showwarning(
                "Aviso",
                "Telefone inválido. Use o formato (XX) XXXXX-XXXX.",
            )
            return
        limpar_campo_invalido(self.transp_tel_entry)

        whatsapp = self.transp_whatsapp_entry.get().strip()
        if whatsapp and not validar_telefone(whatsapp):
            marcar_campo_invalido(self.transp_whatsapp_entry)
            messagebox.showwarning(
                "Aviso",
                "WhatsApp inválido. Use o formato (XX) XXXXX-XXXX.",
            )
            return
        limpar_campo_invalido(self.transp_whatsapp_entry)

        endereco = self.transp_endereco_entry.get().strip()

        try:
            if self.transp_mode == "editar" and self.transp_editing_id:
                self.db.atualizar_transportadora(
                    self.transp_editing_id,
                    nome,
                    cnpj_fmt,
                    email,
                    telefone,
                    endereco,
                    whatsapp=whatsapp,
                )
                messagebox.showinfo("Sucesso", "Transportadora atualizada.")
            else:
                self.db.adicionar_transportadora(
                    nome,
                    cnpj_fmt,
                    email,
                    telefone,
                    endereco,
                    whatsapp=whatsapp,
                )
                messagebox.showinfo("Sucesso", "Transportadora cadastrada.")
        except Exception as e:
            log.error("Falha ao salvar transportadora: %s", e)
            messagebox.showerror("Erro", f"Falha ao salvar transportadora:\n{e}")
            return

        self._transp_carregar_lista()
        self._transp_encerrar_formulario()

    def _transp_remover(self):
        tid = obter_selecionado_tree(self.transp_tree)
        if not tid:
            messagebox.showwarning(
                "Aviso",
                "Selecione uma transportadora para remover.",
            )
            return
        if not messagebox.askyesno(
            "Confirmação",
            "Remover esta transportadora do cadastro?",
        ):
            return
        try:
            self.db.remover_transportadora(tid)
        except Exception as e:
            log.error("Falha ao remover transportadora: %s", e)
            messagebox.showerror("Erro", f"Falha ao remover transportadora:\n{e}")
            return
        self._transp_encerrar_formulario()
        self._transp_carregar_lista()
        messagebox.showinfo("Sucesso", "Transportadora removida.")
