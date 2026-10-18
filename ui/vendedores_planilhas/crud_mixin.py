# -*- coding: utf-8 -*-
"""Persistência: vendedores e modelos de planilha."""

import logging
import os
import shutil
from tkinter import filedialog, messagebox

from sqlite_adapter import errors as mysql_errors

log = logging.getLogger(__name__)

from config import TEMPLATES_DIR
from crypto_util import chave_configurada, encriptar
from ui.components import obter_selecionado_tree, preencher_tree_simples
from validators import validar_email


class VendedoresPlanilhasCrudMixin:
    def _vp_carregar_vendedores(self):
        if not hasattr(self, "_vp_vend_tree"):
            return
        try:
            rows = self.db.listar_vendedores()
        except Exception as e:
            log.error("Falha ao listar vendedores: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar vendedores:\n{e}")
            return
        preencher_tree_simples(
            self._vp_vend_tree,
            rows,
            colunas_fn=lambda v: (
                v["id"],
                v.get("nome", "") or "",
                v.get("telefone_exibicao", "") or "",
                v.get("email", "") or "",
                v.get("whatsapp", "") or "",
            ),
        )

    def _vp_carregar_planilhas(self):
        if not hasattr(self, "_vp_pl_tree"):
            return
        try:
            rows = self.db.listar_planilhas_modelo()
        except Exception as e:
            log.error("Falha ao listar planilhas modelo: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar planilhas:\n{e}")
            return
        preencher_tree_simples(
            self._vp_pl_tree,
            rows,
            colunas_fn=lambda p: (
                p["id"],
                p.get("nome", "") or "",
                p.get("arquivo_xls", "") or "",
            ),
        )

    def _vp_vend_salvar(self):
        nome = self._vp_vend_nome.get().strip()
        if not nome:
            messagebox.showwarning("Aviso", "Informe o nome do vendedor.")
            return

        email = self._vp_vend_email.get().strip()
        if not validar_email(email):
            messagebox.showwarning("Aviso", "E-mail em formato inválido.")
            return

        tel = self._vp_vend_tel.get().strip()
        wa = self._vp_vend_wa.get().strip()
        smtp_senha_raw = self._vp_vend_smtp_senha.get().strip()

        # Criptografar senha SMTP antes de salvar
        smtp_senha_db = ""
        if smtp_senha_raw:
            if not chave_configurada():
                messagebox.showwarning(
                    "Aviso",
                    "Configure SMTP_ENCRYPTION_KEY no arquivo .env "
                    "antes de salvar senhas SMTP.",
                )
                return
            smtp_senha_db = encriptar(smtp_senha_raw)
            if not smtp_senha_db:
                messagebox.showerror("Erro", "Falha ao criptografar a senha SMTP.")
                return

        try:
            if self._vp_vend_mode == "editar" and self._vp_vend_editing_id:
                # Se o campo está vazio, manter a senha existente no banco
                if not smtp_senha_raw:
                    v_atual = self.db.obter_vendedor_por_id(self._vp_vend_editing_id)
                    smtp_senha_db = (v_atual.get("smtp_senha") or "") if v_atual else ""
                self.db.atualizar_vendedor(
                    self._vp_vend_editing_id,
                    nome,
                    tel,
                    email,
                    wa,
                    smtp_senha_db,
                )
                messagebox.showinfo("Sucesso", "Vendedor atualizado.")
            else:
                self.db.adicionar_vendedor(nome, tel, email, wa, smtp_senha_db)
                messagebox.showinfo("Sucesso", "Vendedor cadastrado.")
        except mysql_errors.IntegrityError:
            messagebox.showerror(
                "Erro",
                "Já existe um vendedor com esse nome.",
            )
            return
        except Exception as e:
            log.error("Falha ao salvar vendedor: %s", e)
            messagebox.showerror("Erro", f"Falha ao salvar vendedor:\n{e}")
            return

        self._vp_carregar_vendedores()
        self._vp_vend_encerrar_formulario()

    def _vp_vend_remover(self):
        vid = obter_selecionado_tree(self._vp_vend_tree)
        if not vid:
            messagebox.showwarning(
                "Aviso",
                "Selecione um vendedor para remover.",
            )
            return

        if not messagebox.askyesno(
            "Confirmação",
            "Remover este vendedor do cadastro?",
        ):
            return

        try:
            self.db.remover_vendedor(vid)
        except Exception as e:
            log.error("Falha ao remover vendedor: %s", e)
            messagebox.showerror("Erro", f"Falha ao remover vendedor:\n{e}")
            return
        self._vp_vend_encerrar_formulario()
        self._vp_carregar_vendedores()
        messagebox.showinfo("Sucesso", "Vendedor removido.")

    def _vp_pl_escolher_arquivo(self):
        path = filedialog.askopenfilename(
            parent=self._vendedores_planilhas_page,
            title="Selecionar modelo de planilha",
            filetypes=[
                ("Planilha Excel", "*.xls *.xlsx"),
                ("Todos", "*.*"),
            ],
        )
        if not path:
            return
        if not path.lower().endswith((".xls", ".xlsx")):
            messagebox.showwarning(
                "Aviso",
                "Selecione um arquivo Excel (.xls ou .xlsx).",
                parent=self._vendedores_planilhas_page,
            )
            return
        base = os.path.basename(path)
        self._vp_pl_arquivo.delete(0, "end")
        self._vp_pl_arquivo.insert(0, base)

        dest = os.path.join(TEMPLATES_DIR, base)
        if os.path.abspath(path) == os.path.abspath(dest):
            return

        try:
            os.makedirs(TEMPLATES_DIR, exist_ok=True)
            if os.path.exists(dest):
                msg = (
                    f"O arquivo '{base}' já existe na pasta templates.\n"
                    "Substituir?"
                )
                if not messagebox.askyesno(
                    "Substituir?",
                    msg,
                    parent=self._vendedores_planilhas_page,
                ):
                    return
            shutil.copy2(path, dest)
        except OSError as e:
            msg_err = (
                "Não foi possível copiar o arquivo para templates:\n"
                f"{e}\n"
                "Copie manualmente para a pasta templates e informe só o "
                "nome do arquivo."
            )
            messagebox.showerror(
                "Arquivo",
                msg_err,
                parent=self._vendedores_planilhas_page,
            )

    def _vp_pl_caminho_template(self, arquivo_xls):
        if not arquivo_xls:
            return ""
        return os.path.join(TEMPLATES_DIR, arquivo_xls.strip())

    def _vp_pl_salvar(self):
        nome = self._vp_pl_nome.get().strip()
        arquivo = self._vp_pl_arquivo.get().strip()
        if not nome or not arquivo:
            messagebox.showwarning(
                "Aviso",
                "Informe o nome do modelo e o arquivo (.xls / .xlsx).",
            )
            return

        if not arquivo.lower().endswith((".xls", ".xlsx")):
            messagebox.showwarning(
                "Aviso",
                "Selecione um arquivo Excel (.xls ou .xlsx).",
            )
            return

        path = self._vp_pl_caminho_template(arquivo)
        if not os.path.isfile(path):
            messagebox.showwarning(
                "Aviso",
                f"O arquivo não foi encontrado em templates:\n{path}\n\n"
                "Use «Procurar…» para copiar o arquivo ou confira o nome.",
            )
            return

        try:
            if self._vp_pl_mode == "editar" and self._vp_pl_editing_id:
                self.db.atualizar_planilha_modelo(
                    self._vp_pl_editing_id,
                    nome,
                    arquivo,
                )
                messagebox.showinfo("Sucesso", "Modelo atualizado.")
            else:
                self.db.adicionar_planilha_modelo(nome, arquivo)
                messagebox.showinfo(
                    "Sucesso",
                    "Modelo de planilha cadastrado.",
                )
        except mysql_errors.IntegrityError:
            messagebox.showerror("Erro", "Já existe um modelo com esse nome.")
            return
        except Exception as e:
            log.error("Falha ao salvar planilha modelo: %s", e)
            messagebox.showerror("Erro", f"Falha ao salvar modelo de planilha:\n{e}")
            return

        self._vp_carregar_planilhas()
        self._vp_pl_encerrar_formulario()

    def _vp_pl_remover(self):
        pid = obter_selecionado_tree(self._vp_pl_tree)
        if not pid:
            messagebox.showwarning(
                "Aviso",
                "Selecione um modelo para remover.",
            )
            return

        msg = (
            "Remover este modelo do cadastro? "
            "(O arquivo em templates não é apagado.)"
        )
        if not messagebox.askyesno("Confirmação", msg):
            return

        try:
            self.db.remover_planilha_modelo(pid)
        except Exception as e:
            log.error("Falha ao remover planilha modelo: %s", e)
            messagebox.showerror("Erro", f"Falha ao remover modelo de planilha:\n{e}")
            return
        self._vp_pl_encerrar_formulario()
        self._vp_carregar_planilhas()
        messagebox.showinfo("Sucesso", "Modelo removido.")
