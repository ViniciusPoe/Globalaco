# Documentação Técnica — Sistema Global Aço

## Visão Geral

O **Sistema Global Aço** é um sistema de gestão comercial desktop desenvolvido em **Python 3.13**, com interface gráfica em **CustomTkinter** e banco de dados **MySQL**. Ele centraliza o fluxo de trabalho de uma empresa do setor de aços e tubulações: emissão de cotações, gestão de produtos, clientes, fornecedores, representantes, transportadoras, vendedores, relatórios e propaganda.

**Stack principal:**
- Linguagem: Python 3.13
- Interface: CustomTkinter (tema dark/light personalizado)
- Banco: MySQL (conexão via `mysql-connector-python`)
- Exportação: `xlrd`/`xlwt` (Excel .xls), `fpdf` (PDF)
- Criptografia: `cryptography.fernet`
- APIs externas: Google Places, BrasilAPI, ReceitaWS, SMTP Gmail

---

## Estrutura de Diretórios

```
GlobalAco/
├── main.py                        # Ponto de entrada
├── env_config.py                  # Carregamento do .env
├── config.py                      # Constantes globais, temas, layout
├── utils.py                       # Funções utilitárias compartilhadas
├── validators.py                  # Validação de inputs (email, telefone, CNPJ)
├── cnpj_util.py                   # Validação e formatação CNPJ/CPF
├── cnpj_api.py                    # Consulta de CNPJ em APIs públicas
├── crypto_util.py                 # Criptografia de senhas SMTP
├── reminder_checker.py            # Daemon de lembretes (processo background)
├── reminder_alert.py              # Alertas nativos do Windows
│
├── database/                      # Camada de acesso a dados
├── ui/                            # Camada de interface gráfica
├── export/                        # Exportação: Excel, PDF, e-mail
├── empresa_busca/                 # Busca de empresas via Google Places
├── propaganda/                    # Módulo de marketing e IA
├── tests/                         # Testes automatizados
├── templates/                     # Templates .xls para cotação
└── assets/                        # Logotipo e ícones
```

---

## Arquivos Raiz

### `main.py` — Ponto de Entrada

```python
_handler = logging.handlers.RotatingFileHandler(
    _log_file, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8",
)
```

**O que faz:** Inicializa o sistema. Configura o log com rotação automática (máximo 5 MB por arquivo, guarda 3 backups), carrega as variáveis de ambiente do `.env` e abre a janela principal.

**Por que é feito assim:**
- O log com rotação evita que o arquivo cresça indefinidamente em produção
- Carregar `.env` antes de importar qualquer módulo garante que todas as variáveis já estão disponíveis quando o restante do código inicializa

```python
app = App()
if getattr(app, "_startup_cancelled", False):
    return
app.mainloop()
```

Se o usuário fechar o diálogo de seleção de vendedor/planilha sem confirmar, `_startup_cancelled` é `True` e o app encerra sem entrar no loop principal.

---

### `env_config.py` — Variáveis de Ambiente

**O que faz:** Detecta se o sistema está rodando como executável compilado (PyInstaller) ou em modo de desenvolvimento e carrega o `.env` correto.

```python
if getattr(sys, "frozen", False):
    # Executável compilado: .env fica na pasta do .exe
else:
    # Desenvolvimento: .env na raiz do projeto
```

**Por que:** O PyInstaller muda o diretório base do sistema. Sem esse tratamento, o app compilado não encontraria o `.env`.

---

### `config.py` — Constantes Globais

Centraliza toda a configuração visual e comportamental do sistema. Dividido em seções:

| Seção | O que define |
|---|---|
| Paths | Diretórios de templates, assets, base do projeto |
| Janela | Título, tamanho inicial (1280×800), tamanho mínimo (900×560) |
| Navegação | 10 páginas principais com ícones e labels |
| Negócio | Vendedor padrão, condições de pagamento, prazo de entrega, frete |
| Bitolas | Lista de diâmetros de tubos (1/4" até 6") |
| Unidades | UN, KG, M, PC, TN, M², M³, CX, BR |
| Tema | Cores (primária `#e94560`, sidebar `#1a1a2e`), fontes Segoe UI |

