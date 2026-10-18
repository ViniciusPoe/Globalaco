# -*- coding: utf-8 -*-
"""Aba Busca de empresas (Google Places) dentro de Clientes."""

from __future__ import annotations

import logging
import re
import threading
from tkinter import messagebox

import customtkinter as ctk

log = logging.getLogger(__name__)

import config as cfg
from empresa_busca import buscar_empresas, estado_cota_diaria
from empresa_busca.quota import registrar_consumo
from empresa_busca.ufs import LABELS_UF_COMBO, label_padrao_uf, sigla_de_label_combo
from ui.clientes.constants import BUSCA_HISTORICO_TODAS_LABEL, COLUNAS_BUSCA_EMPRESAS
from ui.components import criar_card, criar_treeview
from ui.grid_column_filter import grid_filtro_preparar_recarga
from validators import formatar_telefone, validar_telefone


class ClientesBuscaMixin:
    def _cli_build_tab_busca(self, parent):
        self._cli_busca_resultados: list[dict] = []
        self._cli_busca_historico_map: dict[str, int] = {}
        self._cli_busca_ignorar_combo_event = False

        hint = (
            "Fonte: Google Places. Com UF ativada, a busca subdivide por cidade para "
            "maximizar empresas novas. Sem UF, pagina a API normalmente. "
            "Grade padrão = todas as únicas; histórico = uma busca."
        )
        ctk.CTkLabel(
            parent,
            text=hint,
            font=cfg.FONTE_PEQUENA,
            text_color="gray35",
            wraplength=900,
            justify="left",
        ).pack(anchor="w", padx=12, pady=(8, 4))

        self.cli_busca_quota_label = ctk.CTkLabel(
            parent,
            text="",
            font=cfg.FONTE_PEQUENA_BOLD,
            text_color=cfg.COR_PRIMARIA,
        )
        self.cli_busca_quota_label.pack(anchor="w", padx=12, pady=(0, 8))
        self._cli_busca_atualizar_cota_ui()

        hist_row = ctk.CTkFrame(parent, fg_color="transparent")
        hist_row.pack(fill="x", padx=12, pady=(0, 6))
        ctk.CTkLabel(hist_row, text="Histórico (gravado no BD):", width=200, anchor="w").pack(
            side="left",
        )
        self.cli_busca_historico_combo = ctk.CTkComboBox(
            hist_row,
            width=700,
            values=["(Carregando…)"],
            command=self._cli_busca_ao_escolher_historico,
        )
        self.cli_busca_historico_combo.pack(side="left", padx=(0, 8))

        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(0, 8))

        ctk.CTkLabel(row, text="Termo:", width=56, anchor="w").pack(side="left")
        self.cli_busca_termo = ctk.CTkEntry(
            row,
            width=240,
            placeholder_text="Ex.: construtora",
        )
        self.cli_busca_termo.pack(side="left", padx=(0, 8))

        self._cli_busca_usar_uf = ctk.BooleanVar(value=False)
        self.cli_busca_chk_uf = ctk.CTkCheckBox(
            row,
            text="UF",
            variable=self._cli_busca_usar_uf,
            command=self._cli_busca_toggle_combo_uf,
            width=52,
        )
        self.cli_busca_chk_uf.pack(side="left", padx=(0, 6))

        self.cli_busca_uf_combo = ctk.CTkComboBox(
            row,
            width=230,
            values=LABELS_UF_COMBO,
        )
        self.cli_busca_uf_combo.set(label_padrao_uf())
        self.cli_busca_uf_combo.configure(state="disabled")
        self.cli_busca_uf_combo.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(row, text="Qtd. máx.:", width=78, anchor="w").pack(
            side="left",
        )
        self.cli_busca_qtd = ctk.CTkEntry(row, width=56)
        self.cli_busca_qtd.insert(0, "10")
        self.cli_busca_qtd.pack(side="left", padx=(0, 14))

        ctk.CTkButton(
            row,
            text="Buscar",
            width=110,
            fg_color=cfg.COR_PRIMARIA,
            hover_color=cfg.COR_PRIMARIA_HOVER,
            command=self._cli_busca_executar,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            row,
            text="Importar selecionados",
            width=170,
            fg_color=cfg.COR_SUCESSO,
            hover_color=cfg.COR_SUCESSO_HOVER,
            command=self._cli_busca_importar_selecionados,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            row,
            text="Filtro por coluna",
            width=140,
            fg_color=cfg.COR_ROXO,
            hover_color=cfg.COR_ROXO_HOVER,
            command=lambda: self._abrir_filtro_grid(
                self.cli_busca_tree,
                COLUNAS_BUSCA_EMPRESAS,
                "Filtrar resultados da busca",
            ),
        ).pack(side="left")

        card = criar_card(parent, "Resultados")
        card.pack(fill="both", expand=True, padx=12, pady=(4, 12))

        self.cli_busca_tree, table = criar_treeview(
            card,
            COLUNAS_BUSCA_EMPRESAS,
            height=16,
            selectmode="extended",
            sort_callback=self._sort_treeview,
        )
        table.pack(fill="both", expand=True, padx=16, pady=(8, 14))

        self._cli_busca_refresh_historico()

    def _cli_busca_toggle_combo_uf(self):
        if not hasattr(self, "cli_busca_uf_combo"):
            return
        st = "normal" if self._cli_busca_usar_uf.get() else "disabled"
        self.cli_busca_uf_combo.configure(state=st)

    def _cli_busca_montar_label_historico(self, r: dict) -> str:
        ce = r.get("criada_em")
        if hasattr(ce, "strftime"):
            dtxt = ce.strftime("%d/%m/%Y %H:%M")
        elif ce:
            dtxt = str(ce)[:16]
        else:
            dtxt = ""
        uf = (r.get("uf_filtro") or "").strip()
        suf = f" [{uf}]" if uf else ""
        termo = (r.get("termo") or "")[:36]
        n = r.get("total_retornado", 0)
        return f"#{r['id']} · {dtxt} · {n} res. · {termo}{suf}"

    def _cli_busca_refresh_historico(self, selecionar_id: int | None = None):
        if not hasattr(self, "cli_busca_historico_combo"):
            return
        todas_lbl = BUSCA_HISTORICO_TODAS_LABEL
        try:
            rows = self.db.listar_empresa_buscas_recentes(50)
        except Exception as e:
            log.error("Falha ao listar buscas recentes de empresas: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar histórico de buscas:\n{e}")
            return
        self._cli_busca_historico_map.clear()
        labels: list[str] = [todas_lbl]
        self._cli_busca_historico_map[todas_lbl] = 0
        for r in rows:
            lb = self._cli_busca_montar_label_historico(r)
            self._cli_busca_historico_map[lb] = int(r["id"])
            labels.append(lb)

        self._cli_busca_ignorar_combo_event = True
        try:
            self.cli_busca_historico_combo.configure(values=labels)
            escolha = todas_lbl
            if selecionar_id is not None and selecionar_id > 0:
                for lb in labels:
                    if self._cli_busca_historico_map.get(lb) == selecionar_id:
                        escolha = lb
                        break
            self.cli_busca_historico_combo.set(escolha)
        finally:
            self._cli_busca_ignorar_combo_event = False

        bid = self._cli_busca_historico_map.get(
            self.cli_busca_historico_combo.get(),
            0,
        )
        self._cli_busca_carregar_historico(bid)

    def _cli_busca_ao_escolher_historico(self, choice: str):
        if getattr(self, "_cli_busca_ignorar_combo_event", False):
            return
        bid = self._cli_busca_historico_map.get(choice)
        if bid is None:
            return
        self._cli_busca_carregar_historico(bid)

    def _cli_busca_carregar_historico(self, busca_id: int):
        try:
            if busca_id == 0:
                linhas = self.db.listar_todas_descobertas_places()
            else:
                linhas = self.db.listar_empresa_busca_itens(busca_id)
        except Exception as e:
            log.error("Falha ao carregar histórico de busca (id=%s): %s", busca_id, e)
            messagebox.showerror("Erro", f"Falha ao carregar itens da busca:\n{e}")
            return
        self._cli_busca_preencher_grid(linhas)

    def _cli_busca_preencher_grid(self, rows: list[dict]):
        if not hasattr(self, "cli_busca_tree"):
            self._cli_busca_resultados = list(rows)
            return
        grid_filtro_preparar_recarga(self.cli_busca_tree)
        self._cli_busca_resultados = list(rows)
        for i, r in enumerate(rows):
            self.cli_busca_tree.insert(
                "",
                "end",
                iid=str(i),
                values=(
                    r.get("nome", ""),
                    r.get("telefone", ""),
                    r.get("site", ""),
                    r.get("endereco", ""),
                    r.get("cidade", ""),
                ),
            )

    def _cli_busca_atualizar_cota_ui(self):
        if not hasattr(self, "cli_busca_quota_label"):
            return
        usado, restante, limite = estado_cota_diaria()
        self.cli_busca_quota_label.configure(
            text=f"Cota hoje: {usado}/{limite} usados — restam {restante}",
        )

    def _cli_busca_ler_quantidade(self) -> int | None:
        raw = self.cli_busca_qtd.get().strip()
        try:
            return int(raw)
        except ValueError:
            return None

    def _cli_busca_telefone_e_contato(self, row: dict) -> tuple[str, str]:
        tel_raw = (row.get("telefone") or "").strip()
        site = (row.get("site") or "").strip()
        endereco = (row.get("endereco") or "").strip()
        cidade = (row.get("cidade") or "").strip()
        extras: list[str] = []
        if site:
            extras.append(f"Site: {site}")
        if cidade:
            extras.append(cidade)
        if endereco:
            extras.append(endereco)
        contato_base = " | ".join(extras)

        if not tel_raw:
            return "", contato_base

        digits = re.sub(r"\D", "", tel_raw)
        if len(digits) in (10, 11) and validar_telefone(tel_raw):
            return formatar_telefone(tel_raw), contato_base
        if digits.startswith("55") and len(digits) >= 12:
            loc = digits[2:]
            if len(loc) in (10, 11):
                return formatar_telefone(loc), contato_base
        extra_tel = f"Tel.: {tel_raw}" if contato_base else f"Tel.: {tel_raw}"
        return "", f"{extra_tel}" + (f" | {contato_base}" if contato_base else "")

    def _cli_busca_executar(self):
        termo = self.cli_busca_termo.get().strip()
        if not termo:
            messagebox.showwarning("Aviso", "Informe um termo de busca.")
            return
        q = self._cli_busca_ler_quantidade()
        if q is None or q < 1:
            messagebox.showwarning("Aviso", "Informe a quantidade (número inteiro ≥ 1).")
            return

        uf_sel = None
        if self._cli_busca_usar_uf.get():
            uf_sel = sigla_de_label_combo(self.cli_busca_uf_combo.get())
            if not uf_sel:
                messagebox.showwarning(
                    "Aviso",
                    "Selecione uma UF válida na lista.",
                )
                return

        grid_filtro_preparar_recarga(self.cli_busca_tree)
        self._cli_busca_resultados = []

        def worker():
            try:
                chaves = self.db.obter_chaves_dedup_places()
                rows, err, nreq = buscar_empresas(
                    termo,
                    q,
                    uf_sigla=uf_sel,
                    chaves_existentes=chaves,
                )
            except Exception as exc:
                log.exception("Erro na thread de busca de empresas")
                self.after(0, lambda: messagebox.showerror(
                    "Erro na busca",
                    f"Falha ao executar busca de empresas:\n{exc}",
                ))
                return

            def done():
                if nreq:
                    registrar_consumo(nreq)
                self._cli_busca_atualizar_cota_ui()
                if err:
                    messagebox.showerror("Busca", err)
                    return
                if not rows:
                    messagebox.showinfo("Busca", "Nenhum resultado novo encontrado.")
                    self._cli_busca_refresh_historico(selecionar_id=None)
                    return
                novas = self.db.filtrar_novas_descobertas_places(rows)
                if not novas:
                    messagebox.showinfo(
                        "Busca",
                        "Nenhuma empresa nova para gravar (cadastro já estava atualizado).",
                    )
                    self._cli_busca_refresh_historico(selecionar_id=None)
                    return
                if len(novas) < q:
                    messagebox.showinfo(
                        "Busca",
                        f"Foram obtidas {len(novas)} empresa(s) nova(s) de {q} pedidas "
                        f"({nreq} requisição(ões) à API). "
                        "Dica: ative o filtro de UF para subdividir a busca por "
                        "cidade e obter mais resultados únicos.",
                    )
                try:
                    bid = self.db.salvar_busca_empresas(
                        termo,
                        q,
                        novas,
                        uf_filtro=uf_sel,
                    )
                except Exception as ex:
                    messagebox.showerror(
                        "Gravar busca",
                        f"Resultados obtidos, mas falhou ao gravar no banco:\n{ex}",
                    )
                    self._cli_busca_preencher_grid(novas)
                    return
                self._cli_busca_refresh_historico(selecionar_id=bid)

            self.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def _cli_busca_importar_selecionados(self):
        sel = self.cli_busca_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Aviso",
                "Selecione uma ou mais linhas nos resultados.",
            )
            return

        indices = []
        for iid in sel:
            try:
                indices.append(int(iid))
            except ValueError:
                continue
        if not indices:
            return

        importados = 0
        for idx in sorted(set(indices)):
            if idx < 0 or idx >= len(self._cli_busca_resultados):
                continue
            row = self._cli_busca_resultados[idx]
            nome = (row.get("nome") or "").strip()
            if not nome:
                continue
            tel, contato = self._cli_busca_telefone_e_contato(row)
            try:
                self.db.adicionar_cliente(
                    nome,
                    "",
                    tel,
                    "",
                    contato,
                    cidade=(row.get("cidade") or "").strip(),
                )
            except Exception as e:
                log.error("Falha ao importar cliente '%s': %s", nome, e)
                messagebox.showerror("Erro", f"Falha ao importar cliente '{nome}':\n{e}")
                return
            importados += 1

        if importados:
            messagebox.showinfo(
                "Importação",
                f"{importados} cliente(s) cadastrado(s).",
            )
            self._cli_carregar_lista()
        else:
            messagebox.showwarning("Aviso", "Nada foi importado.")
