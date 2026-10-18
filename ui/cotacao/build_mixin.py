# -*- coding: utf-8 -*-
"""Montagem da UI da página Nova Cotação."""

import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

import config as cfg
from validators import validar_email, validar_telefone
from config import (
    COND_PAGAMENTO_DEFAULT,
    COND_PAGAMENTO_OPTIONS,
    FORNECEDOR_PADRAO,
    FRETE_OPTIONS,
    PRAZO_ENTREGA_DEFAULT,
    UNIDADES,
)
from ui.components import (
    TREE_TAGS_COTACAO_ITENS,
    ScrollablePageShell,
    criar_botoes,
    criar_pagina,
    criar_treeview,
)


class CotacaoBuildMixin:
    """Constrói widgets da página de cotação."""

    def _build_cotacao_page(self):
        page = criar_pagina(self.content)
        self._cot_modificadores_row = None

        self._build_cotacao_header(page)
        self._build_cotacao_cliente(page)
        self._build_cotacao_condicoes(page)
        prod = self._build_cotacao_produtos(page)
        self._build_cotacao_desconto(prod)
        self._build_cotacao_acrescimo(prod)
        self._build_cotacao_actions(page)
        self._restaurar_secao_cotacao()

    # ── Header ───────────────────────────────────────────────────────────

    def _build_cotacao_header(self, page):
        header = ctk.CTkFrame(page, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        header.pack(fill="x", pady=(0, 20))
        ctk.CTkLabel(
            header, text="Nova Cotação", font=cfg.FONTE_TITULO,
        ).pack(side="left", padx=20, pady=15)
        self._cotacao_num_label = ctk.CTkLabel(
            header,
            text=f"Nº {self.db.proximo_numero_cotacao()}",
            font=cfg.FONTE_SUBTITULO,
            text_color=cfg.COR_PRIMARIA,
        )
        self._cotacao_num_label.pack(side="right", padx=20, pady=15)

    # ── Dados do Cliente ─────────────────────────────────────────────────

    def _build_cotacao_cliente(self, page):
        cliente = ctk.CTkFrame(page, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        cliente.pack(fill="x", pady=(0, 20))
        ctk.CTkLabel(
            cliente, text="Dados do Cliente", font=cfg.FONTE_SUBTITULO,
        ).pack(anchor="w", padx=20, pady=(15, 10))

        # CNPJ
        row = ctk.CTkFrame(cliente, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(row, text="CNPJ:", width=100, anchor="w").pack(side="left")
        self.cnpj_entry = ctk.CTkEntry(
            row, width=220, placeholder_text="00.000.000/0000-00",
        )
        self.cnpj_entry.pack(side="left", padx=(0, 10))
        self.cnpj_btn = ctk.CTkButton(
            row, text="Buscar", width=100,
            fg_color=cfg.COR_PRIMARIA, hover_color=cfg.COR_PRIMARIA_HOVER,
            command=self._buscar_cnpj,
        )
        self.cnpj_btn.pack(side="left")
        self.cnpj_status = ctk.CTkLabel(row, text="", text_color="green")
        self.cnpj_status.pack(side="left", padx=10)

        # Campos do cliente (grid 2 colunas)
        self.client_fields = {}
        fields = ctk.CTkFrame(cliente, fg_color="transparent")
        fields.pack(fill="x", padx=20, pady=(5, 15))
        defs = [
            ("razao_social", "Razão Social:"),
            ("endereco", "Endereço:"),
            ("bairro", "Bairro:"),
            ("cidade", "Cidade:"),
            ("uf", "UF:"),
            ("cep", "CEP:"),
            ("inscricao_estadual", "Inscrição Estadual:"),
            ("telefone", "Telefone:"),
            ("email", "E-mail:"),
            ("contato_nome", "Nome do Contato:"),
        ]
        self._validation_labels = {}
        _campos_validados = {"telefone", "email"}
        for i, (key, label) in enumerate(defs):
            wrapper = ctk.CTkFrame(fields, fg_color="transparent")
            wrapper.grid(row=i // 2, column=i % 2, sticky="ew", padx=8, pady=8)
            f = ctk.CTkFrame(wrapper, fg_color="transparent")
            f.pack(fill="x")
            ctk.CTkLabel(f, text=label, width=140, anchor="w").pack(side="left")
            e = ctk.CTkEntry(f)
            e.pack(side="left", fill="x", expand=True)
            self.client_fields[key] = e
            if key in _campos_validados:
                lbl = ctk.CTkLabel(
                    wrapper, text="", text_color=cfg.COR_PERIGO,
                    font=ctk.CTkFont(size=11), anchor="w",
                )
                # Começa oculto — só aparece quando há erro
                self._validation_labels[key] = lbl
                e.bind("<FocusOut>", lambda ev, k=key: self._validar_campo_inline(k))
                e.bind("<KeyRelease>", lambda ev, k=key: self._validar_campo_inline(k))
        fields.columnconfigure(0, weight=1)
        fields.columnconfigure(1, weight=1)

    # ── Condições de Fornecimento ────────────────────────────────────────

    def _build_cotacao_condicoes(self, page):
        cond = ctk.CTkFrame(page, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        cond.pack(fill="x", pady=(0, 20))
        ctk.CTkLabel(
            cond, text="Condições de Fornecimento", font=cfg.FONTE_SUBTITULO,
        ).pack(anchor="w", padx=20, pady=(18, 12))
        inner = ctk.CTkFrame(cond, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=(0, 18))
        self.cond_fields = {}
        fields_defs = [
            ("cond_pagamento", "Cond. Pagamento:"),
            ("prazo_entrega", "Prazo de Entrega:"),
            ("frete", "Frete:"),
            ("transportadora", "Transportadora:"),
        ]
        for i, (key, label) in enumerate(fields_defs):
            f = ctk.CTkFrame(inner, fg_color="transparent")
            f.grid(row=i // 2, column=i % 2, sticky="ew", padx=8, pady=8)
            ctk.CTkLabel(f, text=label, width=140, anchor="w").pack(side="left")
            if key == "cond_pagamento":
                w = ctk.CTkComboBox(f, values=COND_PAGAMENTO_OPTIONS)
                w.set(COND_PAGAMENTO_DEFAULT)
            elif key == "prazo_entrega":
                w = ctk.CTkEntry(f)
                w.insert(0, PRAZO_ENTREGA_DEFAULT)
            elif key == "frete":
                w = ctk.CTkComboBox(f, values=FRETE_OPTIONS)
                w.set(FRETE_OPTIONS[0])
            elif key == "transportadora":
                valores_transp = self.db.listar_nomes_transportadoras() or [""]
                w = ctk.CTkComboBox(f, values=valores_transp)
                w.set("")
            else:
                w = ctk.CTkEntry(f)
            w.pack(side="left", fill="x", expand=True)
            self.cond_fields[key] = w
        inner.columnconfigure(0, weight=1)
        inner.columnconfigure(1, weight=1)

    # ── Produtos (busca + autocomplete + add row + tabela) ───────────────

    def _build_cotacao_produtos(self, page):
        prod = ctk.CTkFrame(page, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        prod.pack(fill="x", pady=(0, 20))
        ctk.CTkLabel(
            prod, text="Produtos", font=cfg.FONTE_SUBTITULO,
        ).pack(anchor="w", padx=20, pady=(18, 12))

        self._build_cotacao_busca_produto(prod)
        self._build_cotacao_add_row(prod)
        self._build_cotacao_tabela_itens(prod)
        return prod

    def _build_cotacao_busca_produto(self, prod):
        search = ctk.CTkFrame(prod, fg_color="transparent")
        search.pack(fill="x", padx=20, pady=(10, 14))
        search.grid_columnconfigure(1, weight=1)

        # Representante prioritário
        valores_forn = sorted(self.db.listar_nomes_fornecedores())
        self.fornecedor_prioritario_cb = ctk.CTkComboBox(
            search, values=valores_forn, width=160, state="readonly",
        )
        ctk.CTkLabel(
            search, text="Representante prioritário:", width=150, anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=(0, 12), pady=(0, 14))
        self.fornecedor_prioritario_cb.grid(
            row=0, column=1, sticky="w", padx=(0, 20), pady=(0, 14),
        )
        if FORNECEDOR_PADRAO in valores_forn:
            self.fornecedor_prioritario_cb.set(FORNECEDOR_PADRAO)
        elif valores_forn:
            self.fornecedor_prioritario_cb.set(valores_forn[0])

        # Campo de busca
        ctk.CTkLabel(search, text="Produto:", width=60, anchor="w").grid(
            row=1, column=0, sticky="w", padx=(0, 12), pady=(4, 0),
        )
        self.prod_search = ctk.CTkEntry(
            search, width=320,
            placeholder_text="Digite para buscar produto cadastrado...",
        )
        self.prod_search.grid(row=1, column=1, sticky="w", pady=(4, 0))
        self.prod_search.bind("<KeyRelease>", self._on_product_search)

        # Autocomplete
        self.autocomplete_frame = ctk.CTkFrame(
            search, fg_color="white", corner_radius=cfg.CORNER_RADIUS_SM,
            border_width=1, border_color=cfg.COR_BORDA,
        )
        self.autocomplete_listbox = tk.Listbox(
            self.autocomplete_frame, height=5, font=cfg.FONTE_MINI,
            relief="flat", selectbackground=cfg.COR_INFO,
            selectforeground="white", activestyle="none", cursor="hand2",
        )
        self.autocomplete_sb = ttk.Scrollbar(
            self.autocomplete_frame, orient="vertical",
            command=self.autocomplete_listbox.yview,
        )
        self.autocomplete_listbox.configure(yscrollcommand=self.autocomplete_sb.set)
        self.autocomplete_listbox.pack(
            side="left", fill="both", expand=True, padx=2, pady=2,
        )
        self.autocomplete_sb.pack(side="right", fill="y", pady=2)
        self.autocomplete_listbox.bind(
            "<ButtonRelease-1>", self._on_autocomplete_select,
        )
        self.autocomplete_listbox.bind("<Motion>", self._on_autocomplete_hover)
        self.autocomplete_frame.grid(row=2, column=1, sticky="ew", pady=(10, 0))
        self.autocomplete_frame.grid_remove()
        # Quando o dropdown aparece, scroll passa para o listbox automaticamente
        ScrollablePageShell.registrar_scroll_prioritario(self.autocomplete_listbox)

    def _build_cotacao_add_row(self, prod):
        # Linha: Qtd / Unid / Preço / Adicionar
        add = ctk.CTkFrame(prod, fg_color="transparent")
        add.pack(fill="x", padx=20, pady=(14, 10))
        ctk.CTkLabel(add, text="Qtd:", width=35).pack(side="left", padx=(0, 6))
        self.prod_qty = ctk.CTkEntry(add, width=80, placeholder_text="0")
        self.prod_qty.pack(side="left", padx=(0, 16))
        ctk.CTkLabel(add, text="Unid:", width=40).pack(side="left", padx=(0, 6))
        self.prod_unit = ctk.CTkComboBox(add, width=80, values=UNIDADES)
        self.prod_unit.pack(side="left", padx=(0, 16))
        self.prod_unit.set("UN")
        ctk.CTkLabel(add, text="Preço Unit:", width=80).pack(
            side="left", padx=(0, 6),
        )
        self.prod_price = ctk.CTkEntry(add, width=100, placeholder_text="0,00")
        self.prod_price.pack(side="left", padx=(0, 16))
        self.btn_adicionar_item = ctk.CTkButton(
            add, text="+ Adicionar", width=100,
            fg_color=cfg.COR_SUCESSO, hover_color=cfg.COR_SUCESSO_HOVER,
            command=self._adicionar_item,
        )
        self.btn_adicionar_item.pack(side="left", padx=(8, 0))

        # Linha: Representante
        add2 = ctk.CTkFrame(prod, fg_color="transparent")
        add2.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkLabel(add2, text="Representante:", width=95).pack(
            side="left", padx=(0, 6),
        )
        self.prod_fornecedor_cb = ctk.CTkComboBox(
            add2, width=200, values=[""],
            command=self._on_fornecedor_change,
        )
        self.prod_fornecedor_cb.pack(side="left", padx=(0, 10))
        self.prod_fornecedor_cb.set("")

    def _build_cotacao_tabela_itens(self, prod):
        self.items_tree, table = criar_treeview(
            prod,
            [
                ("item", "#", 40, "center"),
                ("qtd", "Qtd", 70, "center"),
                ("unidade", "Unid", 60, "center"),
                ("descricao", "Descrição", 320, "w"),
                ("fornecedor", "Representante", 120, "center"),
                ("preco_unit", "Preço Unit.", 110, "center"),
                ("preco_total", "Preço Total", 110, "center"),
            ],
            tags=TREE_TAGS_COTACAO_ITENS,
            height=10,
            sort_callback=self._sort_treeview,
        )
        table.pack(fill="x", padx=20, pady=(10, 15))
        self.items_tree.bind("<Double-1>", self._on_tree_double_click)
        btns_row = criar_botoes(
            prod,
            [
                ("Editar", 120, cfg.COR_INFO, cfg.COR_INFO_HOVER, self._editar_item_cotacao),
                (
                    "Remover Selecionado", 160,
                    cfg.COR_PERIGO, cfg.COR_PERIGO_HOVER,
                    self._remover_item,
                ),
                (
                    "Limpar Itens", 120,
                    cfg.COR_LARANJA, cfg.COR_LARANJA_HOVER,
                    self._limpar_itens_cotacao,
                ),
            ],
        )
        btns_row.pack(anchor="e", padx=20, pady=(0, 5))
        self.total_label = ctk.CTkLabel(
            prod, text="Total: R$ 0,00",
            font=cfg.FONTE_SUBTITULO_G,
            text_color=cfg.COR_PRIMARIA,
        )
        self.total_label.pack(anchor="e", padx=20, pady=(0, 10))

    # ── Desconto / Acréscimo (painel reutilizável) ───────────────────────

    def _build_modificador_panel(self, parent, tipo, bg_color, btn_color,
                                 btn_hover, btn_text_color="white",
                                 pack_kwargs=None):
        """Cria painel de desconto ou acréscimo. Retorna (entry, excecoes_label)."""
        is_desconto = tipo == "desconto"
        titulo = "Desconto" if is_desconto else "Acréscimo"
        cmd_aplicar = self._aplicar_desconto if is_desconto else self._aplicar_acrescimo
        cmd_limpar = self._limpar_desconto if is_desconto else self._limpar_acrescimo
        cmd_excluir = (self._excluir_itens_do_desconto if is_desconto
                       else self._excluir_itens_do_acrescimo)
        cmd_limpar_exc = (self._limpar_excecoes_desconto if is_desconto
                          else self._limpar_excecoes_acrescimo)

        frame = ctk.CTkFrame(parent, fg_color=bg_color, corner_radius=cfg.CORNER_RADIUS_CARD)
        frame.pack(**(pack_kwargs or {"fill": "x", "padx": 20, "pady": (0, 10)}))
        ctk.CTkLabel(
            frame, text=titulo,
            font=cfg.FONTE_NORMAL_BOLD,
        ).pack(anchor="w", padx=15, pady=(10, 5))

        # Linha principal: % + aplicar + limpar
        row = ctk.CTkFrame(frame, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=(0, 5))
        ctk.CTkLabel(
            row, text=f"{titulo} (%):", width=100, anchor="w",
        ).pack(side="left", padx=(0, 8))
        entry = ctk.CTkEntry(row, width=80, placeholder_text="Ex: 1, 2, 3")
        entry.pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            row, text=f"Aplicar {tipo}", width=140,
            fg_color=btn_color, hover_color=btn_hover,
            text_color=btn_text_color, command=cmd_aplicar,
        ).pack(side="left", padx=(0, 5))
        ctk.CTkButton(
            row, text=f"Limpar {tipo}", width=130,
            fg_color=cfg.COR_SECUNDARIA, hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=cmd_limpar,
        ).pack(side="left", padx=5)

        # Texto de exceções
        ctk.CTkLabel(
            frame,
            text=(
                f"Exceções: selecione na tabela os itens que NÃO devem receber "
                f"{tipo} e clique em 'Excluir do {tipo}'."
            ),
            font=cfg.FONTE_PEQUENA, text_color=cfg.COR_TEXTO_MUTED,
        ).pack(anchor="w", padx=15, pady=(5, 2))

        # Linha de exceções
        row_exc = ctk.CTkFrame(frame, fg_color="transparent")
        row_exc.pack(fill="x", padx=15, pady=(0, 10))
        ctk.CTkButton(
            row_exc, text=f"Excluir do {tipo}", width=160,
            fg_color=cfg.COR_LARANJA, hover_color=cfg.COR_LARANJA_HOVER,
            command=cmd_excluir,
        ).pack(side="left", padx=(0, 5))
        ctk.CTkButton(
            row_exc, text="Limpar exceções", width=130,
            fg_color=cfg.COR_SECUNDARIA, hover_color=cfg.COR_SECUNDARIA_HOVER,
            command=cmd_limpar_exc,
        ).pack(side="left", padx=5)
        excecoes_label = ctk.CTkLabel(
            row_exc, text="", font=cfg.FONTE_MINI, text_color=cfg.COR_TEXTO_MUTED,
        )
        excecoes_label.pack(side="left", padx=15)

        return entry, excecoes_label

    def _build_cotacao_desconto(self, prod):
        if (
            not hasattr(self, "_cot_modificadores_row")
            or self._cot_modificadores_row is None
            or not self._cot_modificadores_row.winfo_exists()
        ):
            self._cot_modificadores_row = ctk.CTkFrame(prod, fg_color="transparent")
            self._cot_modificadores_row.pack(fill="x", padx=20, pady=(0, 10))
        self.desconto_pct_entry, self.desconto_excecoes_label = (
            self._build_modificador_panel(
                self._cot_modificadores_row, "desconto",
                bg_color=cfg.COR_FUNDO_PAINEL,
                btn_color=cfg.COR_SUCESSO,
                btn_hover=cfg.COR_SUCESSO_HOVER,
                pack_kwargs={
                    "side": "left",
                    "fill": "both",
                    "expand": True,
                    "padx": (0, 6),
                },
            )
        )

    def _build_cotacao_acrescimo(self, prod):
        self.acrescimo_pct_entry, self.acrescimo_excecoes_label = (
            self._build_modificador_panel(
                self._cot_modificadores_row, "acréscimo",
                bg_color="#fff8e1",
                btn_color=cfg.COR_AVISO,
                btn_hover="#c69500",
                btn_text_color="black",
                pack_kwargs={
                    "side": "left",
                    "fill": "both",
                    "expand": True,
                    "padx": (6, 0),
                },
            )
        )

    # ── Ações finais ─────────────────────────────────────────────────────

    def _build_cotacao_actions(self, page):
        actions = ctk.CTkFrame(page, fg_color="white", corner_radius=cfg.CORNER_RADIUS_CARD)
        actions.pack(fill="x", pady=(10, 30))
        rowa = ctk.CTkFrame(actions, fg_color="transparent")
        rowa.pack(fill="x", padx=20, pady=18)
        ctk.CTkButton(
            rowa, text="Salvar e Exportar", width=180,
            fg_color=cfg.COR_PRIMARIA, hover_color=cfg.COR_PRIMARIA_HOVER,
            font=cfg.FONTE_NORMAL_BOLD,
            command=self._salvar_exportar_cotacao,
        ).pack(side="left", padx=5)
        ctk.CTkButton(
            rowa, text="Limpar Tudo", width=110,
            fg_color=cfg.COR_AVISO, hover_color="#e0a800",
            text_color="black", command=self._limpar_cotacao,
        ).pack(side="right", padx=5)

    # ── Validação inline de campos ────────────────────────────────────────

    def _validar_campo_inline(self, key):
        """Valida campo em tempo real e exibe/oculta aviso abaixo do input."""
        lbl = self._validation_labels.get(key)
        if not lbl:
            return
        valor = self.client_fields[key].get().strip()
        erro = ""
        if valor:
            if key == "telefone" and not validar_telefone(valor):
                erro = "Telefone inválido. Use (XX) XXXXX-XXXX com DDD válido."
            elif key == "email" and not validar_email(valor):
                erro = "E-mail inválido. Verifique o formato."
        if erro:
            lbl.configure(text=erro)
            if not lbl.winfo_ismapped():
                lbl.pack(fill="x", padx=(140, 0))
        else:
            lbl.configure(text="")
            lbl.pack_forget()
