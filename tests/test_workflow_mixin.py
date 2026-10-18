# -*- coding: utf-8 -*-
import unittest
from pathlib import Path
from unittest.mock import patch

from ui.cotacao.workflow_mixin import CotacaoWorkflowMixin


class _FakeDb:
    def __init__(self):
        self.calls = []
        self.cotacao = {
            "id": 10,
            "numero": "0320 - 001",
            "razao_social": "Cliente Teste",
            "cnpj": "12.345.678/0001-99",
            "telefone": "(11) 99999-9999",
            "email": "cliente@teste.com",
            "vendedor": "Vendedor Salvo",
            "planilha": "Planilha Salva",
            "created_at": "2026-03-20 12:30:00",
        }
        self.itens = [
            {
                "item_numero": 1,
                "quantidade": 2,
                "unidade": "UN",
                "descricao": "Produto",
                "preco_unitario": 10.0,
                "preco_total": 20.0,
            }
        ]

    def atualizar_cotacao(self, cotacao_id, dados):
        self.calls.append(("atualizar_cotacao", cotacao_id, dict(dados)))

    def remover_itens_da_cotacao(self, cotacao_id):
        self.calls.append(("remover_itens_da_cotacao", cotacao_id))

    def adicionar_item(self, cotacao_id, *args):
        self.calls.append(("adicionar_item", cotacao_id, args))

    def concluir_cotacao(self, cotacao_id):
        self.calls.append(("concluir_cotacao", cotacao_id))

    def reabrir_cotacao(self, cotacao_id):
        self.calls.append(("reabrir_cotacao", cotacao_id))

    def criar_cotacao(self, dados):
        self.calls.append(("criar_cotacao", dict(dados)))
        return 99

    def remover_cotacao(self, cotacao_id):
        self.calls.append(("remover_cotacao", cotacao_id))

    def obter_cotacao(self, cotacao_id):
        return dict(self.cotacao, id=cotacao_id)

    def listar_itens(self, cotacao_id):
        return list(self.itens)

    def obter_vendedor(self, nome):
        self.calls.append(("obter_vendedor", nome))
        return {
            "nome": nome,
            "telefone_exibicao": "(11) 1111-1111",
            "email": "vend@teste.com",
        }

    def obter_planilha_modelo(self, nome):
        self.calls.append(("obter_planilha_modelo", nome))
        return {"nome": nome, "arquivo_xls": "MODELO.xls"}

    def salvar_cotacao_com_itens(self, dados, itens, cotacao_id=None):
        self.calls.append(("salvar_cotacao_com_itens", cotacao_id))
        if cotacao_id:
            return cotacao_id, False
        self.calls.append(("criar_cotacao", dict(dados)))
        return 99, True


class _WorkflowHarness(CotacaoWorkflowMixin):
    def __init__(self, db):
        self.db = db
        self.cotacao_editando_id = None
        self.vendedor_atual = "Vendedor Atual"
        self.planilha_nome = "Planilha Atual"
        self.template_planilha_path = "templates/ATUAL.xls"
        self._dados = {
            "razao_social": "Cliente Teste",
            "email": "cliente@teste.com",
            "telefone": "(11) 99999-9999",
            "itens": [
                {
                    "item_numero": 1,
                    "quantidade": 2,
                    "unidade": "UN",
                    "descricao": "Produto",
                    "preco_unitario": 10.0,
                    "preco_total": 20.0,
                }
            ],
        }
        self.limpo = False
        self.secao_limpa = False

    def _coletar_dados_cotacao(self):
        return dict(self._dados)

    def _limpar_secao_cotacao(self):
        self.secao_limpa = True

    def _limpar_cotacao(self):
        self.limpo = True


class TestWorkflowMixin(unittest.TestCase):
    @patch("ui.cotacao.workflow_mixin.messagebox.showinfo")
    @patch("ui.cotacao.workflow_mixin.messagebox.showwarning")
    def test_salvar_exportar_mantem_status_pendente(self, _warn, _info):
        db = _FakeDb()
        app = _WorkflowHarness(db)
        app.cotacao_editando_id = 10
        ordem = []

        def exportar(cid, enviar=False):
            ordem.append(("exportar", cid, enviar))

        app._exportar_cotacao_existente = exportar
        app._concluir_cotacao()

        self.assertEqual(ordem, [("exportar", 10, False)])
        self.assertIn(("salvar_cotacao_com_itens", 10), db.calls)
        self.assertIn(("reabrir_cotacao", 10), db.calls)
        self.assertLess(
            db.calls.index(("salvar_cotacao_com_itens", 10)),
            db.calls.index(("reabrir_cotacao", 10)),
        )
        self.assertNotIn(("concluir_cotacao", 10), db.calls)
        self.assertTrue(app.limpo)
        self.assertTrue(app.secao_limpa)

    @patch("ui.cotacao.workflow_mixin.messagebox.showerror")
    @patch("ui.cotacao.workflow_mixin.messagebox.showinfo")
    @patch("ui.cotacao.workflow_mixin.messagebox.showwarning")
    def test_concluir_nova_cotacao_remove_registro_se_exportacao_falha(self, _warn, _info, _err):
        db = _FakeDb()
        app = _WorkflowHarness(db)

        def falhar_exportacao(_cid, enviar=False):
            raise RuntimeError("falha ao exportar")

        app._exportar_cotacao_existente = falhar_exportacao
        app._concluir_cotacao()

        _err.assert_called_once()
        self.assertIn("falha ao exportar", str(_err.call_args))
        self.assertIn(("remover_cotacao", 99), db.calls)
        self.assertNotIn(("concluir_cotacao", 99), db.calls)
        self.assertNotIn(("reabrir_cotacao", 99), db.calls)
        self.assertFalse(app.limpo)
        self.assertFalse(app.secao_limpa)

    @patch("ui.cotacao.workflow_mixin.messagebox.showinfo")
    def test_reexportacao_usa_dados_persistidos(self, _info):
        db = _FakeDb()
        app = _WorkflowHarness(db)
        captured = {}

        def fake_export(dados, xls, template_path=None):
            captured["dados"] = dados
            captured["xls"] = xls
            captured["template_path"] = template_path

        with patch("ui.cotacao.workflow_mixin.Path.home", return_value=Path("C:/tmp/globalaco")):
            with patch("pathlib.Path.mkdir"):
                with patch("ui.cotacao.workflow_mixin.lazy_export", return_value=(fake_export, None)):
                    app._exportar_cotacao_existente(10)

        self.assertEqual(captured["dados"]["vendedor_nome"], "Vendedor Salvo")
        self.assertEqual(captured["dados"]["planilha"], "Planilha Salva")
        self.assertEqual(captured["template_path"], str(Path("templates") / "MODELO.xls"))
        self.assertIn("VENDEDOR SALVO", captured["xls"].upper())
        self.assertIn("PLANILHA SALVA", captured["xls"].upper())
        self.assertNotIn("VENDEDOR ATUAL", captured["xls"].upper())
        self.assertNotIn("PLANILHA ATUAL", captured["xls"].upper())


if __name__ == "__main__":
    unittest.main()
