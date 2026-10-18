# -*- coding: utf-8 -*-
"""Aba Busca por produto (Google Places) no cadastro de fornecedores."""

from __future__ import annotations

import logging
import re
import threading
from tkinter import messagebox

import customtkinter as ctk

log = logging.getLogger(__name__)

import config as cfg
from empresa_busca.fornecedor_places_quota import registrar_consumo
from empresa_busca.fornecedor_places_service import (
    buscar_fornecedores_por_produto_places,
    estado_cota_fornecedor_places,
)
from ui.cadastro_fornecedores.constants import (
    COLUNAS_FORN_PLACES_BUSCA,
    FORN_PLACES_BUSCA_HISTORICO_TODAS,
)
from ui.components import criar_card, criar_treeview
from ui.grid_column_filter import grid_filtro_preparar_recarga
from validators import formatar_telefone, validar_telefone


class CadastroFornecedoresPlacesBuscaMixin:
    def _cad_forn_build_tab_busca_places(self, parent):
        self._cad_forn_places_resultados: list[dict] = []
        self._cad_forn_places_historico_map: dict[str, int] = {}
        self._cad_forn_places_ignorar_combo_event = False

        hint = (
            "Fonte: Google Places. Informe um produto para buscar empresas que possam "
            "fornecê-lo (fornecedor, distribuidor, atacado). A busca percorre as "
            "principais cidades do Brasil para maximizar resultados únicos. "
            "Mesma empresa pode aparecer para produtos diferentes. "
            "Grade padrão = todos os únicos; histórico = uma busca."
        )
        ctk.CTkLabel(
            parent,
            text=hint,
            font=cfg.FONTE_PEQUENA,
            text_color="gray35",
            wraplength=900,
            justify="left",
        ).pack(anchor="w", padx=12, pady=(8, 4))

        self.cad_forn_places_quota_label = ctk.CTkLabel(
            parent,
            text="",
            font=cfg.FONTE_PEQUENA_BOLD,
            text_color=cfg.COR_PRIMARIA,
        )
        self.cad_forn_places_quota_label.pack(anchor="w", padx=12, pady=(0, 8))
        self._cad_forn_places_atualizar_cota_ui()

        hist_row = ctk.CTkFrame(parent, fg_color="transparent")
        hist_row.pack(fill="x", padx=12, pady=(0, 6))
        ctk.CTkLabel(
            hist_row,
            text="Histórico (gravado no BD):",
            width=200,
            anchor="w",
        ).pack(side="left")
        self.cad_forn_places_historico_combo = ctk.CTkComboBox(
            hist_row,
            width=700,
            values=["(Carregando…)"],
            command=self._cad_forn_places_ao_escolher_historico,
        )
        self.cad_forn_places_historico_combo.pack(side="left", padx=(0, 8))

        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(0, 8))

        ctk.CTkLabel(
            row,
            text="Produto:",
            width=56,
            anchor="w",
        ).pack(side="left")
        self.cad_forn_places_produto = ctk.CTkEntry(
            row,
            width=240,
            placeholder_text="Ex.: tubo galvanizado",
        )
        self.cad_forn_places_produto.pack(side="left", padx=(0, 8))

        ctk.CTkLabel(row, text="Qtd. máx.:", width=78, anchor="w").pack(
            side="left",
        )
        self.cad_forn_places_qtd = ctk.CTkEntry(row, width=56)
        self.cad_forn_places_qtd.insert(0, "10")
        self.cad_forn_places_qtd.pack(side="left", padx=(0, 14))

        ctk.CTkButton(
            row,
            text="Buscar",
            width=110,
            fg_color=cfg.COR_PRIMARIA,
            hover_color=cfg.COR_PRIMARIA_HOVER,
            command=self._cad_forn_places_executar,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            row,
            text="Importar selecionados",
            width=170,
            fg_color=cfg.COR_SUCESSO,
            hover_color=cfg.COR_SUCESSO_HOVER,
            command=self._cad_forn_places_importar_selecionados,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            row,
            text="Filtro por coluna",
            width=140,
            fg_color=cfg.COR_ROXO,
            hover_color=cfg.COR_ROXO_HOVER,
            command=lambda: self._abrir_filtro_grid(
                self.cad_forn_places_tree,
                COLUNAS_FORN_PLACES_BUSCA,
                "Filtrar resultados",
            ),
        ).pack(side="left")

        card = criar_card(parent, "Resultados")
        card.pack(fill="both", expand=True, padx=12, pady=(4, 12))

        self.cad_forn_places_tree, table = criar_treeview(
            card,
            COLUNAS_FORN_PLACES_BUSCA,
            height=16,
            selectmode="extended",
            sort_callback=self._sort_treeview,
        )
        table.pack(fill="both", expand=True, padx=16, pady=(8, 14))

        self._cad_forn_places_refresh_historico()

    def _cad_forn_places_montar_label_historico(self, r: dict) -> str:
        ce = r.get("criada_em")
        if hasattr(ce, "strftime"):
            dtxt = ce.strftime("%d/%m/%Y %H:%M")
        elif ce:
            dtxt = str(ce)[:16]
        else:
            dtxt = ""
        termo = (r.get("termo") or "")[:36]
        n = r.get("total_retornado", 0)
        return f"#{r['id']} · {dtxt} · {n} res. · {termo}"

    def _cad_forn_places_refresh_historico(
        self,
        selecionar_id: int | None = None,
    ):
        if not hasattr(self, "cad_forn_places_historico_combo"):
            return
        todas_lbl = FORN_PLACES_BUSCA_HISTORICO_TODAS
        try:
            rows = self.db.listar_fornecedor_places_buscas_recentes(50)
        except Exception as e:
            log.error("Falha ao listar buscas recentes de fornecedores Places: %s", e)
            messagebox.showerror("Erro", f"Falha ao carregar histórico de buscas:\n{e}")
            return
        self._cad_forn_places_historico_map.clear()
        labels: list[str] = [todas_lbl]
        self._cad_forn_places_historico_map[todas_lbl] = 0
        for r in rows:
            lb = self._cad_forn_places_montar_label_historico(r)
            self._cad_forn_places_historico_map[lb] = int(r["id"])
            labels.append(lb)

        self._cad_forn_places_ignorar_combo_event = True
        try:
            self.cad_forn_places_historico_combo.configure(values=labels)
            escolha = todas_lbl
            if selecionar_id is not None and selecionar_id > 0:
                for lb in labels:
                    if (
                        self._cad_forn_places_historico_map.get(lb)
                        == selecionar_id
                    ):
                        escolha = lb
                        break
            self.cad_forn_places_historico_combo.set(escolha)
        finally:
            self._cad_forn_places_ignorar_combo_event = False

        bid = self._cad_forn_places_historico_map.get(
            self.cad_forn_places_historico_combo.get(),
            0,
        )
        self._cad_forn_places_carregar_historico(bid)

    def _cad_forn_places_ao_escolher_historico(self, choice: str):
        if getattr(self, "_cad_forn_places_ignorar_combo_event", False):
            return
        bid = self._cad_forn_places_historico_map.get(choice)
        if bid is None:
            return
        self._cad_forn_places_carregar_historico(bid)

    def _cad_forn_places_carregar_historico(self, busca_id: int):
        try:
            if busca_id == 0:
                linhas = self.db.listar_todas_fornecedor_places_descobertas()
            else:
                linhas = self.db.listar_fornecedor_places_busca_itens(busca_id)
        except Exception as e:
            log.error("Falha ao carregar histórico de busca Places (id=%s): %s", busca_id, e)
            messagebox.showerror("Erro", f"Falha ao carregar itens da busca:\n{e}")
            return
        self._cad_forn_places_preencher_grid(linhas)

    def _cad_forn_places_preencher_grid(self, rows: list[dict]):
        if not hasattr(self, "cad_forn_places_tree"):
            self._cad_forn_places_resultados = list(rows)
            return
        tree = self.cad_forn_places_tree
        grid_filtro_preparar_recarga(tree)
        self._cad_forn_places_resultados = list(rows)
        for i, r in enumerate(rows):
            self.cad_forn_places_tree.insert(
                "",
                "end",
                iid=str(i),
                values=(
                    r.get("produto", ""),
                    r.get("nome", ""),
                    r.get("telefone", ""),
                    r.get("site", ""),
                    r.get("endereco", ""),
                    r.get("cidade", ""),
                ),
            )

    def _cad_forn_places_atualizar_cota_ui(self):
        if not hasattr(self, "cad_forn_places_quota_label"):
            return
        usado, restante, limite = estado_cota_fornecedor_places()
        txt = (
            f"Cota fornecedores (hoje): {usado}/{limite} "
            f"usados — restam {restante}"
        )
        self.cad_forn_places_quota_label.configure(text=txt)

    def _cad_forn_places_ler_quantidade(self) -> int | None:
        raw = self.cad_forn_places_qtd.get().strip()
        try:
            return int(raw)
        except ValueError:
            return None

    def _cad_forn_places_telefone_para_cadastro(self, row: dict) -> str:
        """Telefone formatado para a coluna curta do cadastro."""
        tel_raw = (row.get("telefone") or "").strip()
        if not tel_raw:
            return ""
        digits = re.sub(r"\D", "", tel_raw)
        if len(digits) in (10, 11) and validar_telefone(tel_raw):
            return formatar_telefone(tel_raw)[:30]
        if digits.startswith("55") and len(digits) >= 12:
            loc = digits[2:]
            if len(loc) in (10, 11):
                return formatar_telefone(loc)[:30]
        return tel_raw[:30]

    def _cad_forn_places_executar(self):
        produto = self.cad_forn_places_produto.get().strip()
        if not produto:
            messagebox.showwarning("Aviso", "Informe o produto a buscar.")
            return
        q = self._cad_forn_places_ler_quantidade()
        if q is None or q < 1:
            messagebox.showwarning(
                "Aviso",
                "Informe a quantidade (número inteiro ≥ 1).",
            )
            return

        tree = self.cad_forn_places_tree
        grid_filtro_preparar_recarga(tree)
        self._cad_forn_places_resultados = []

        def worker():
            try:
                # Dedup por produto: só bloqueia empresas já encontradas
                # para este mesmo produto (mesma empresa + produto diferente = OK)
                chaves = self.db.obter_chaves_dedup_fornecedor_places(produto)
                rows, err, nreq = buscar_fornecedores_por_produto_places(
                    produto,
                    q,
                    chaves_existentes=chaves,
                )
            except Exception as exc:
                log.exception("Erro na thread de busca de fornecedores Places")
                self.after(0, lambda: messagebox.showerror(
                    "Erro na busca",
                    f"Falha ao executar busca de fornecedores:\n{exc}",
                ))
                return

            def done():
                if nreq:
                    registrar_consumo(nreq)
                self._cad_forn_places_atualizar_cota_ui()
                if err:
                    messagebox.showerror("Busca", err)
                    return
                if not rows:
                    messagebox.showinfo(
                        "Busca",
                        "Nenhum resultado novo encontrado para este produto.",
                    )
                    self._cad_forn_places_refresh_historico(
                        selecionar_id=None,
                    )
                    return
                novas = self.db.filtrar_novas_fornecedor_places(rows, produto)
                if not novas:
                    messagebox.showinfo(
                        "Busca",
                        "Nenhum fornecedor novo para gravar "
                        "(cadastro já estava atualizado).",
                    )
                    self._cad_forn_places_refresh_historico(
                        selecionar_id=None,
                    )
                    return
                if len(novas) < q:
                    msg = (
                        f"Foram obtidos {len(novas)} fornecedor(es) novo(s) "
                        f"de {q} pedidos ({nreq} requisição(ões) à API). "
                        "Tente variar o produto ou buscar em outro estado."
                    )
                    messagebox.showinfo("Busca", msg)
                try:
                    bid = self.db.salvar_busca_fornecedor_places(
                        produto,
                        q,
                        novas,
                    )
                except Exception as ex:
                    messagebox.showerror(
                        "Gravar busca",
                        "Resultados obtidos, mas falhou ao gravar no "
                        f"banco:\n{ex}",
                    )
                    com_produto = [{**r, "produto": produto} for r in novas]
                    self._cad_forn_places_preencher_grid(com_produto)
                    return
                self._cad_forn_places_refresh_historico(selecionar_id=bid)

            self.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def _cad_forn_places_importar_selecionados(self):
        sel = self.cad_forn_places_tree.selection()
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
            if idx < 0 or idx >= len(self._cad_forn_places_resultados):
                continue
            row = self._cad_forn_places_resultados[idx]
            nome = (row.get("nome") or "").strip()
            if not nome:
                continue
            tel = self._cad_forn_places_telefone_para_cadastro(row)
            try:
                rid = self.db.adicionar_fornecedor(nome, tel)
            except Exception as e:
                log.error("Falha ao importar fornecedor '%s': %s", nome, e)
                messagebox.showerror("Erro", f"Falha ao importar fornecedor '{nome}':\n{e}")
                return
            if rid:
                importados += 1

        if importados:
            messagebox.showinfo(
                "Importação",
                f"{importados} fornecedor(es) cadastrado(s).",
            )
            self._carregar_fornecedores_cadastrados()
        else:
            messagebox.showwarning(
                "Aviso",
                "Nada foi importado (nomes vazios ou fornecedores já "
                "existentes).",
            )