**Por que centralizar:** Qualquer mudança de tema ou regra de negócio tem um único ponto de edição, sem precisar vasculhar o código.

---

### `utils.py` — Utilitários Compartilhados

#### `safe_thread(target, on_done, on_error, widget)`

```python
def safe_thread(target, on_done, on_error, widget, daemon=True):
    def _run():
        try:
            result = target()
            widget.after(0, lambda: on_done(result))
        except Exception as exc:
            widget.after(0, lambda: on_error(exc))
    threading.Thread(target=_run, daemon=daemon).start()
```

**O que faz:** Executa uma função em thread separada (para não travar a UI) e devolve o resultado para a thread principal via `widget.after()`.

**Por que `widget.after()`:** O Tkinter não é thread-safe. Qualquer modificação de widgets fora da thread principal causa crashes. O `after()` agenda a execução no loop principal.

#### Funções de formatação

| Função | Exemplo |
|---|---|
| `fmt_money(1234.5)` | `"R$ 1.234,50"` |
| `fmt_num_cotacao("0331/001")` | `"0331 - 001"` |
| `parse_float("1.234,50")` | `1234.5` |

---

### `validators.py` — Validação de Inputs

#### `validar_telefone(telefone)`

Valida DDDs de todos os estados brasileiros. Aceita 10 dígitos (fixo) ou 11 dígitos (celular começando com 9). Rejeita DDDs inválidos como 00, 01, etc.

#### `validar_email(email)`

Validação por regex simples. Campo opcional: string vazia é aceita.

Importa e re-exporta todas as funções de `cnpj_util.py`, funcionando como ponto único de importação para validação.

---

### `cnpj_util.py` — CNPJ e CPF

Implementa do zero os algoritmos de validação:

**CPF:** 2 dígitos verificadores calculados com módulo 11.

**CNPJ:** 2 dígitos verificadores com pesos específicos `[5,4,3,2,9,8,7,6,5,4,3,2]` e `[6,5,4,3,2,9,8,7,6,5,4,3,2]`.

**Por que implementar localmente:** Evita dependência de biblioteca externa para uma lógica simples e bem documentada.

---

### `cnpj_api.py` — Consulta de CNPJ

```python
# Tenta BrasilAPI primeiro
# Se falhar, tenta ReceitaWS como fallback
```

Retorna dicionário padronizado: `{cnpj, razao_social, nome_fantasia, endereco, bairro, cidade, uf, cep, telefone}`.

**Por que duas APIs:** BrasilAPI pode ter instabilidades. O fallback garante que a consulta funcione mesmo assim.

---

### `crypto_util.py` — Criptografia

```python
from cryptography.fernet import Fernet

def encriptar(texto: str) -> str:
    chave = os.environ["SMTP_ENCRYPTION_KEY"].encode()
    f = Fernet(chave)
    return f.encrypt(texto.encode()).decode()
```

Usa AES-128-CBC via Fernet para guardar senhas SMTP dos vendedores no banco. A chave fica no `.env` e nunca vai para o banco.

**Por que Fernet:** É simétrico (necessário para decriptar e usar a senha), seguro e simples de usar.

---

## Camada de Banco de Dados (`database/`)

### `database/core.py` — Pool de Conexões e Helpers

#### Pool de Conexões Lazy

```python
class _LazyConnectionPool:
    def get_connection(self):
        # Retorna conexão disponível ou cria nova se pool não cheio
    def return_connection(self, conn):
        # Devolve conexão ao pool sem ping (rápido)
```

**Por que lazy:** Criar todas as conexões na inicialização aumenta o tempo de startup. Com lazy, conexões são criadas sob demanda, até o máximo configurado (padrão: 5).

#### Classe `Database` — Composição por Mixins

