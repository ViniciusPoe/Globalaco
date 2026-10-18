# -*- coding: utf-8 -*-
"""Lista, salvar e excluir fornecedores do cadastro."""

import logging
from tkinter import messagebox

log = logging.getLogger(__name__)

from ui.components import obter_selecionado_tree, preencher_tree_simples
from validators import validar_email, validar_telefone


class CadastroFornecedoresCrudMixin:
    def _carregar_fornecedores_cadastrados(self):
        if not hasattr(self, "cad_forn_tree"):
            return
        try:
            fornecedores = self.db.listar_cadastro_fornecedores()
        except Exception as e:
            log.error("Falha ao listar fornecedores cadastrados: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar fornecedores:\n{e}")
            return
        try:
            obs_ids = self.db.ids_cadastro_fornecedores_com_observacao()
        except Exception:
            obs_ids = set()
        preencher_tree_simples(
            self.cad_forn_tree,
            fornecedores,
            colunas_fn=lambda forn: (
                forn["id"],
                forn["nome"],
                forn.get("telefone", "") or "",
                forn.get("whatsapp", "") or "",
                forn.get("email", "") or "",
                "Sim" if int(forn["id"]) in obs_ids else "",
            ),
        )

    def _cad_forn_salvar(self):
        nome = self.cad_forn_nome_entry.get().strip().upper()
        if not nome:
            messagebox.showwarning("Aviso", "Digite o nome do fornecedor.")
            return

        telefone = self.cad_forn_tel_entry.get().strip()
        if telefone and not validar_telefone(telefone):
            messagebox.showwarning(
                "Aviso",
                "Telefone inválido. Use o formato (XX) XXXXX-XXXX.",
            )
            return

        email = self.cad_forn_email_entry.get().strip()
        if email and not validar_email(email):
            messagebox.showwarning(
                "Aviso",
                "E-mail em formato inválido.",
            )
            return

        whatsapp = self.cad_forn_whatsapp_entry.get().strip()
        if whatsapp and not validar_telefone(whatsapp):
            messagebox.showwarning(
                "Aviso",
                "WhatsApp inválido. Use o formato (XX) XXXXX-XXXX.",
            )
            return

        try:
            if self.cad_forn_mode == "editar" and self.cad_forn_editing_id:
                self.db.atualizar_cadastro_fornecedor(
                    self.cad_forn_editing_id,
                    nome,
                    telefone,
                    email,
                    whatsapp,
                )
                messagebox.showinfo("Sucesso", "Fornecedor atualizado.")
            else:
                self.db.adicionar_cadastro_fornecedor(nome, telefone, email, whatsapp)
                messagebox.showinfo("Sucesso", "Fornecedor cadastrado.")
        except Exception as e:
            log.error("Falha ao salvar fornecedor: %s", e)
            messagebox.showerror("Erro", f"Falha ao salvar fornecedor:\n{e}")
            return

        self._carregar_fornecedores_cadastrados()
        self._cad_forn_encerrar_formulario()

    def _cad_forn_remover(self):
        fornecedor_id = obter_selecionado_tree(self.cad_forn_tree)
        if not fornecedor_id:
            messagebox.showwarning(
                "Aviso",
                "Selecione um fornecedor para remover.",
            )
            return

        if not messagebox.askyesno(
            "Confirmação",
            "Deseja remover este fornecedor e todos os seus produtos?",
        ):
            return

        try:
            self.db.remover_cadastro_fornecedor(fornecedor_id)
        except Exception as e:
            log.error("Falha ao remover fornecedor: %s", e)
            messagebox.showerror("Erro", f"Falha ao remover fornecedor:\n{e}")
            return
        self._cad_forn_encerrar_formulario()
        self._carregar_fornecedores_cadastrados()
        messagebox.showinfo("Sucesso", "Fornecedor removido.")

    def _cad_forn_abrir_produtos(self):
        fornecedor_id = obter_selecionado_tree(self.cad_forn_tree)
        if not fornecedor_id:
            messagebox.showwarning(
                "Aviso",
                "Selecione um fornecedor para ver os produtos.",
            )
            return

        try:
            fornecedor = self.db.obter_cadastro_fornecedor(fornecedor_id)
        except Exception as e:
            log.error("Falha ao obter fornecedor: %s", e)
            messagebox.showerror("Erro", f"Falha ao obter dados do fornecedor:\n{e}")
            return
        if not fornecedor:
            return

        self._abrir_janela_produtos_fornecedor(
            self._cadastro_fornecedores_page,
            fornecedor_id,
            fornecedor["nome"],
        )
