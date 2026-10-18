# -*- coding: utf-8 -*-
"""Propaganda: construção da UI do diálogo de envio (3 abas)."""

from __future__ import annotations

import logging
import os
import threading
from tkinter import filedialog, messagebox, simpledialog

import customtkinter as ctk

log = logging.getLogger(__name__)

import config as cfg
from propaganda import (
    gerar_textos_propaganda_ia,
    propaganda_cooldown_dias,
    propaganda_max_clientes_lote,
    propaganda_whatsapp_por_dia,
)
from ui.components import ScrollablePageShell
from validators import validar_email, validar_telefone


def _email_ok_para_envio(email: str) -> bool:
    e = (email or "").strip()
    return bool(e) and validar_email(e)


def _telefone_ok_para_whatsapp(tel: str) -> bool:
    t = (tel or "").strip()
    return bool(t) and validar_telefone(t)


def _cooldown_ativo(ultimo_em, dias: int = 30) -> bool:
    """Retorna True se o último envio ocorreu há menos de `dias` dias."""
    from datetime import datetime, timedelta

    if not ultimo_em:
        return False
    if isinstance(ultimo_em, str):
        try:
            ultimo_em = datetime.strptime(ultimo_em[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return True
    try:
        return (datetime.now() - ultimo_em) < timedelta(days=dias)
    except (TypeError, AttributeError):
        return True


class ClientesPropagandaDialogMixin:
    """Construção do diálogo de propaganda com 3 abas."""

    def _cli_ids_selecionados(self) -> list[int]:
        if not hasattr(self, "cli_tree"):
            return []
        out: list[int] = []
        for iid in self.cli_tree.selection():
            try:
                out.append(int(iid))
            except (ValueError, TypeError):
                continue
        return out

    def _cli_abrir_propaganda(self):
        ids = self._cli_ids_selecionados()
        if not ids:
            messagebox.showwarning(
                "Aviso",
                "Selecione um ou mais clientes na lista (até "
                f"{propaganda_max_clientes_lote()} por vez).",
            )
            return
        lim = propaganda_max_clientes_lote()
        if len(ids) > lim:
            messagebox.showwarning(
                "Aviso",
                f"No máximo {lim} clientes por envio. "
                f"Você selecionou {len(ids)}.",
            )
            return

        win = ctk.CTkToplevel(self._clientes_page)
        win.title("Propaganda — e-mail / WhatsApp")
        win.geometry("950x750")
        win.minsize(850, 650)
        win.grab_set()

        self._prop_win = win
        self._prop_ids = ids

        self._prop_build_header(win, ids, lim)

        tabview = ctk.CTkTabview(win, fg_color=cfg.COR_FUNDO)
        tabview.pack(fill="both", expand=True, padx=16, pady=(0, 8))
        self._prop_tabview = tabview

        tab_enviar = tabview.add("Enviar")
        tab_modelos = tabview.add("Modelos")
        tab_treino = tabview.add("Treinamento I.A.")

        self._prop_build_tab_enviar(tab_enviar)
        self._prop_build_tab_modelos(tab_modelos)
        self._prop_build_tab_treinamento(tab_treino)

        self._prop_atualizar_resumo()

    def _prop_build_header(self, win, ids, lim):
        top = ctk.CTkFrame(win, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        top.pack(fill="x", padx=16, pady=(16, 8))
        ctk.CTkLabel(
            top,
            text=f"Clientes selecionados: {len(ids)}",
            font=cfg.FONTE_SUBTITULO,
        ).pack(anchor="w", padx=14, pady=(10, 4))
        ctk.CTkLabel(
            top,
            text=(
                f"Até {lim} por lote. E-mail e WhatsApp: cooldown de "
                f"{propaganda_cooldown_dias()} dias por vendedor e cliente "
                "(cada canal separado). WhatsApp: "
                f"no máximo {propaganda_whatsapp_por_dia()} por dia por "
                "vendedor (abre o link wa.me no navegador)."
            ),
            font=cfg.FONTE_PEQUENA,
            text_color="gray40",
            wraplength=900,
            justify="left",
        ).pack(anchor="w", padx=14, pady=(0, 10))

    # =====================================================================
    # ABA ENVIAR
    # =====================================================================

    def _prop_build_tab_enviar(self, tab):
        body = ctk.CTkScrollableFrame(tab, fg_color=cfg.COR_FUNDO)
        body.pack(fill="both", expand=True)

        # Vendedor
        row_v = ctk.CTkFrame(body, fg_color="transparent")
        row_v.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(row_v, text="Vendedor:", width=120, anchor="w").pack(
            side="left",
        )
        try:
            vends = self.db.listar_vendedores()
        except Exception as e:
            log.error("Falha ao listar vendedores: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar vendedores:\n{e}")
            vends = []
        nomes_v = [v.get("nome") or "" for v in vends if v.get("nome")]
        self._prop_vend_por_nome = {v["nome"]: v for v in vends}
        self._prop_combo_v = ctk.CTkComboBox(
            row_v, width=360, values=nomes_v or ["—"],
        )
        if nomes_v:
            self._prop_combo_v.set(nomes_v[0])
        self._prop_combo_v.pack(side="left")

        # Modo de envio
        row_m = ctk.CTkFrame(body, fg_color="transparent")
        row_m.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(row_m, text="Enviar:", width=120, anchor="w").pack(
            side="left",
        )
        self._prop_modo_var = ctk.StringVar(value="email")
        for txt, val in (
            ("Só e-mail", "email"),
            ("Só WhatsApp", "whatsapp"),
            ("E-mail e WhatsApp", "ambos"),
        ):
            ctk.CTkRadioButton(
                row_m, text=txt, variable=self._prop_modo_var,
                value=val, width=140,
            ).pack(side="left", padx=(0, 12))

        # Template selector
        row_tpl = ctk.CTkFrame(body, fg_color="transparent")
        row_tpl.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(row_tpl, text="Modelo salvo:", width=120, anchor="w").pack(
            side="left",
        )
        self._prop_combo_tpl = ctk.CTkComboBox(
            row_tpl, width=280, values=["(nenhum)"],
        )
        self._prop_combo_tpl.set("(nenhum)")
        self._prop_combo_tpl.pack(side="left", padx=(0, 8))
        self._prop_atualizar_lista_modelos()

        # ── Campos dinâmicos (email / whatsapp) ──

        # Frame email
        self._prop_frame_email = ctk.CTkFrame(body, fg_color="transparent")
        self._prop_assunto = ctk.CTkEntry(
            self._prop_frame_email, placeholder_text="Assunto do e-mail", height=32,
        )
        ctk.CTkLabel(
            self._prop_frame_email, text="Assunto (e-mail):", anchor="w",
        ).pack(fill="x", pady=(4, 2))
        self._prop_assunto.pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(
            self._prop_frame_email, text="Corpo do e-mail:", anchor="w",
        ).pack(fill="x")
        self._prop_txt_email = ctk.CTkTextbox(self._prop_frame_email, height=120)
        self._prop_txt_email.pack(fill="x", pady=(2, 8))

        # Frame whatsapp
        self._prop_frame_wa = ctk.CTkFrame(body, fg_color="transparent")
        ctk.CTkLabel(
            self._prop_frame_wa, text="Mensagem WhatsApp:", anchor="w",
        ).pack(fill="x")
        self._prop_txt_wa = ctk.CTkTextbox(self._prop_frame_wa, height=100)
        self._prop_txt_wa.pack(fill="x", pady=(2, 8))

        # Attachments (only for email)
        self._prop_frame_anexos = ctk.CTkFrame(body, fg_color="transparent")
        self._prop_build_attachments(self._prop_frame_anexos)

        # I.A.
        self._prop_build_ia(body)

        # Resumo
        self._prop_resumo_label = ctk.CTkLabel(
            body, text="", font=cfg.FONTE_PEQUENA,
            text_color=cfg.COR_PRIMARIA, anchor="w", justify="left",
        )
        self._prop_resumo_label.pack(fill="x", pady=(4, 8))

        # Buttons
        self._prop_build_buttons(self._prop_win)

        # Bindings
        self._prop_combo_tpl.configure(command=self._prop_on_tpl_change)
        self._prop_combo_v.configure(
            command=lambda _x: self._prop_atualizar_resumo(),
        )
        self._prop_modo_var.trace_add(
            "write", lambda *_: self._prop_on_modo_change(),
        )
        self._prop_txt_email.bind(
            "<KeyRelease>", lambda _: self._prop_atualizar_resumo(),
        )
        self._prop_txt_wa.bind(
            "<KeyRelease>", lambda _: self._prop_atualizar_resumo(),
        )
        self._prop_assunto.bind(
            "<KeyRelease>", lambda _: self._prop_atualizar_resumo(),
        )

        # Mostrar campos iniciais
        self._prop_on_modo_change()

    def _prop_on_modo_change(self):
        """Mostra/oculta campos de e-mail e WhatsApp conforme o modo."""
        modo = self._prop_modo_var.get()

        self._prop_frame_email.pack_forget()
        self._prop_frame_wa.pack_forget()
        self._prop_frame_anexos.pack_forget()

        # Re-pack na ordem correta (antes da I.A.)
        if modo in ("email", "ambos"):
            self._prop_frame_email.pack(fill="x", before=self._prop_frame_ia)
        if modo in ("whatsapp", "ambos"):
            self._prop_frame_wa.pack(fill="x", before=self._prop_frame_ia)
        if modo in ("email", "ambos"):
            self._prop_frame_anexos.pack(fill="x", before=self._prop_frame_ia)

        self._prop_atualizar_lista_modelos()
        self._prop_atualizar_resumo()

    def _prop_atualizar_lista_modelos(self):
        """Atualiza lista de modelos compatíveis com o modo selecionado."""
        modo = self._prop_modo_var.get()
        try:
            modelos = self.db.listar_propaganda_modelos()
        except Exception:
            modelos = []
        compat = []
        for m in modelos:
            t = m.get("tipo", "ambos")
            if modo == "email" and t in ("email", "ambos"):
                compat.append(m)
            elif modo == "whatsapp" and t in ("whatsapp", "ambos"):
                compat.append(m)
            elif modo == "ambos":
                compat.append(m)
        tpl_labels = ["(nenhum)"] + [m.get("titulo") or "" for m in compat]
        self._prop_combo_tpl.configure(values=tpl_labels)
        if self._prop_combo_tpl.get() not in tpl_labels:
            self._prop_combo_tpl.set("(nenhum)")

    def _prop_build_attachments(self, parent):
        self._prop_anexos: list[str] = []
        self._prop_imagens: list[str] = []

        btn_row = ctk.CTkFrame(parent, fg_color="transparent")
        btn_row.pack(fill="x", pady=(0, 4))
        ctk.CTkButton(
            btn_row, text="Anexar arquivos", width=140,
            fg_color=cfg.COR_SECUNDARIA, hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=self._prop_add_anexos,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            btn_row, text="Adicionar imagens", width=150,
            fg_color=cfg.COR_INFO, hover_color=cfg.COR_INFO_HOVER,
            command=self._prop_add_imagens,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            btn_row, text="Limpar todos", width=110,
            fg_color=cfg.COR_PERIGO, hover_color=cfg.COR_PERIGO_HOVER,
            command=self._prop_limpar_anexos,
        ).pack(side="left")

        self._prop_lbl_anexos = ctk.CTkLabel(
            parent, text="Anexos: nenhum",
            font=cfg.FONTE_HELPER, text_color="gray40", anchor="w",
        )
        self._prop_lbl_anexos.pack(fill="x", pady=(2, 0))
        self._prop_lbl_imagens = ctk.CTkLabel(
            parent, text="Imagens (inline): nenhuma",
            font=cfg.FONTE_HELPER, text_color="gray40", anchor="w",
        )
        self._prop_lbl_imagens.pack(fill="x", pady=(0, 2))

    def _prop_atualizar_labels_anexos(self):
        if self._prop_anexos:
            nomes = [os.path.basename(p) for p in self._prop_anexos]
            self._prop_lbl_anexos.configure(
                text=f"Anexos ({len(self._prop_anexos)}): {', '.join(nomes)}",
                text_color=cfg.COR_PRIMARIA,
            )
        else:
            self._prop_lbl_anexos.configure(
                text="Anexos: nenhum", text_color="gray40",
            )
        if self._prop_imagens:
            nomes = [os.path.basename(p) for p in self._prop_imagens]
            self._prop_lbl_imagens.configure(
                text=f"Imagens inline ({len(self._prop_imagens)}): {', '.join(nomes)}",
                text_color=cfg.COR_PRIMARIA,
            )
        else:
            self._prop_lbl_imagens.configure(
                text="Imagens (inline): nenhuma", text_color="gray40",
            )

    def _prop_add_anexos(self):
        paths = filedialog.askopenfilenames(
            title="Selecionar anexos",
            filetypes=[
                ("Todos", "*.*"), ("PDF", "*.pdf"),
                ("Excel", "*.xlsx *.xls"), ("Word", "*.docx *.doc"),
            ],
            parent=self._prop_win,
        )
        for p in paths:
            if p and p not in self._prop_anexos:
                self._prop_anexos.append(p)
        self._prop_atualizar_labels_anexos()

    def _prop_add_imagens(self):
        paths = filedialog.askopenfilenames(
            title="Selecionar imagens (aparecem no corpo do e-mail)",
            filetypes=[("Imagens", "*.png *.jpg *.jpeg *.gif *.webp *.bmp")],
            parent=self._prop_win,
        )
        for p in paths:
            if p and p not in self._prop_imagens:
                self._prop_imagens.append(p)
        self._prop_atualizar_labels_anexos()

    def _prop_limpar_anexos(self):
        self._prop_anexos.clear()
        self._prop_imagens.clear()
        self._prop_atualizar_labels_anexos()

    def _prop_build_ia(self, body):
        self._prop_frame_ia = ctk.CTkFrame(body, fg_color="transparent")
        self._prop_frame_ia.pack(fill="x")

        ctk.CTkLabel(
            self._prop_frame_ia,
            text=(
                "I.A.: descreva o que quer comunicar. "
                "Backend configurável via PROPAGANDA_IA_BACKEND no .env "
                "(ollama, openai/Groq, LM Studio)."
            ),
            font=cfg.FONTE_HELPER, text_color="gray45", anchor="w",
            wraplength=900, justify="left",
        ).pack(fill="x", pady=(4, 2))
        self._prop_ia_prompt = ctk.CTkTextbox(self._prop_frame_ia, height=72)
        self._prop_ia_prompt.pack(fill="x", pady=(0, 6))
        self._prop_ia_prompt.insert(
            "1.0",
            "Ex.: mensagem de marketing apelativa sobre tubos galvanizados em "
            "promoção para construtoras, tom profissional.",
        )
        btn_ia_row = ctk.CTkFrame(self._prop_frame_ia, fg_color="transparent")
        btn_ia_row.pack(fill="x", pady=(0, 8))

        self._prop_btn_gerar_ia = ctk.CTkButton(
            btn_ia_row,
            text="Gerar textos com I.A.",
            width=240, fg_color=cfg.COR_ROXO, hover_color=cfg.COR_ROXO_HOVER,
            command=self._prop_gerar_com_ia,
        )
        self._prop_btn_gerar_ia.pack(side="left")

        ctk.CTkLabel(
            self._prop_frame_ia,
            text="Placeholders: {empresa} {contato} {vendedor} {produto} {telefone_vendedor}",
            font=cfg.FONTE_HELPER, text_color="gray45", anchor="w",
        ).pack(fill="x", pady=(0, 6))

    def _prop_gerar_com_ia(self):
        raw = self._prop_ia_prompt.get("1.0", "end-1c").strip()
        if not raw:
            messagebox.showwarning(
                "I.A.",
                "Escreva o que deseja (tom, tema, público, oferta…).",
                parent=self._prop_win,
            )
            return
        self._prop_btn_gerar_ia.configure(state="disabled", text="Gerando…")
        self._prop_win.update_idletasks()

        modo = self._prop_modo_var.get()

        def worker():
            a, em, wa, err = gerar_textos_propaganda_ia(raw)

            def done():
                self._prop_btn_gerar_ia.configure(
                    state="normal", text="Gerar textos com I.A.",
                )
                if err:
                    messagebox.showerror("I.A.", err, parent=self._prop_win)
                    return
                self._prop_ia_assunto_raw = a or ""
                self._prop_ia_email_raw = em or ""
                self._prop_ia_wa_raw = wa or ""
                self._prop_ia_editado = False

                if modo in ("email", "ambos"):
                    self._prop_assunto.delete(0, "end")
                    self._prop_assunto.insert(0, a or "")
                    self._prop_txt_email.delete("1.0", "end")
                    self._prop_txt_email.insert("1.0", em or "")
                if modo in ("whatsapp", "ambos"):
                    self._prop_txt_wa.delete("1.0", "end")
                    self._prop_txt_wa.insert("1.0", wa or "")

                def _marcar_editado(ev=None):
                    self._prop_ia_editado = True

                self._prop_txt_email.bind("<Key>", _marcar_editado)
                self._prop_txt_wa.bind("<Key>", _marcar_editado)
                self._prop_assunto.bind("<Key>", _marcar_editado)

                self._prop_atualizar_resumo()
                messagebox.showinfo(
                    "I.A.",
                    "Textos gerados. Emojis podem não aparecer aqui, "
                    "mas serão enviados corretamente.",
                    parent=self._prop_win,
                )

            self.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def _prop_on_tpl_change(self, _choice=None):
        tit = self._prop_combo_tpl.get().strip()
        if tit == "(nenhum)":
            return
        try:
            modelos = self.db.listar_propaganda_modelos()
        except Exception as e:
            log.error("Falha ao listar modelos de propaganda: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar modelos:\n{e}")
            return
        rows = {m.get("titulo") or "": m for m in modelos}
        m = rows.get(tit)
        if not m:
            return
        self._prop_ia_assunto_raw = (m.get("assunto_email") or "").strip()
        self._prop_ia_email_raw = m.get("corpo_email") or ""
        self._prop_ia_wa_raw = m.get("corpo_whatsapp") or ""
        self._prop_ia_editado = False

        modo = self._prop_modo_var.get()
        if modo in ("email", "ambos"):
            self._prop_assunto.delete(0, "end")
            self._prop_assunto.insert(0, self._prop_ia_assunto_raw)
            self._prop_txt_email.delete("1.0", "end")
            self._prop_txt_email.insert("1.0", self._prop_ia_email_raw)
        if modo in ("whatsapp", "ambos"):
            self._prop_txt_wa.delete("1.0", "end")
            self._prop_txt_wa.insert("1.0", self._prop_ia_wa_raw)

        def _marcar_editado(ev=None):
            self._prop_ia_editado = True

        self._prop_txt_email.bind("<Key>", _marcar_editado)
        self._prop_txt_wa.bind("<Key>", _marcar_editado)
        self._prop_assunto.bind("<Key>", _marcar_editado)
        self._prop_atualizar_resumo()

    def _prop_atualizar_resumo(self):
        nome_v = self._prop_combo_v.get().strip()
        v = self._prop_vend_por_nome.get(nome_v)
        vid = int(v["id"]) if v and v.get("id") is not None else None
        modo = self._prop_modo_var.get()
        dias_cd = propaganda_cooldown_dias()
        try:
            n_wa_hoje = (
                self.db.propaganda_whatsapp_enviados_hoje(vid)
                if vid is not None else 0
            )
        except Exception as e:
            log.error("Falha ao consultar WhatsApp enviados hoje: %s", e)
            return
        wa_resto = max(0, propaganda_whatsapp_por_dia() - n_wa_hoje)

        clientes = []
        for cid in self._prop_ids:
            try:
                c = self.db.obter_cliente(cid)
            except Exception:
                continue
            if c:
                clientes.append(c)

        ne = nw = be = bw = 0
        for c in clientes:
            cid = int(c["id"])
            em_ok = _email_ok_para_envio(c.get("email") or "")
            tel_ok = _telefone_ok_para_whatsapp(c.get("telefone") or "")
            try:
                if modo in ("email", "ambos") and em_ok and vid is not None:
                    ult = self.db.propaganda_data_ultimo_envio(vid, cid, "email")
                    if _cooldown_ativo(ult, dias_cd):
                        be += 1
                    else:
                        ne += 1
                if modo in ("whatsapp", "ambos") and tel_ok and vid is not None:
                    ultw = self.db.propaganda_data_ultimo_envio(vid, cid, "whatsapp")
                    if _cooldown_ativo(ultw, dias_cd):
                        bw += 1
                    else:
                        nw += 1
            except Exception:
                continue

        partes = []
        if modo in ("email", "ambos"):
            partes.append(
                f"E-mail: {ne} elegível(is); {be} em cooldown ({dias_cd}d).",
            )
        if modo in ("whatsapp", "ambos"):
            partes.append(
                f"WhatsApp: {nw} elegível(is); {bw} em cooldown ({dias_cd}d). "
                f"Vagas hoje (vendedor): {wa_resto}.",
            )
        self._prop_resumo_label.configure(text="\n".join(partes))

    # =====================================================================
    # ABA MODELOS
    # =====================================================================

    def _prop_build_tab_modelos(self, tab):
        from tkinter import ttk

        body = ctk.CTkScrollableFrame(tab, fg_color=cfg.COR_FUNDO)
        body.pack(fill="both", expand=True)

        # Tipo filter
        row_tipo = ctk.CTkFrame(body, fg_color="transparent")
        row_tipo.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(row_tipo, text="Tipo:", width=80, anchor="w").pack(side="left")
        self._mod_tipo_var = ctk.StringVar(value="email")
        for txt, val in (
            ("E-mail", "email"),
            ("WhatsApp", "whatsapp"),
        ):
            ctk.CTkRadioButton(
                row_tipo, text=txt, variable=self._mod_tipo_var,
                value=val, width=120,
            ).pack(side="left", padx=(0, 12))
        self._mod_tipo_var.trace_add("write", lambda *_: self._mod_on_tipo_change())

        # Treeview
        cols_mod = [
            ("id", "ID", 40, "center"),
            ("titulo", "Titulo", 250, "w"),
            ("tipo", "Tipo", 80, "center"),
        ]
        tree_frame = ctk.CTkFrame(body, fg_color="white", corner_radius=6)
        tree_frame.pack(fill="x", pady=(0, 8))
        col_ids = [c[0] for c in cols_mod]
        self._mod_tree = ttk.Treeview(
            tree_frame, columns=col_ids, show="headings", height=6,
        )
        for cid, heading, width, anchor in cols_mod:
            self._mod_tree.heading(cid, text=heading)
            self._mod_tree.column(cid, width=width, anchor=anchor)
        self._mod_tree.pack(fill="x", padx=4, pady=4)
        ScrollablePageShell.registrar_scroll_interno(self._mod_tree)
        self._mod_tree.bind("<<TreeviewSelect>>", lambda _: self._mod_on_select())

        # Fields
        self._mod_fields_frame = ctk.CTkFrame(body, fg_color="transparent")
        self._mod_fields_frame.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            self._mod_fields_frame, text="Nome do modelo:", anchor="w",
        ).pack(fill="x")
        self._mod_titulo_entry = ctk.CTkEntry(
            self._mod_fields_frame, placeholder_text="Nome do modelo...", height=32,
        )
        self._mod_titulo_entry.pack(fill="x", pady=(2, 6))

        # Email fields frame
        self._mod_email_frame = ctk.CTkFrame(self._mod_fields_frame, fg_color="transparent")
        ctk.CTkLabel(
            self._mod_email_frame, text="Assunto:", anchor="w",
        ).pack(fill="x")
        self._mod_assunto_entry = ctk.CTkEntry(
            self._mod_email_frame, placeholder_text="Assunto do e-mail...", height=32,
        )
        self._mod_assunto_entry.pack(fill="x", pady=(2, 6))
        ctk.CTkLabel(
            self._mod_email_frame, text="Corpo do e-mail:", anchor="w",
        ).pack(fill="x")
        self._mod_email_text = ctk.CTkTextbox(self._mod_email_frame, height=100)
        self._mod_email_text.pack(fill="x", pady=(2, 6))

        # WhatsApp fields frame
        self._mod_wa_frame = ctk.CTkFrame(self._mod_fields_frame, fg_color="transparent")
        ctk.CTkLabel(
            self._mod_wa_frame, text="Mensagem WhatsApp:", anchor="w",
        ).pack(fill="x")
        self._mod_wa_text = ctk.CTkTextbox(self._mod_wa_frame, height=80)
        self._mod_wa_text.pack(fill="x", pady=(2, 6))

        ctk.CTkLabel(
            self._mod_fields_frame,
            text="Placeholders: {empresa} {contato} {vendedor} {produto} {telefone_vendedor}",
            font=cfg.FONTE_HELPER, text_color="gray45", anchor="w",
        ).pack(fill="x", pady=(0, 6))

        # I.A.
        self._mod_ia_frame = ctk.CTkFrame(body, fg_color="transparent")
        self._mod_ia_frame.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(
            self._mod_ia_frame,
            text=(
                "I.A.: descreva o modelo que deseja gerar. "
                "A geração respeita o tipo selecionado acima."
            ),
            font=cfg.FONTE_HELPER,
            text_color="gray45",
            anchor="w",
            wraplength=900,
            justify="left",
        ).pack(fill="x", pady=(2, 2))
        self._mod_ia_prompt = ctk.CTkTextbox(self._mod_ia_frame, height=72)
        self._mod_ia_prompt.pack(fill="x", pady=(0, 6))
        self._mod_ia_prompt.insert(
            "1.0",
            "Ex.: modelo comercial para construtoras sobre tubos galvanizados, "
            "tom profissional e direto.",
        )
        mod_ia_btn_row = ctk.CTkFrame(self._mod_ia_frame, fg_color="transparent")
        mod_ia_btn_row.pack(fill="x", pady=(0, 4))
        self._mod_btn_gerar_ia = ctk.CTkButton(
            mod_ia_btn_row,
            text="Gerar modelo com I.A.",
            width=220,
            fg_color=cfg.COR_ROXO,
            hover_color=cfg.COR_ROXO_HOVER,
            command=self._mod_gerar_com_ia,
        )
        self._mod_btn_gerar_ia.pack(side="left")

        # Buttons
        btn_row = ctk.CTkFrame(body, fg_color="transparent")
        btn_row.pack(fill="x", pady=(0, 8))
        ctk.CTkButton(
            btn_row, text="Salvar modelo", width=130,
            fg_color=cfg.COR_VERDE_SEC, hover_color=cfg.COR_VERDE_SEC_HOVER,
            command=self._mod_salvar,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            btn_row, text="Remover selecionado", width=160,
            fg_color=cfg.COR_PERIGO, hover_color=cfg.COR_PERIGO_HOVER,
            command=self._mod_remover,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            btn_row, text="Limpar campos", width=120,
            fg_color=cfg.COR_SECUNDARIA, hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=self._mod_limpar,
        ).pack(side="left")

        self._mod_on_tipo_change()
        self._mod_carregar_lista()

    def _mod_on_tipo_change(self):
        tipo = self._mod_tipo_var.get()
        self._mod_email_frame.pack_forget()
        self._mod_wa_frame.pack_forget()
        if tipo == "email":
            self._mod_email_frame.pack(fill="x")
        elif tipo == "whatsapp":
            self._mod_wa_frame.pack(fill="x")

    def _mod_gerar_com_ia(self):
        raw = self._mod_ia_prompt.get("1.0", "end-1c").strip()
        if not raw:
            messagebox.showwarning(
                "I.A.",
                "Escreva o que deseja para o modelo antes de gerar.",
                parent=self._prop_win,
            )
            return
        self._mod_btn_gerar_ia.configure(state="disabled", text="Gerando…")
        self._prop_win.update_idletasks()

        tipo = self._mod_tipo_var.get()

        def worker():
            assunto, corpo_email, corpo_wa, err = gerar_textos_propaganda_ia(raw)

            def done():
                self._mod_btn_gerar_ia.configure(
                    state="normal", text="Gerar modelo com I.A.",
                )
                if err:
                    messagebox.showerror("I.A.", err, parent=self._prop_win)
                    return

                if tipo == "email":
                    self._mod_assunto_entry.delete(0, "end")
                    self._mod_assunto_entry.insert(0, assunto or "")
                    self._mod_email_text.delete("1.0", "end")
                    self._mod_email_text.insert("1.0", corpo_email or "")
                elif tipo == "whatsapp":
                    self._mod_wa_text.delete("1.0", "end")
                    self._mod_wa_text.insert("1.0", corpo_wa or "")

                messagebox.showinfo(
                    "I.A.",
                    "Modelo gerado e aplicado aos campos da aba.",
                    parent=self._prop_win,
                )

            self.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def _mod_carregar_lista(self):
        try:
            modelos = self.db.listar_propaganda_modelos()
        except Exception:
            modelos = []
        self._mod_tree.delete(*self._mod_tree.get_children())
        _TIPO_LABEL = {"email": "E-mail", "whatsapp": "WhatsApp", "ambos": "Ambos"}
        for idx, m in enumerate(modelos, start=1):
            self._mod_tree.insert("", "end", iid=str(m["id"]), values=(
                idx,
                m.get("titulo", ""),
                _TIPO_LABEL.get(m.get("tipo", "ambos"), m.get("tipo", "")),
            ))

    def _mod_on_select(self):
        sel = self._mod_tree.selection()
        if not sel:
            return
        mid = int(sel[0])
        try:
            modelos = self.db.listar_propaganda_modelos()
        except Exception:
            return
        m = None
        for mod in modelos:
            if int(mod["id"]) == mid:
                m = mod
                break
        if not m:
            return

        tipo = m.get("tipo", "ambos")
        self._mod_titulo_entry.delete(0, "end")
        self._mod_titulo_entry.insert(0, m.get("titulo", ""))

        if tipo in ("email", "ambos"):
            self._mod_tipo_var.set("email")
            self._mod_assunto_entry.delete(0, "end")
            self._mod_assunto_entry.insert(0, m.get("assunto_email", ""))
            self._mod_email_text.delete("1.0", "end")
            self._mod_email_text.insert("1.0", m.get("corpo_email", ""))
        elif tipo == "whatsapp":
            self._mod_tipo_var.set("whatsapp")
            self._mod_wa_text.delete("1.0", "end")
            self._mod_wa_text.insert("1.0", m.get("corpo_whatsapp", ""))

    def _mod_salvar(self):
        titulo = self._mod_titulo_entry.get().strip()
        if not titulo:
            messagebox.showwarning("Aviso", "Digite o nome do modelo.", parent=self._prop_win)
            return
        tipo = self._mod_tipo_var.get()
        assunto = ""
        corpo_email = ""
        corpo_wa = ""
        if tipo == "email":
            assunto = self._mod_assunto_entry.get().strip()
            corpo_email = self._mod_email_text.get("1.0", "end-1c").strip()
            if not corpo_email:
                messagebox.showwarning("Aviso", "Digite o corpo do e-mail.", parent=self._prop_win)
                return
        elif tipo == "whatsapp":
            corpo_wa = self._mod_wa_text.get("1.0", "end-1c").strip()
            if not corpo_wa:
                messagebox.showwarning("Aviso", "Digite a mensagem WhatsApp.", parent=self._prop_win)
                return

        try:
            self.db.salvar_propaganda_modelo(titulo, tipo, assunto, corpo_email, corpo_wa)
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao salvar modelo:\n{e}", parent=self._prop_win)
            return
        messagebox.showinfo("Modelo", "Modelo salvo com sucesso.", parent=self._prop_win)
        self._mod_limpar()
        self._mod_carregar_lista()
        self._prop_atualizar_lista_modelos()

    def _mod_remover(self):
        sel = self._mod_tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um modelo para remover.", parent=self._prop_win)
            return
        if not messagebox.askyesno("Confirmar", "Deseja remover este modelo?", parent=self._prop_win):
            return
        try:
            self.db.remover_propaganda_modelo(int(sel[0]))
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao remover modelo:\n{e}", parent=self._prop_win)
            return
        self._mod_carregar_lista()
        self._prop_atualizar_lista_modelos()
        self._mod_limpar()

    def _mod_limpar(self):
        self._mod_titulo_entry.delete(0, "end")
        self._mod_assunto_entry.delete(0, "end")
        self._mod_email_text.delete("1.0", "end")
        self._mod_wa_text.delete("1.0", "end")

    # =====================================================================
    # ABA TREINAMENTO I.A.
    # =====================================================================

    def _prop_build_tab_treinamento(self, tab):
        from tkinter import ttk

        body = ctk.CTkScrollableFrame(tab, fg_color=cfg.COR_FUNDO)
        body.pack(fill="both", expand=True)

        ctk.CTkLabel(
            body,
            text=(
                "Adicione exemplos de textos prontos para a I.A. aprender. "
                "Quanto mais exemplos de qualidade, melhor ela gera textos no seu estilo. "
                "A I.A. nunca remove os placeholders ({empresa}, {contato}, etc.)."
            ),
            font=cfg.FONTE_PEQUENA, text_color="gray40",
            wraplength=880, justify="left",
        ).pack(fill="x", pady=(0, 10))

        # Tipo
        row_tipo = ctk.CTkFrame(body, fg_color="transparent")
        row_tipo.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(row_tipo, text="Tipo:", width=80, anchor="w").pack(side="left")
        self._treino_tipo_var = ctk.StringVar(value="email")
        for txt, val in (("E-mail", "email"), ("WhatsApp", "whatsapp")):
            ctk.CTkRadioButton(
                row_tipo, text=txt, variable=self._treino_tipo_var,
                value=val, width=120,
            ).pack(side="left", padx=(0, 12))
        self._treino_tipo_var.trace_add(
            "write", lambda *_: self._treino_carregar_lista(),
        )

        # Treeview
        cols_treino = [
            ("id", "ID", 40, "center"),
            ("titulo", "Descricao", 250, "w"),
            ("tipo", "Tipo", 80, "center"),
        ]
        tree_frame = ctk.CTkFrame(body, fg_color="white", corner_radius=6)
        tree_frame.pack(fill="x", pady=(0, 8))
        col_ids = [c[0] for c in cols_treino]
        self._treino_tree = ttk.Treeview(
            tree_frame, columns=col_ids, show="headings", height=5,
        )
        for cid, heading, width, anchor in cols_treino:
            self._treino_tree.heading(cid, text=heading)
            self._treino_tree.column(cid, width=width, anchor=anchor)
        self._treino_tree.pack(fill="x", padx=4, pady=4)
        ScrollablePageShell.registrar_scroll_interno(self._treino_tree)
        self._treino_tree.bind(
            "<<TreeviewSelect>>", lambda _: self._treino_on_select(),
        )

        # Fields
        ctk.CTkLabel(body, text="Descricao (opcional):", anchor="w").pack(fill="x")
        self._treino_titulo_entry = ctk.CTkEntry(
            body, placeholder_text="Ex.: Modelo promocional tubos...", height=32,
        )
        self._treino_titulo_entry.pack(fill="x", pady=(2, 6))

        ctk.CTkLabel(body, text="Texto exemplo:", anchor="w").pack(fill="x")
        self._treino_texto_box = ctk.CTkTextbox(body, height=120)
        self._treino_texto_box.pack(fill="x", pady=(2, 6))

        ctk.CTkLabel(
            body,
            text="Placeholders: {empresa} {contato} {vendedor} {produto} {telefone_vendedor}",
            font=cfg.FONTE_HELPER, text_color="gray45", anchor="w",
        ).pack(fill="x", pady=(0, 6))

        # Buttons
        btn_row = ctk.CTkFrame(body, fg_color="transparent")
        btn_row.pack(fill="x", pady=(0, 8))
        ctk.CTkButton(
            btn_row, text="Adicionar exemplo", width=160,
            fg_color=cfg.COR_VERDE_SEC, hover_color=cfg.COR_VERDE_SEC_HOVER,
            command=self._treino_adicionar,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            btn_row, text="Remover selecionado", width=160,
            fg_color=cfg.COR_PERIGO, hover_color=cfg.COR_PERIGO_HOVER,
            command=self._treino_remover,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            btn_row, text="Limpar campos", width=120,
            fg_color=cfg.COR_SECUNDARIA, hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=self._treino_limpar,
        ).pack(side="left")

        self._treino_carregar_lista()

    def _treino_carregar_lista(self):
        tipo = self._treino_tipo_var.get()
        try:
            exemplos = self.db.listar_treinamento_ia(tipo)
        except Exception:
            exemplos = []
        self._treino_tree.delete(*self._treino_tree.get_children())
        _TIPO_LABEL = {"email": "E-mail", "whatsapp": "WhatsApp"}
        for idx, ex in enumerate(exemplos, start=1):
            self._treino_tree.insert("", "end", iid=str(ex["id"]), values=(
                idx,
                ex.get("titulo", ""),
                _TIPO_LABEL.get(ex.get("tipo", ""), ex.get("tipo", "")),
            ))

    def _treino_on_select(self):
        sel = self._treino_tree.selection()
        if not sel:
            return
        tid = int(sel[0])
        try:
            exemplos = self.db.listar_treinamento_ia()
        except Exception:
            return
        ex = None
        for e in exemplos:
            if int(e["id"]) == tid:
                ex = e
                break
        if not ex:
            return
        self._treino_titulo_entry.delete(0, "end")
        self._treino_titulo_entry.insert(0, ex.get("titulo", ""))
        self._treino_texto_box.delete("1.0", "end")
        self._treino_texto_box.insert("1.0", ex.get("texto", ""))

    def _treino_adicionar(self):
        tipo = self._treino_tipo_var.get()
        titulo = self._treino_titulo_entry.get().strip()
        texto = self._treino_texto_box.get("1.0", "end-1c").strip()
        if not texto:
            messagebox.showwarning(
                "Aviso", "Digite o texto exemplo para treinamento.",
                parent=self._prop_win,
            )
            return
        try:
            self.db.adicionar_treinamento_ia(tipo, titulo, texto)
        except Exception as e:
            messagebox.showerror(
                "Erro", f"Falha ao salvar exemplo:\n{e}",
                parent=self._prop_win,
            )
            return
        messagebox.showinfo(
            "Treinamento", "Exemplo adicionado com sucesso.",
            parent=self._prop_win,
        )
        self._treino_limpar()
        self._treino_carregar_lista()

    def _treino_remover(self):
        sel = self._treino_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Aviso", "Selecione um exemplo para remover.",
                parent=self._prop_win,
            )
            return
        if not messagebox.askyesno(
            "Confirmar", "Deseja remover este exemplo de treinamento?",
            parent=self._prop_win,
        ):
            return
        try:
            self.db.remover_treinamento_ia(int(sel[0]))
        except Exception as e:
            messagebox.showerror(
                "Erro", f"Falha ao remover exemplo:\n{e}",
                parent=self._prop_win,
            )
            return
        self._treino_carregar_lista()
        self._treino_limpar()

    def _treino_limpar(self):
        self._treino_titulo_entry.delete(0, "end")
        self._treino_texto_box.delete("1.0", "end")
