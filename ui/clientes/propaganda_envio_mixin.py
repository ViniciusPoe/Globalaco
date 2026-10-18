# -*- coding: utf-8 -*-
"""Propaganda: lógica de envio de e-mail e WhatsApp."""

from __future__ import annotations

import logging
import threading
import webbrowser
from tkinter import messagebox

log = logging.getLogger(__name__)

import customtkinter as ctk

import config as cfg
from crypto_util import decriptar
from export.messaging import enviar_email
from propaganda import (
    aplicar_placeholders_propaganda,
    propaganda_cooldown_dias,
    propaganda_whatsapp_por_dia,
    smtp_propaganda_credenciais,
    url_whatsapp,
)

from ui.clientes.propaganda_dialog_mixin import (
    _cooldown_ativo,
    _email_ok_para_envio,
    _telefone_ok_para_whatsapp,
)


class ClientesPropagandaEnvioMixin:
    """Lógica de envio (e-mail thread + WhatsApp sequência)."""

    def _prop_build_buttons(self, win):
        btn_row = ctk.CTkFrame(win, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=(0, 16))

        ctk.CTkButton(
            btn_row, text="Enviar", width=120,
            fg_color=cfg.COR_PRIMARIA, hover_color=cfg.COR_PRIMARIA_HOVER,
            command=self._prop_executar,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            btn_row, text="Fechar", width=100,
            fg_color=cfg.COR_SECUNDARIA, hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=win.destroy,
        ).pack(side="left")

    def _prop_executar(self):
        win = self._prop_win
        nome_v = self._prop_combo_v.get().strip()
        v = self._prop_vend_por_nome.get(nome_v)
        if not v or not v.get("id"):
            messagebox.showwarning("Aviso", "Selecione um vendedor.", parent=win)
            return
        vid = int(v["id"])
        modo = self._prop_modo_var.get()

        # Usar textos originais da IA (emojis intactos) se não foram editados
        usa_ia_raw = (
            hasattr(self, "_prop_ia_wa_raw")
            and not getattr(self, "_prop_ia_editado", True)
        )
        if usa_ia_raw:
            assunto = self._prop_ia_assunto_raw
            corpo_em = self._prop_ia_email_raw
            corpo_wa = self._prop_ia_wa_raw
        else:
            assunto = self._prop_assunto.get().strip()
            corpo_em = self._prop_txt_email.get("1.0", "end-1c").strip()
            corpo_wa = self._prop_txt_wa.get("1.0", "end-1c").strip()

        if modo in ("email", "ambos") and (not assunto or not corpo_em):
            messagebox.showwarning(
                "Aviso", "Preencha assunto e corpo do e-mail.", parent=win,
            )
            return
        if modo in ("whatsapp", "ambos") and not corpo_wa:
            messagebox.showwarning(
                "Aviso", "Preencha a mensagem do WhatsApp.", parent=win,
            )
            return

        v_email = (v.get("email") or "").strip()
        v_smtp_enc = (v.get("smtp_senha") or "").strip()
        v_smtp = decriptar(v_smtp_enc) if v_smtp_enc else ""
        if v_email and v_smtp:
            smtp_e, smtp_s = v_email, v_smtp
        else:
            smtp_e, smtp_s = smtp_propaganda_credenciais()
        if modo in ("email", "ambos") and (not smtp_e or not smtp_s):
            messagebox.showwarning(
                "Propaganda",
                "Configure a senha SMTP do vendedor (Vendedores > Editar) "
                "ou defina PROPAGANDA_SMTP_EMAIL / PROPAGANDA_SMTP_SENHA "
                "no arquivo .env.",
                parent=win,
            )
            return

        dias_cd = propaganda_cooldown_dias()
        clientes = []
        for cid in self._prop_ids:
            c = self.db.obter_cliente(cid)
            if c:
                clientes.append(c)

        fila_email: list[dict] = []
        fila_wa: list[dict] = []

        for c in clientes:
            cid = int(c["id"])
            if modo in ("email", "ambos") and _email_ok_para_envio(
                c.get("email") or "",
            ):
                ult = self.db.propaganda_data_ultimo_envio(vid, cid, "email")
                if not _cooldown_ativo(ult, dias_cd):
                    fila_email.append(c)
            if modo in ("whatsapp", "ambos") and _telefone_ok_para_whatsapp(
                c.get("telefone") or "",
            ):
                ultw = self.db.propaganda_data_ultimo_envio(vid, cid, "whatsapp")
                if not _cooldown_ativo(ultw, dias_cd):
                    fila_wa.append(c)

        n_wa_hoje = self.db.propaganda_whatsapp_enviados_hoje(vid)
        lim_wa_dia = propaganda_whatsapp_por_dia()
        vagas_wa = max(0, lim_wa_dia - n_wa_hoje)
        if modo in ("whatsapp", "ambos") and fila_wa:
            if vagas_wa == 0:
                if modo == "whatsapp":
                    messagebox.showwarning(
                        "WhatsApp",
                        "Limite diário de WhatsApp para este vendedor "
                        "já foi atingido.",
                        parent=win,
                    )
                    return
                fila_wa = []
                messagebox.showinfo(
                    "WhatsApp",
                    "Limite diário de WhatsApp esgotado; serão enviados "
                    "só e-mails (se houver).",
                    parent=win,
                )
            elif len(fila_wa) > vagas_wa:
                fila_wa = fila_wa[:vagas_wa]
                messagebox.showinfo(
                    "WhatsApp",
                    f"WhatsApp limitado a {vagas_wa} neste envio (teto diário).",
                    parent=win,
                )

        if modo == "email" and not fila_email:
            messagebox.showinfo(
                "Propaganda",
                "Nenhum e-mail a enviar (e-mails inválidos ou em cooldown).",
                parent=win,
            )
            return
        if modo == "whatsapp" and not fila_wa:
            messagebox.showinfo(
                "Propaganda",
                "Nenhum WhatsApp a enviar (telefones inválidos, limite "
                "diário ou cooldown).",
                parent=win,
            )
            return
        if modo == "ambos" and not fila_email and not fila_wa:
            messagebox.showinfo(
                "Propaganda",
                "Nada a enviar: confira e-mails, telefones, limites e cooldown.",
                parent=win,
            )
            return

        partes_conf = []
        if fila_email:
            txt_em = f"{len(fila_email)} e-mail(s)"
            extras = []
            if self._prop_anexos:
                extras.append(f"{len(self._prop_anexos)} anexo(s)")
            if self._prop_imagens:
                extras.append(f"{len(self._prop_imagens)} imagem(ns)")
            if extras:
                txt_em += f" com {' e '.join(extras)}"
            partes_conf.append(txt_em)
        if fila_wa:
            partes_conf.append(f"{len(fila_wa)} link(s) WhatsApp")
        if not partes_conf:
            messagebox.showinfo("Propaganda", "Nada a enviar.", parent=win)
            return
        if not messagebox.askyesno(
            "Confirmar",
            "Enviar " + " e ".join(partes_conf) + "?",
            parent=win,
        ):
            return

        def assinatura_vendedor() -> str:
            partes = [
                "", "--",
                (v.get("nome") or "").strip(),
                (v.get("telefone_exibicao") or "").strip(),
                (v.get("email") or "").strip(),
            ]
            return "\n".join(p for p in partes if p)

        erros_em: list[str] = []

        def thread_email():
            sig = assinatura_vendedor()
            for c in fila_email:
                try:
                    dest = (c.get("email") or "").strip()
                    body = aplicar_placeholders_propaganda(corpo_em, c, v)
                    if sig:
                        body = f"{body}\n\n{sig}"
                    subj = aplicar_placeholders_propaganda(assunto, c, v)
                    enviar_email(
                        smtp_e, smtp_s, dest, subj, body,
                        anexos=self._prop_anexos, imagens=self._prop_imagens,
                    )
                    self.db.propaganda_registrar_envio(vid, int(c["id"]), "email")
                except Exception as ex:
                    erros_em.append(f"{c.get('nome_empresa')}: {ex}")

            def pos_email():
                if erros_em:
                    messagebox.showwarning(
                        "E-mail",
                        "Alguns e-mails falharam:\n" + "\n".join(erros_em[:8]),
                        parent=win,
                    )
                if fila_wa:
                    self._prop_sequencia_whatsapp(fila_wa, corpo_wa, v, vid)
                else:
                    messagebox.showinfo(
                        "Concluído",
                        "Envio de propaganda finalizado.",
                        parent=win,
                    )
                    win.destroy()

            self.after(0, pos_email)

        if fila_email:
            threading.Thread(target=thread_email, daemon=True).start()
        elif fila_wa:
            self._prop_sequencia_whatsapp(fila_wa, corpo_wa, v, vid)
        else:
            messagebox.showinfo(
                "Propaganda",
                "Nada a enviar com os critérios atuais.",
                parent=win,
            )

    def _prop_sequencia_whatsapp(self, fila_wa, corpo_wa, v, vid):
        win = self._prop_win
        estado = {"i": 0}

        def proximo():
            i = estado["i"]
            if i >= len(fila_wa):
                messagebox.showinfo(
                    "Concluído",
                    "Envio de propaganda finalizado.",
                    parent=win,
                )
                win.destroy()
                return
            c = fila_wa[i]
            msg = aplicar_placeholders_propaganda(corpo_wa, c, v)
            u = url_whatsapp(c.get("telefone") or "", msg)
            if u:
                try:
                    webbrowser.open(u)
                    self.db.propaganda_registrar_envio(vid, int(c["id"]), "whatsapp")
                except Exception as e:
                    log.exception("Falha ao abrir/registrar WhatsApp para %s", c.get("nome_empresa"))
            estado["i"] = i + 1
            self.after(600, proximo)

        proximo()
