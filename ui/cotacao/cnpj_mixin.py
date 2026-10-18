# -*- coding: utf-8 -*-
"""Consulta CNPJ/CPF em thread (API externa)."""

from tkinter import messagebox

from cnpj_util import formatar_cnpj_cpf, validar_cnpj, validar_cpf
from ui.cotacao.lazy_loaders import lazy_cnpj
from utils import safe_thread


class CotacaoCnpjMixin:
    def _buscar_cnpj(self):
        buscar_cnpj, formatar_cnpj, _ = lazy_cnpj()
        digits = "".join(c for c in self.cnpj_entry.get() if c.isdigit())

        if len(digits) == 11:
            # CPF: valida dígitos verificadores, mas não faz busca em API
            if not validar_cpf(digits):
                messagebox.showwarning("Aviso", "CPF inválido. Verifique os dígitos.")
                return
            # Apenas formata e mantém o CPF no campo — sem consulta externa
            self.cnpj_entry.delete(0, "end")
            self.cnpj_entry.insert(0, formatar_cnpj_cpf(digits))
            self.cnpj_status.configure(text="CPF válido.", text_color="green")
            return

        if len(digits) != 14 or not validar_cnpj(digits):
            messagebox.showwarning(
                "Aviso",
                "CNPJ inválido. Informe 14 dígitos (CNPJ) ou 11 dígitos (CPF).",
            )
            return

        self.cnpj_btn.configure(state="disabled", text="Buscando...")
        self.cnpj_status.configure(text="Consultando API...", text_color="orange")

        def _on_done(dados):
            self._preencher_cnpj(dados)

        def _on_error(ex):
            self.cnpj_btn.configure(state="normal", text="Buscar")
            self.cnpj_status.configure(text="Erro na consulta", text_color="red")
            messagebox.showerror("Erro CNPJ", f"Falha ao buscar CNPJ:\n{ex}")

        safe_thread(
            target=lambda: buscar_cnpj(digits),
            on_done=_on_done,
            on_error=_on_error,
            widget=self,
        )

    def _preencher_cnpj(self, dados):
        self.cnpj_btn.configure(state="normal", text="Buscar")
        if not dados:
            self.cnpj_status.configure(text="Erro na consulta", text_color="red")
            return
        self.cnpj_status.configure(text="Dados encontrados!", text_color="green")
        _, formatar_cnpj, _ = lazy_cnpj()
        for key in self.client_fields:
            self.client_fields[key].delete(0, "end")
            self.client_fields[key].insert(0, dados.get(key, ""))
        self.cnpj_entry.delete(0, "end")
        self.cnpj_entry.insert(0, formatar_cnpj(dados.get("cnpj", "")))