```python
class Database(
    DatabaseSchemaMixin,
    DatabaseProdutosRepoMixin,
    DatabaseCotacoesRepoMixin,
    DatabaseClientesRepoMixin,
    # ... 10 mixins no total
):
```

Cada mixin cuida de uma área do banco. Permite dividir ~800 linhas de código em arquivos menores e focados.

#### Context Manager `_cursor()`

```python
with self._cursor(commit=True) as cur:
    cur.execute(sql, params)
```

Gerencia automaticamente: abertura, commit/rollback, fechamento e devolução da conexão ao pool. Elimina a necessidade de `try/finally` em todo lugar.

#### Proteção contra SQL Injection em `_distinct_values()`

```python
_COLUNAS_PERMITIDAS = {"vendedor", "planilha", "razao_social"}

def _distinct_values(self, column, table):
    if column not in _COLUNAS_PERMITIDAS:
        raise ValueError(f"Coluna não permitida: {column}")
```

Whitelist explícita previne que um valor controlado pelo usuário seja interpolado como nome de coluna na query.

---

### `database/schema.py` — Schema e Migrações

**Versão atual:** 13

O sistema mantém uma tabela `_schema_version` e executa os `ALTER TABLE` / `CREATE TABLE` necessários quando detecta que o banco está em versão anterior.

**Principais tabelas:**

| Tabela | Propósito |
|---|---|
| `cotacoes` | Cabeçalho das cotações |
| `cotacao_itens` | Itens de cada cotação (FK → cotacoes) |
| `cotacao_numero_seq` | Sequência diária de numeração (ex: 0331 - 001) |
| `produtos` | Catálogo de produtos |
| `produto_categorias` | Hierarquia de categorias (árvore com `parent_id`) |
| `fornecedores` | Fornecedores cadastrados |
| `clientes` | Clientes |
| `vendedores` | Vendedores (com senha SMTP criptografada) |
| `planilhas_modelo` | Templates Excel para exportação |
| `transportadoras` | Empresas de transporte |
| `propaganda_modelos` | Templates de mensagens de marketing |
| `propaganda_envios` | Histórico de envios de propaganda |
| `lembretes` | Lembretes com data/hora |

---

### Repositórios (`*_repo.py`)

Cada arquivo é um mixin com métodos que encapsulam as queries de uma entidade.

#### `cotacoes_repo.py` — Numeração de Cotações

```python
def _reservar_numero_cotacao(self):
    # SELECT ... FOR UPDATE (lock de linha)
    # Incrementa sequência do dia
    # Retorna formato "MMDD - NNN"
    # Retry de até 12 tentativas em caso de deadlock
```

**Por que `FOR UPDATE`:** Em ambientes com múltiplos usuários, dois vendedores poderiam obter o mesmo número simultaneamente. O lock de linha serializa o acesso.

#### `fornecedores_repo.py` — Integridade de Nomes

Ao atualizar o nome de um fornecedor, o sistema sincroniza automaticamente todos os produtos vinculados a ele, mantendo a consistência.

#### `produtos_repo.py` — Deduplicação

Antes de inserir, normaliza o nome do produto (espaços extras removidos) e verifica se já existe um produto com mesmo nome + bitola + fornecedor. Se sim, atualiza em vez de duplicar.

---

## Camada de Interface (`ui/`)

### `ui/app.py` — Janela Principal

A classe `App` herda de mais de 12 mixins. No construtor:

1. Configura a janela (título, geometria)
2. Cria `self.db = Database()`
3. Inicializa estado da sessão (`vendedor_atual`, `planilha_nome`, `cotacao_itens`, etc.)
4. Exibe o diálogo de seleção de contexto
5. Constrói o layout (sidebar + área de conteúdo)
6. Inicia o checker de lembretes em background
7. Exibe a página de cotação

### `ui/startup_dialog.py` — Seleção Inicial

