# -*- coding: utf-8 -*-
"""Lista, salvar e excluir clientes."""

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
    formatar_cnpj_cpf,
    validar_cnpj_cpf_opcional,
    validar_email,
    validar_telefone,
)


class ClientesCrudMixin:
    def _cli_carregar_lista(self):
        if not hasattr(self, "cli_tree"):
            return
        try:
            rows = self.db.listar_clientes()
        except Exception as e:
            log.error("Falha ao listar clientes: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar clientes:\n{e}")
            return

        # Carregar envios do mês para o vendedor selecionado
        envios: dict[int, dict[str, str]] = {}
        vid = None
        if hasattr(self, "_cli_filtro_vendedor"):
            nome_v = self._cli_filtro_vendedor.get().strip()
            if nome_v and nome_v != "(todos)":
                try:
                    v = self.db.obter_vendedor(nome_v)
                    if v:
                        vid = int(v["id"])
                        for e in self.db.propaganda_envios_mes_atual(vid):
                            cid = int(e["cliente_id"])
                            canal = e["canal"]
                            dt = e.get("ultima")
                            dt_str = ""
                            if dt:
                                if hasattr(dt, "strftime"):
                                    dt_str = dt.strftime("%d/%m")
                                else:
                                    try:
                                        from datetime import datetime as _dt
                                        dt_str = _dt.strptime(str(dt)[:19], "%Y-%m-%d %H:%M:%S").strftime("%d/%m")
                                    except (ValueError, TypeError):
                                        dt_str = str(dt)[:10]
                            envios.setdefault(cid, {})[canal] = dt_str
                except Exception as ex:
                    log.warning("Erro ao carregar envios do mês: %s", ex)

            # Atualizar lista de vendedores no combo
            try:
                vends = self.db.listar_vendedores()
                nomes = ["(todos)"] + [
                    vv.get("nome", "") for vv in vends if vv.get("nome")
                ]
                self._cli_filtro_vendedor.configure(values=nomes)
            except Exception:
                pass

        tem_filtro = vid is not None

        try:
            obs_ids = self.db.ids_clientes_com_observacao()
        except Exception:
            obs_ids = set()

        def colunas_fn(c):
            cid = int(c["id"])
            info = envios.get(cid, {})
            return (
                c["id"],
                c.get("nome_empresa", "") or "",
                c.get("cidade", "") or "",
                c.get("cnpj_cpf", "") or "",
                c.get("telefone", "") or "",
                c.get("whatsapp", "") or "",
                c.get("email", "") or "",
                c.get("contato", "") or "",
                "Sim" if cid in obs_ids else "",
                info.get("email", "") if tem_filtro else "",
                info.get("whatsapp", "") if tem_filtro else "",
            )

        tags_fn = None
        if tem_filtro:
            def tags_fn(idx, c):
                cid = int(c["id"])
                info = envios.get(cid, {})
                has_email = "email" in info
                has_wa = "whatsapp" in info
                parity = "even" if idx % 2 == 0 else "odd"
                if has_email and has_wa:
                    return (f"ambos_{parity}",)
                elif has_email or has_wa:
                    return (f"parcial_{parity}",)
                return (parity,)

        preencher_tree_simples(
            self.cli_tree, rows, colunas_fn=colunas_fn, tags_fn=tags_fn,
        )

    def _cli_salvar(self):
        empresa = self.cli_empresa_entry.get().strip()
        if not empresa:
            marcar_campo_invalido(self.cli_empresa_entry)
            messagebox.showwarning("Aviso", "Informe o nome da empresa.")
            return
        limpar_campo_invalido(self.cli_empresa_entry)

        cnpj_raw = self.cli_cnpj_entry.get().strip()
        if not validar_cnpj_cpf_opcional(cnpj_raw):
            marcar_campo_invalido(self.cli_cnpj_entry)
            messagebox.showwarning(
                "Aviso",
                "CNPJ ou CPF inválido. Informe 11 dígitos (CPF) ou 14 (CNPJ), "
                "ou deixe em branco.",
            )
            return
        limpar_campo_invalido(self.cli_cnpj_entry)
        cnpj_fmt = formatar_cnpj_cpf(cnpj_raw) if cnpj_raw else ""

        tel = self.cli_tel_entry.get().strip()
        if tel and not validar_telefone(tel):
            marcar_campo_invalido(self.cli_tel_entry)
            messagebox.showwarning(
                "Aviso",
                "Telefone inválido. Use o formato (XX) XXXXX-XXXX.",
            )
            return
        limpar_campo_invalido(self.cli_tel_entry)

        whatsapp = self.cli_whatsapp_entry.get().strip()
        if whatsapp and not validar_telefone(whatsapp):
            marcar_campo_invalido(self.cli_whatsapp_entry)
            messagebox.showwarning(
                "Aviso",
                "WhatsApp inválido. Use o formato (XX) XXXXX-XXXX.",
            )
            return
        limpar_campo_invalido(self.cli_whatsapp_entry)

        email = self.cli_email_entry.get().strip()
        if not validar_email(email):
            marcar_campo_invalido(self.cli_email_entry)
            messagebox.showwarning("Aviso", "E-mail em formato inválido.")
            return
        limpar_campo_invalido(self.cli_email_entry)

        contato = self.cli_contato_entry.get().strip()
        cidade = self.cli_cidade_entry.get().strip()

        try:
            if self.cli_mode == "editar" and self.cli_editing_id:
                self.db.atualizar_cliente(
                    self.cli_editing_id,
                    empresa,
                    cnpj_fmt,
                    tel,
                    email,
                    contato,
                    cidade=cidade,
                    whatsapp=whatsapp,
                )
                messagebox.showinfo("Sucesso", "Cliente atualizado.")
            else:
                self.db.adicionar_cliente(
                    empresa, cnpj_fmt, tel, email, contato,
                    cidade=cidade, whatsapp=whatsapp,
                )
                messagebox.showinfo("Sucesso", "Cliente cadastrado.")
        except Exception as e:
            log.error("Falha ao salvar cliente: %s", e)
            messagebox.showerror("Erro", f"Falha ao salvar cliente:\n{e}")
            return

        self._cli_carregar_lista()
        self._cli_encerrar_formulario()

    def _cli_remover(self):
        cid = obter_selecionado_tree(self.cli_tree)
        if not cid:
            messagebox.showwarning(
                "Aviso",
                "Selecione um cliente para remover.",
            )
            return

        if not messagebox.askyesno(
            "Confirmação",
            "Remover este cliente do cadastro?",
        ):
            return

        try:
            self.db.remover_cliente(cid)
        except Exception as e:
            log.error("Falha ao remover cliente: %s", e)
            messagebox.showerror("Erro", f"Falha ao remover cliente:\n{e}")
            return
        self._cli_encerrar_formulario()
        self._cli_carregar_lista()
        messagebox.showinfo("Sucesso", "Cliente removido.")
