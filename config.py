# -*- coding: utf-8 -*-
"""
Constantes e configurações do sistema Global Aço.

Organização: caminhos → janela/navegação → negócio → UI (cores/fontes).
"""

import os
import sys

from env_config import load_project_dotenv

load_project_dotenv()

# =============================================================================
# Caminhos (PyInstaller: _MEIPASS = pasta temporária com dados empacotados)
# =============================================================================

if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# O repositório traz templates e logos de exemplo (fictícios). Para usar os reais,
# aponte GLOBALACO_TEMPLATES_DIR / GLOBALACO_ASSETS_DIR para pastas fora do repositório.
TEMPLATES_DIR = os.environ.get("GLOBALACO_TEMPLATES_DIR") or os.path.join(BASE_DIR, "templates")
ASSETS_DIR = os.environ.get("GLOBALACO_ASSETS_DIR") or os.path.join(BASE_DIR, "assets")

# Dados de contato usados nos cabeçalhos exportados (definir no .env)
EMPRESA_ENDERECO = os.environ.get("EMPRESA_ENDERECO", "Rua Exemplo, 123 - Bairro - Cidade - UF - CEP: 00000-000")
VENDEDOR_TELEFONE_PADRAO = os.environ.get("VENDEDOR_TELEFONE_PADRAO", "(11) 0000-0000")

# =============================================================================
# Janela principal e navegação
# =============================================================================

WINDOW_TITLE = "Global Aço - Sistema de Cotações"
WINDOW_GEOMETRY = "1280x800"
WINDOW_MINSIZE = (900, 560)
SIDEBAR_WIDTH = 220

APPEARANCE_MODE = "light"
CTK_DEFAULT_THEME = "blue"

NAV_ITEMS = (
    ("cotacao", "📋  Nova Cotação"),
    ("produtos", "📦  Produtos"),
    ("representantes", "🤝  Representantes"),
    ("fornecedores", "🏭  Fornecedores"),
    ("transportadoras", "🚚  Transportadoras"),
    ("clientes", "👥  Clientes"),
    ("vendedores_planilhas", "👤  Vendedores e planilhas"),
    ("historico", "📜  Histórico"),
    ("importacao", "📥  Importação"),
    ("relatorios", "📊  Relatórios"),
)

# Cor do indicador lateral ativo na sidebar
COR_SIDEBAR_ATIVO = "#e94560"

# Chave em cotacao_secoes (BD) para rascunho da cotação em andamento
SECAO_COTACAO_RASCUNHO = "cotacao_em_andamento"

# Pasta raiz de exportação de cotações no Desktop.
# Altere aqui caso a estrutura de pastas mude no ambiente de produção.
COTACAO_EXPORT_ROOT = os.environ.get("COTACAO_EXPORT_ROOT", "COTACOES")

# =============================================================================
# Padrões de sessão (detalhes de vendedor/planilha vêm do banco)
# =============================================================================

VENDEDOR_PADRAO = os.environ.get("VENDEDOR_PADRAO", "Vendedor")
PLANILHA_PADRAO = "Global Aço"
FORNECEDOR_PADRAO = "UNITUBOS"

# =============================================================================
# Domínio (produtos / importação)
# =============================================================================

BITOLAS = [
    '1/4"', '3/8"', '1/2"', '3/4"', '1"', '1.1/4"',
    '1.1/2"', '2"', '2.1/2"', '3"', '4"', '6"',
]
UNIDADES = ["UN", "KG", "M", "PC", "TN", "M²", "M³", "CX", "BR"]

NOMES_COM_GRAU = ("cotovelo", "curva", "joelho")

IMPORT_DEFAULTS = {
    "cotovelo": {
        "grau_padrao": "90",
        "variantes": ("45", "90 m/f", "90 mf"),
    },
    "curva": {
        "complemento_padrao": "90 ff",
        "variantes": ("45", "90 mf", "90 m/f", "180"),
    },
    "tee": {"grau_padrao": "90", "variantes": ("45",)},
    "luva": {
        "complemento_padrao": "paralela",
        "variantes": ("reducao", "redução", "cônica", "conica"),
    },
    "uniao": {
        "complemento_padrao": "assento plano",
        "variantes": ("assento bronze",),
    },
    "união": {
        "complemento_padrao": "assento plano",
        "variantes": ("assento bronze",),
    },
    "niple": {"complemento_padrao": None, "variantes": ("duplo",)},
    "tubo galvanizado": {"complemento_padrao": "l", "variantes": ("m", "p")},
}