Dialog que aparece ao abrir o sistema. Permite escolher o **vendedor** e o **template de planilha** para a sessão. As informações ficam em `app.vendedor_atual`, `app.vendedor_info` e `app.planilha_nome`.

**Por que na inicialização:** Todo o fluxo de cotação/exportação depende de saber qual vendedor está operando e qual template usar. Forçar a seleção no início evita estados inválidos.

### `ui/components.py` — Componentes Reutilizáveis

Define as cores dos tags do Treeview:

| Tag | Uso |
|---|---|
| `even/odd` | Linhas alternadas branco/azul claro |
| `desconto` | Linha com desconto (verde) |
| `acrescimo` | Linha com acréscimo (amarelo) |
| `pedido/reprovada` | Status de cotação no histórico |

```python
def _kill_class_mousewheel():
    # Remove o binding padrão de mousewheel das classes Treeview e Listbox
```

**Por que remover o binding de classe:** O Tk processa eventos em 3 níveis: bind_all → classe → instância. O binding de classe do Treeview interfere com o scroll de widgets pai. Remove-se a nível de classe e recoloca-se com controle manual.

---

## Módulos de UI por Página

### `ui/cotacao/` — Nova Cotação

O módulo mais complexo do sistema. Dividido em 8 mixins:

| Arquivo | Responsabilidade |
|---|---|
| `build_mixin.py` | Constrói o layout visual da página |
| `cnpj_mixin.py` | Busca CNPJ nas APIs e preenche o formulário |
| `items_mixin.py` | Adiciona, edita e remove itens da cotação |
| `persistence_mixin.py` | Salva/carrega rascunho na tabela `cotacao_secoes` |
| `search_mixin.py` | Busca clientes existentes para pré-preencher |
| `workflow_mixin.py` | Controla o fluxo: nova → editando → finalizada |

**Fluxo de uma cotação:**
1. Vendedor digita CNPJ → sistema busca na API → preenche dados do cliente
2. Adiciona itens (produto, quantidade, unidade, preço)
3. Aplica descontos/acréscimos por item ou global
4. Finaliza → gera Excel e/ou PDF → envia por e-mail ou WhatsApp

### `ui/produtos/` — Catálogo de Produtos

Permite cadastrar produtos com:
- Hierarquia de categorias (ex: Tubos > Carbono > Sem Costura)
- Múltiplos fornecedores por produto
- Bitola e unidade específicas

### `ui/clientes/` — Clientes e Propaganda

Além do CRUD padrão, inclui:
- `propaganda_mixin.py` — Seleção de clientes para campanha
- `propaganda_dialog_mixin.py` — Criação e pré-visualização da mensagem
- `propaganda_envio_mixin.py` — Envio por e-mail ou WhatsApp com controle de cooldown

### `ui/historico/` — Histórico de Cotações

Lista todas as cotações com filtros de status:
- **Pendente:** Cotação emitida, aguardando resposta
- **Pedido:** Cliente confirmou o pedido
- **Reprovada:** Cliente não aprovou

Permite reabrir para edição, copiar ou reexportar.

### `ui/importacao/` — Importação de Produtos

Aceita texto livre colado pelo usuário e interpreta automaticamente:
- Tipo de peça (cotovelo, tê, união, curva, etc.)
- Bitola/diâmetro (1/4", 1/2", etc.)
- Aplica mapeamentos de nomenclatura da tabela `nomenclaturas`

### `ui/relatorios/` — Relatórios

Filtros disponíveis: período, vendedor, planilha, cliente. Gera:
- Tabela de cotações com totais
- Gráficos (matplotlib)
- Exportação CSV/Excel
- Resumo de comissões por mês/vendedor

### `ui/cadastro_fornecedores/` — Fornecedores com Google Places

Além do CRUD, permite buscar novos fornecedores por produto via Google Places:
- Digita o produto e UF
- Sistema busca empresas relevantes
- Deduplica (não sugere empresas já cadastradas)
- Respeita cota diária de consultas

---

