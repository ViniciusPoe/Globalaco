# -*- coding: utf-8 -*-
"""Importação de clientes a partir de arquivo Excel (.xls / .xlsx)."""

import logging
from tkinter import filedialog, messagebox

import customtkinter as ctk

import config as cfg
from database.clientes_repo import chave_nome_empresa_importacao

log = logging.getLogger(__name__)


class ClientesExcelImportMixin:
    """Diálogo + gravação em lote; requer `self.db`. Usado na página Importação."""

    def _cli_import_abrir_aguarde(self, total_linhas: int):
        """Janela modal com contador 'n / total' e barra de progresso."""
        win = ctk.CTkToplevel(self)
        win.title("Importando")
        win.geometry("380x150")
        win.resizable(False, False)
        win.transient(self)
        try:
            win.grab_set()
        except Exception:
            pass
        f = ctk.CTkFrame(win, fg_color=("gray95", "gray20"))
        f.pack(expand=True, fill="both", padx=0, pady=0)
        inner = ctk.CTkFrame(f, fg_color="transparent")
        inner.pack(expand=True, fill="both", padx=28, pady=20)
        ctk.CTkLabel(
            inner,
            text="Importando clientes…",
            font=cfg.FONTE_SUBTITULO,
        ).pack(pady=(0, 6))
        contador = ctk.CTkLabel(
            inner,
            text=f"0 / {total_linhas}",
            font=cfg.FONTE_NORMAL_BOLD,
            text_color=cfg.COR_PRIMARIA,
        )
        contador.pack(pady=(0, 10))
        pb = None
        try:
            pb = ctk.CTkProgressBar(inner, width=300, height=16, mode="determinate")
            pb.pack()
            pb.set(0)
        except Exception:
            ctk.CTkLabel(
                inner,
                text="Aguarde, processando planilha…",
                font=cfg.FONTE_HELPER,
                text_color=cfg.COR_TEXTO_MUTED,
            ).pack()
        win.update_idletasks()
        win.update()
        return win, pb, contador

    def _cli_import_atualizar_progresso(self, win, pb, contador, indice_0: int, total: int):
        """Atualiza texto n/total, barra e redesenha a janela (com throttle em planilhas grandes)."""
        n = indice_0 + 1
        if contador is not None:
            contador.configure(text=f"{n} / {total}")
        if pb is not None:
            try:
                pb.set(min(1.0, n / total) if total else 1.0)
            except Exception:
                pass
        if total <= 150:
            step_ui = 1
        elif total <= 1500:
            step_ui = 5
        else:
            step_ui = max(1, total // 400)
        if n == total or n % step_ui == 0:
            try:
                win.update_idletasks()
                win.update()
            except Exception:
                pass
            try:
                self.set_status(f"Importando clientes… {n} / {total}", "")
            except Exception:
                pass

    def _cli_import_fechar_aguarde(self, win, pb):
        if pb is not None:
            try:
                pb.stop()
            except Exception:
                pass
        try:
            win.grab_release()
        except Exception:
            pass
        try:
            win.destroy()
        except Exception:
            pass

    def _importar_clientes_excel(self):
        path = filedialog.askopenfilename(
            parent=self,
            title="Importar clientes — Excel",
            filetypes=[
                ("Excel", "*.xlsx *.xls"),
                ("Excel xlsx", "*.xlsx"),
                ("Excel xls", "*.xls"),
                ("Todos", "*.*"),
            ],
        )
        if not path:
            return

        try:
            from clientes_excel_import import ler_planilha_clientes
        except ImportError as e:
            messagebox.showerror("Erro", f"Módulo de importação indisponível:\n{e}")
            return

        linhas, err = ler_planilha_clientes(path)
        if err:
            messagebox.showerror("Importação", err)
            return
        if not linhas:
            messagebox.showwarning(
                "Importação",
                "Nenhuma linha com nome de cliente encontrada.",
            )
            return

        total = len(linhas)
        aguarde_win, aguarde_pb, aguarde_contador = self._cli_import_abrir_aguarde(total)
        try:
            existentes = self.db.conjunto_chaves_nome_empresa()
            vistos_planilha: set[str] = set()
            ok = 0
            ignorados = 0
            falhas: list[str] = []

            for i, row in enumerate(linhas):
                self._cli_import_atualizar_progresso(
                    aguarde_win, aguarde_pb, aguarde_contador, i, total,
                )

                nome = (row.get("nome_empresa") or "").strip()
                if not nome:
                    continue
                chave = chave_nome_empresa_importacao(nome)
                if not chave:
                    continue
                if chave in existentes:
                    ignorados += 1
                    continue
                if chave in vistos_planilha:
                    ignorados += 1
                    continue
                vistos_planilha.add(chave)
                try:
                    self.db.adicionar_cliente(
                        nome,
                        row.get("cnpj_cpf") or "",
                        row.get("telefone") or "",
                        row.get("email") or "",
                        row.get("contato") or "",
                        cidade=row.get("cidade") or "",
                    )
                    existentes.add(chave)
                    ok += 1
                except Exception as e:
                    log.warning("Importação cliente '%s': %s", nome, e)
                    falhas.append(f"{nome}: {e}")
                    vistos_planilha.discard(chave)
        finally:
            self._cli_import_fechar_aguarde(aguarde_win, aguarde_pb)
            try:
                self.set_status("Pronto", "")
            except Exception:
                pass

        if hasattr(self, "_cli_carregar_lista"):
            try:
                self._cli_carregar_lista()
            except Exception as e:
                log.debug("Atualizar lista clientes: %s", e)

        partes = [
            f"Novos cadastrados: {ok}.",
            f"Ignorados (nome já existia no cadastro ou repetido na planilha): {ignorados}.",
        ]
        texto_resumo = "\n".join(partes)

        if falhas:
            prev = "\n".join(falhas[:8])
            extra = f"\n… e mais {len(falhas) - 8}." if len(falhas) > 8 else ""
            messagebox.showwarning(
                "Importação concluída com erros",
                f"{texto_resumo}\n\nErros ({len(falhas)}):\n{prev}{extra}",
            )
        elif ok == 0 and ignorados == 0:
            messagebox.showwarning(
                "Importação",
                "Nenhum cliente novo foi gravado.",
            )
        else:
            messagebox.showinfo("Importação", texto_resumo)