# =============================================================================
# Condições comerciais (UI)
# =============================================================================

COND_PAGAMENTO_DEFAULT = "30/45/60"
PRAZO_ENTREGA_DEFAULT = "03 Dias"
FRETE_DEFAULT = "FOB - Material posto em São Paulo"

COND_PAGAMENTO_OPTIONS = [
    "À vista", "15 dias", "28 dias", "30 dias",
    "30/45", "30/60", COND_PAGAMENTO_DEFAULT, "30/60/90",
]
FRETE_OPTIONS = [
    FRETE_DEFAULT,
    "CIF - Material posto na Obra",
]

# =============================================================================
# Tema visual (CustomTkinter)
# =============================================================================

# -- Cores principais --------------------------------------------------------
COR_PRIMARIA = "#e94560"
COR_PRIMARIA_HOVER = "#c81e45"
COR_SUCESSO = "#28a745"
COR_SUCESSO_HOVER = "#218838"
COR_PERIGO = "#dc3545"
COR_PERIGO_HOVER = "#c82333"
COR_AVISO = "#ffc107"
COR_SECUNDARIA = "#6c757d"
COR_SECUNDARIA_HOVER = "#5a6268"

# -- Cores complementares (ações diversas) -----------------------------------
COR_INFO = "#0d6efd"
COR_INFO_HOVER = "#0b5ed7"
COR_LARANJA = "#fd7e14"
COR_LARANJA_HOVER = "#e96b0c"
COR_ROXO = "#6f42c1"
COR_ROXO_HOVER = "#5a32a8"
COR_CYAN = "#17a2b8"
COR_CYAN_HOVER = "#138496"
COR_VERDE_SEC = "#198754"
COR_VERDE_SEC_HOVER = "#157347"

# -- Sidebar -----------------------------------------------------------------
COR_SIDEBAR = "#1a1a2e"
COR_SIDEBAR_HOVER = "#16213e"
COR_SIDEBAR_TAGLINE = "#aaaaaa"
COR_SIDEBAR_BOTAO_DISCRETO = "#888888"

# -- Fundos e bordas ---------------------------------------------------------
COR_FUNDO = "#f0f0f0"
COR_FUNDO_ELEVADO = "#f7f7f7"
COR_FUNDO_PAINEL = "#f8f9fa"
COR_BORDA = "#cccccc"
COR_TEXTO_MUTED = "#666666"

# -- Fontes ------------------------------------------------------------------
FONTE_TITULO = ("Segoe UI", 22, "bold")
FONTE_SUBTITULO_G = ("Segoe UI", 18, "bold")
FONTE_SUBTITULO = ("Segoe UI", 16, "bold")
FONTE_FORM_LABEL = ("Segoe UI", 16)
FONTE_SUBTITULO_P = ("Segoe UI", 15, "bold")
FONTE_NORMAL = ("Segoe UI", 14)
FONTE_NORMAL_BOLD = ("Segoe UI", 14, "bold")
FONTE_LABEL = ("Segoe UI", 13)
FONTE_LABEL_BOLD = ("Segoe UI", 13, "bold")
FONTE_PEQUENA = ("Segoe UI", 12)
FONTE_PEQUENA_BOLD = ("Segoe UI", 12, "bold")
FONTE_SIDEBAR_TAGLINE = ("Segoe UI", 11)
FONTE_HELPER = ("Segoe UI", 11)
FONTE_MINI = ("Segoe UI", 10)
FONTE_SIDEBAR_LOGO = ("Segoe UI", 20, "bold")
FONTE_SUBTITULO_DIALOG = ("Segoe UI", 17, "bold")

# -- Tamanhos de botão -------------------------------------------------------
BTN_W_SM = 100
BTN_W_MD = 130
BTN_W_LG = 160

# -- Espaçamento e raio de borda ---------------------------------------------
CORNER_RADIUS_CARD = 10
CORNER_RADIUS_SM = 5
PAD_PAGINA = 20
PAD_CARD = 15
PAD_CAMPO = 5

__all__ = [n for n in dir() if n.isupper() and not n.startswith("_")]