## Camada de Exportação (`export/`)

### `export/excel_export.py` — Geração do Excel

O sistema suporta múltiplos templates de planilha (UNITUBOS, PRIME TUBOS, GLOBAL ACO, etc.). A função `_scan_layout()` lê o template e detecta automaticamente as posições dos campos.

```python
# Para cada template, existe uma customização específica:
_customizar_global_aco(wb, ...)
_customizar_unitubos_prime(wb, ...)
```

**Por que escanear o layout:** Cada empresa parceira usa seu próprio template. Em vez de hardcodar posições, o sistema lê o template e encontra os campos por busca de texto.

### `export/pdf_export.py` — Geração do PDF

Usa `fpdf` para gerar PDF da cotação com logo, cabeçalho, tabela de itens, condições e totais. Alternativa ao Excel quando o cliente prefere PDF.

### `export/messaging.py` — Envio de E-mail

```python
def enviar_email(remetente, senha, destinatario, assunto, corpo, anexos, imagens):
    # Cria mensagem MIME multipart
    # Embute imagens inline (cid:) se fornecidas
    # Conecta ao Gmail via SMTP TLS (porta 587)
    # Envia com os anexos (PDF, Excel)
```

**Por que `cid:` para imagens:** Imagens como logo podem ser embutidas diretamente no corpo HTML sem precisar de link externo, garantindo que apareçam mesmo offline.

---

## Busca de Empresas (`empresa_busca/`)

### `empresa_busca/service.py` — Orquestrador

Faz a ponte entre a UI e a API do Google Places:
1. Verifica cota diária restante
2. Chama a API com o texto de busca
3. Filtra resultados já cadastrados
4. Registra o consumo da cota
5. Retorna lista de empresas novas

### `empresa_busca/quota.py` — Cota Diária

```python
class DailyQuota:
    # Persiste em ~/.globalaco/{nome}.json
    # Estrutura: {"date": "2026-03-31", "count": 12}
    # Reseta automaticamente no próximo dia
```

**Por que arquivo JSON:** Simples, funciona sem banco, sobrevive ao reinício do app, e é fácil de inspecionar manualmente.

### `empresa_busca/dedup.py` — Deduplicação

```python
def chave_dedup_global(row):
    if row.get("place_resource"):
        return f"p:{row['place_resource']}"
    # Fallback: SHA256 de (nome normalizado + telefone + endereço)
    return f"h:{hash}"
```

**Por que duas estratégias:** O Google Places tem um ID único por estabelecimento (`place_resource`), mas nem sempre está disponível. O hash garante deduplicação mesmo sem o ID.

---

## Módulo de Propaganda (`propaganda/`)

### `propaganda/ia_gerar_texto.py` — Geração de Texto com IA

Conecta a um modelo de linguagem (LLM) local via Ollama ou em nuvem via API compatível com OpenAI (Groq, LM Studio).

**Prompt do sistema:** Instrui a IA a ser redatora B2B para a Global Aço, variando estilo, usando emojis, e **nunca removendo** os placeholders `{empresa}`, `{contato}`, `{vendedor}`, `{produto}`, `{telefone_vendedor}`.

**Formatos de saída:**
- **E-mail:** 2–5 parágrafos, tom profissional
- **WhatsApp:** Máximo 700 caracteres, direto, informal
- **Assunto:** Máximo 120 caracteres com emoji

A IA retorna JSON com os três campos, que são exibidos na interface para revisão antes do envio.

### `propaganda/limites.py` — Limites Configuráveis

```python
def propaganda_whatsapp_por_dia() -> int:
    # Padrão: 10, máx: 50
    # Configurável via PROPAGANDA_WHATSAPP_POR_DIA no .env
```

**Por que limites:** WhatsApp tem política anti-spam. Enviar muitas mensagens em sequência pode resultar em bloqueio do número.

---

## Sistema de Lembretes

### `reminder_checker.py` — Daemon Background

