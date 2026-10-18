# Global Aço

Sistema desktop de gestão comercial — cotações, produtos, clientes, fornecedores e representantes.
Desenvolvido em **Python 3.13** com **CustomTkinter** (UI) e **MySQL** (banco de dados).

---

## Funcionalidades

- **Cotações** — criação, edição, conclusão, exportação para Excel (.xls) e envio por e-mail/WhatsApp
- **Produtos** — cadastro com categorias hierárquicas, múltiplos fornecedores por produto, importação em lote via Excel
- **Clientes** — cadastro completo com busca por CNPJ (API pública), observações e histórico
- **Fornecedores** — cadastro manual e busca automática via Google Places API
- **Representantes** — gestão de representantes comerciais
- **Vendedores / Planilhas** — controle de vendedores e planilhas de preço
- **Propaganda** — envio de e-mail marketing e WhatsApp com geração de texto via IA (Ollama ou API OpenAI-compatível)
- **Histórico** — consulta de cotações anteriores com filtros por status, vendedor e período
- **Relatórios** — exportação de dados para análise
- **Busca de empresas** — localização de potenciais clientes via Google Places API

## Estrutura do projeto

```
GlobalAco/
├── main.py                  # Ponto de entrada
├── config.py                # Constantes, fontes, cores
├── env_config.py            # Leitura de variáveis de ambiente (.env)
├── utils.py                 # Funções utilitárias (threads, formatação)
├── validators.py            # Validações de entrada
├── cnpj_api.py              # Consulta CNPJ (ReceitaWS)
├── cnpj_util.py             # Formatação e validação de CNPJ
├── models.py                # Modelos de dados
│
├── database/                # Camada de acesso a dados (MySQL)
│   ├── core.py              # Pool de conexões, helpers SQL
│   ├── schema.py            # Criação de tabelas e índices
│   ├── cotacoes_repo.py     # Repositório de cotações
│   ├── produtos_repo.py     # Repositório de produtos
│   ├── clientes_repo.py     # Repositório de clientes
│   └── ...                  # Demais repositórios (mixin pattern)
│
├── ui/                      # Interface gráfica (CustomTkinter)
│   ├── app.py               # Classe principal (herda ~12 mixins)
│   ├── components.py        # Componentes reutilizáveis (Treeview, botões)
│   ├── startup_dialog.py    # Diálogo de conexão inicial
│   ├── cotacao/             # Aba de cotações (dividida em mixins)
│   ├── produtos/            # Aba de produtos
│   ├── clientes/            # Aba de clientes
│   ├── historico/           # Aba de histórico
│   ├── cadastro_fornecedores/
│   ├── categorias_produto/
│   ├── representantes/
│   ├── vendedores_planilhas/
│   ├── importacao/          # Importação de planilhas
│   └── relatorios/          # Relatórios
│
├── export/                  # Exportação de cotações
│   ├── excel_fill/          # Preenchimento de templates Excel
│   └── messaging.py         # Envio por e-mail (SMTP) e WhatsApp
│
├── empresa_busca/           # Busca de empresas (Google Places)
├── propaganda/              # Motor de propaganda (e-mail + WhatsApp + IA)
├── templates/               # Templates Excel (.xls)
├── assets/                  # Logos e ícones
├── tools/                   # Scripts auxiliares (migração, split)
└── tests/                   # Testes automatizados (pytest)
```

## Requisitos

- Python 3.10+
- MySQL 5.7+ ou MariaDB 10.3+
- Dependências: `pip install -r requirements.txt` (ou instale manualmente: `customtkinter`, `mysql-connector-python`, `python-dotenv`, `xlrd`, `xlwt`, `openpyxl`, `Pillow`, `requests`)

## Configuração

1. Copie `.env.example` para `.env` e preencha os valores:

```env
# Banco de dados (obrigatório)
GLOBALACO_DB_HOST=192.168.1.20
GLOBALACO_DB_PORT=3306
GLOBALACO_DB_USER=globalaco
GLOBALACO_DB_PASSWORD=sua_senha
GLOBALACO_DB_NAME=global_aco
```

2. Variáveis opcionais (veja `.env.example` para a lista completa):
   - **Google Places API** — busca de empresas e fornecedores
   - **SMTP Gmail** — envio de propaganda por e-mail
   - **Ollama / OpenAI** — geração de textos com IA

3. O schema do banco é criado automaticamente na primeira execução.

## Templates e logos de exemplo

As planilhas em `templates/` e as imagens em `assets/` são **fictícias**: mantêm o layout das planilhas de cotação, mas CNPJ, endereço, telefone e e-mail são dados de exemplo (zeros) e os logos são placeholders.

Para usar os seus, coloque os arquivos em pastas fora do repositório e aponte no `.env`:

```
GLOBALACO_TEMPLATES_DIR=C:/caminho/templates
GLOBALACO_ASSETS_DIR=C:/caminho/assets
EMPRESA_ENDERECO=Rua ..., 123 - ...
VENDEDOR_TELEFONE_PADRAO=(11) 0000-0000
```

## Executar

```bash
python main.py
```

## Ollama (IA para propaganda)

Para geração de textos na aba de propaganda, o backend padrão é o [Ollama](https://ollama.com) (local, gratuito):

```bash
ollama serve
ollama pull llama3.2
```

Configure no `.env`:

```env
PROPAGANDA_IA_BACKEND=ollama
PROPAGANDA_OLLAMA_URL=http://127.0.0.1:11434
PROPAGANDA_OLLAMA_MODEL=llama3.2
PROPAGANDA_IA_TIMEOUT=120
```

Alternativa — qualquer API compatível com OpenAI (Groq, LM Studio, etc.):

```env
PROPAGANDA_IA_BACKEND=openai
PROPAGANDA_OPENAI_URL=https://api.groq.com/openai/v1
PROPAGANDA_OPENAI_KEY=sua_chave
PROPAGANDA_OPENAI_MODEL=llama-3.3-70b-versatile
```

## Testes

```bash
python -m pytest tests/ -v
```

## Build (executável)

```bash
pip install pyinstaller
pyinstaller GlobalAco.spec
```

O executável é gerado em `dist/GlobalAco/`.

## Ferramentas auxiliares (`tools/`)

| Script | Descrição |
|--------|-----------|
| `migrate_to_rds.py` | Migração de banco local para MySQL remoto (RDS) |
| `split_excel_fill.py` | Regenera `export/excel_fill/` a partir de monólito |
| `split_export_package.py` | Recria pacote `export/` a partir de `export.py` legado |

## Segurança

- Credenciais em `.env` (nunca versionadas)
- Queries parametrizadas em todo o projeto (sem SQL injection)
- Whitelists para nomes de colunas/tabelas em queries dinâmicas
- Arquivos temporários criados com `tempfile.mkstemp()` (sem paths previsíveis)
- Timeout em conexões SMTP
- Limites diários configuráveis para APIs externas
