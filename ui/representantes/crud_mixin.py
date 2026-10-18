# -*- coding: utf-8 -*-
"""Lista, salvar e excluir representantes."""

import logging
from tkinter import messagebox

log = logging.getLogger(__name__)

from ui.components import obter_selecionado_tree, preencher_tree_simples
from validators import validar_email, validar_telefone


class RepresentantesCrudMixin:
    def _rep_carregar_lista(self):
        if not hasattr(self, "rep_tree"):
            return
        try:
            rows = self.db.listar_fornecedores()
        except Exception as e:
            log.error("Falha ao listar representantes: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar representantes:\n{e}")
            return
        try:
            obs_ids = self.db.ids_fornecedores_com_observacao()
        except Exception:
            obs_ids = set()
        preencher_tree_simples(
            self.rep_tree,
            rows,
            colunas_fn=lambda r: (
                r["id"],
                r.get("nome", "") or "",
                r.get("telefone", "") or "",
                r.get("whatsapp", "") or "",
                r.get("email", "") or "",
                "Sim" if int(r["id"]) in obs_ids else "",
            ),
        )

    def _rep_salvar(self):
        nome = self.rep_nome_entry.get().strip().upper()
        if not nome:
            messagebox.showwarning("Aviso", "Digite o nome do representante.")
            return

        telefone = self.rep_tel_entry.get().strip()
        if telefone and not validar_telefone(telefone):
            messagebox.showwarning(
                "Aviso",
                "Telefone inválido. Use o formato (XX) XXXXX-XXXX.",
            )
            return

        email = self.rep_email_entry.get().strip()
        if email and not validar_email(email):
            messagebox.showwarning(
                "Aviso",
                "E-mail em formato inválido.",
            )
            return

        whatsapp = self.rep_whatsapp_entry.get().strip()
        if whatsapp and not validar_telefone(whatsapp):
            messagebox.showwarning(
                "Aviso",
                "WhatsApp inválido. Use o formato (XX) XXXXX-XXXX.",
            )
            return

        try:
            if self.rep_mode == "editar" and self.rep_editing_id:
                ok, err = self.db.atualizar_fornecedor(
                    self.rep_editing_id,
                    nome,
                    telefone,
                    email,
                    whatsapp,
                )
                if not ok:
                    messagebox.showwarning("Aviso", err or "Não foi possível salvar.")
                    return
                messagebox.showinfo("Sucesso", "Representante atualizado.")
            else:
                rid = self.db.adicionar_fornecedor(nome, telefone, email, whatsapp)
                if rid is None:
                    messagebox.showinfo(
                        "Info",
                        "Já existe representante com esse nome ou nome inválido.",
                    )
                    return
                messagebox.showinfo("Sucesso", "Representante cadastrado.")
        except Exception as e:
            log.error("Falha ao salvar representante: %s", e)
            messagebox.showerror("Erro", f"Falha ao salvar representante:\n{e}")
            return

        self._rep_carregar_lista()
        self._rep_encerrar_formulario()

    def _rep_remover(self):
        rid = obter_selecionado_tree(self.rep_tree)
        if not rid:
            messagebox.showwarning(
                "Aviso",
                "Selecione um representante para remover.",
            )
            return

        if not messagebox.askyesno(
            "Confirmação",
            "Deseja realmente excluir o representante selecionado?",
        ):
            return

        try:
            ok, msg = self.db.remover_fornecedor(rid)
        except Exception as e:
            log.error("Falha ao remover representante: %s", e)
            messagebox.showerror("Erro", f"Falha ao remover representante:\n{e}")
            return
        if not ok:
            messagebox.showwarning("Aviso", msg or "Não foi possível remover.")
            return

        self._rep_encerrar_formulario()
        self._rep_carregar_lista()
        messagebox.showinfo("Sucesso", "Representante removido.")