```python
# Mutex do Windows: "Global_Aco_Reminder_Checker_Mutex"
# Garante que apenas uma instância roda por vez
# Loop: verifica lembretes pendentes a cada N segundos
```

Roda como processo separado (via `subprocess.Popen`) para que os alertas continuem mesmo se a janela principal estiver minimizada.

### `reminder_alert.py` — Alertas Nativos

Usa a API Win32 diretamente para:
1. Mostrar um `MessageBox` nativo do Windows
2. Trazer a janela principal do app para o primeiro plano (`SetForegroundWindow`)

**Por que Win32 diretamente:** Os dialogs do Tkinter e CustomTkinter não aparecem na frente de outras janelas de forma confiável em Windows. O Win32 tem controle direto sobre o Z-order.

---

## Padrões de Design Utilizados

| Padrão | Onde é usado | Por quê |
|---|---|---|
| **Mixin Composition** | `App`, `Database`, todos os módulos de UI | Divide classes grandes em arquivos focados e reutilizáveis |
| **Repository Pattern** | `database/*_repo.py` | Isola queries do código de negócio |
| **Context Manager** | `database/core.py (_cursor)` | Garante limpeza de recursos (conexão, cursor) |
| **Lazy Pool** | `_LazyConnectionPool` | Cria conexões só quando necessário |
| **Callback Threading** | `utils.safe_thread` | Thread-safe: evita modificar UI fora do loop principal |
| **Whitelist SQL** | `_distinct_values()` | Previne SQL injection em nomes de colunas |
| **Graceful Fallback** | `cnpj_api.py` | Fallback entre BrasilAPI e ReceitaWS |
| **Versioned Schema** | `database/schema.py` | Migração automática sem perda de dados |
| **Layout Scanning** | `export/excel_export.py` | Suporta múltiplos templates sem hardcode |
| **File-based Quota** | `empresa_busca/quota.py` | Persistência simples sem banco |

---

## Fluxo Principal: Emitir uma Cotação

```
1. Usuário abre o sistema
   → startup_dialog.py: seleciona vendedor + planilha

2. Página de Cotação (ui/cotacao/)
   → Digita CNPJ do cliente
   → cnpj_mixin.py: consulta BrasilAPI / ReceitaWS
   → Preenche automaticamente: razão social, endereço, telefone

3. Adiciona itens
   → items_mixin.py: produto, qtd, unidade, preço unitário
   → Aplica descontos/acréscimos por item

4. Finaliza cotação
   → cotacoes_repo.py: reserva número (ex: "0331 - 001") com SELECT FOR UPDATE
   → Salva cabeçalho + itens no banco

5. Exportação
   → excel_export.py: carrega template .xls, escaneia layout, preenche dados
   → pdf_export.py (opcional): gera PDF via fpdf

6. Envio
   → messaging.py: envia via SMTP (Gmail) com anexo Excel/PDF
   → Ou gera link WhatsApp
```

---

## Configuração do Ambiente

Copie `.env.example` para `.env` e preencha:

```env
# Banco de dados MySQL
GLOBALACO_DB_HOST=SEU_IP_AQUI
GLOBALACO_DB_PORT=3306
GLOBALACO_DB_USER=SEU_USUARIO_AQUI
GLOBALACO_DB_PASSWORD=sua_senha
GLOBALACO_DB_NAME=SEU_BANCO_AQUI

# Criptografia de senhas SMTP (obrigatório para envio de e-mail)
# Gere com: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
SMTP_ENCRYPTION_KEY=sua_chave_aqui

# Google Places (opcional, para busca de empresas/fornecedores)
GOOGLE_PLACES_API_KEY=sua_chave_aqui

# IA para propaganda (opcional, usa Ollama por padrão)
PROPAGANDA_IA_BACKEND=ollama
```

---

## Executando o Sistema

```bash
# Instalar dependências
pip install -r requirements.txt

# Executar
python main.py
```

---

*Documentação gerada em 2026-03-31*
