PRAGMA foreign_keys=OFF;

CREATE TABLE IF NOT EXISTS `_schema_version` (
  `id` INTEGER NOT NULL,
  `version` INTEGER NOT NULL,
  PRIMARY KEY (`id`)
);

CREATE TABLE IF NOT EXISTS `agenda_categories` (
  `id` TEXT NOT NULL,
  `name` TEXT NOT NULL,
  `color` TEXT NOT NULL,
  `icon` TEXT DEFAULT NULL,
  `createdAt` TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  PRIMARY KEY (`id`)
);

CREATE TABLE IF NOT EXISTS `agenda_events` (
  `id` TEXT NOT NULL,
  `title` TEXT NOT NULL,
  `description` TEXT,
  `date` TEXT NOT NULL,
  `startTime` TEXT DEFAULT NULL,
  `endTime` TEXT DEFAULT NULL,
  `allDay` INTEGER NOT NULL DEFAULT '0',
  `priority` TEXT NOT NULL DEFAULT 'MEDIUM',
  `status` TEXT NOT NULL DEFAULT 'PENDING',
  `categoryId` TEXT DEFAULT NULL,
  `transactionId` TEXT DEFAULT NULL,
  `recurrenceRule` TEXT DEFAULT NULL,
  `recurrenceEnd` TEXT DEFAULT NULL,
  `parentEventId` TEXT DEFAULT NULL,
  `reminderMinutes` INTEGER DEFAULT NULL,
  `completedAt` TEXT DEFAULT NULL,
  `createdAt` TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  `updatedAt` TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  `isFreelancer` INTEGER NOT NULL DEFAULT '0',
  `freelanceAmount` REAL DEFAULT NULL,
  PRIMARY KEY (`id`),
  CONSTRAINT `agenda_events_categoryId_fkey` FOREIGN KEY (`categoryId`) REFERENCES `agenda_categories` (`id`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `agenda_events_parentEventId_fkey` FOREIGN KEY (`parentEventId`) REFERENCES `agenda_events` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `agenda_events_transactionId_fkey` FOREIGN KEY (`transactionId`) REFERENCES `transactions` (`id`) ON DELETE SET NULL ON UPDATE CASCADE
);
CREATE UNIQUE INDEX IF NOT EXISTS `agenda_events_agenda_events_transactionId_key` ON `agenda_events` (`transactionId`);
CREATE UNIQUE INDEX IF NOT EXISTS `agenda_events_agenda_events_parentEventId_date_key` ON `agenda_events` (`parentEventId`,`date`);
CREATE INDEX IF NOT EXISTS `agenda_events_agenda_events_date_idx` ON `agenda_events` (`date`);
CREATE INDEX IF NOT EXISTS `agenda_events_agenda_events_status_idx` ON `agenda_events` (`status`);
CREATE INDEX IF NOT EXISTS `agenda_events_agenda_events_priority_idx` ON `agenda_events` (`priority`);
CREATE INDEX IF NOT EXISTS `agenda_events_agenda_events_categoryId_idx` ON `agenda_events` (`categoryId`);
CREATE INDEX IF NOT EXISTS `agenda_events_agenda_events_date_status_idx` ON `agenda_events` (`date`,`status`);

CREATE TABLE IF NOT EXISTS `budgets` (
  `id` TEXT NOT NULL,
  `month` INTEGER NOT NULL,
  `year` INTEGER NOT NULL,
  `totalLimit` REAL NOT NULL,
  `notes` TEXT,
  `createdAt` TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  `updatedAt` TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  PRIMARY KEY (`id`)
);
CREATE UNIQUE INDEX IF NOT EXISTS `budgets_budgets_month_year_key` ON `budgets` (`month`,`year`);

CREATE TABLE IF NOT EXISTS `cadastro_fornecedor_observacoes` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `cadastro_fornecedor_id` INTEGER NOT NULL,
  `texto` TEXT NOT NULL,
  `created_at` TEXT NULL DEFAULT (datetime('now','localtime')),
  CONSTRAINT `fk_cad_forn_obs` FOREIGN KEY (`cadastro_fornecedor_id`) REFERENCES `cadastro_fornecedores` (`id`) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS `cadastro_fornecedor_observacoes_idx_cad_forn_obs_id` ON `cadastro_fornecedor_observacoes` (`cadastro_fornecedor_id`);

CREATE TABLE IF NOT EXISTS `cadastro_fornecedor_produtos` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `fornecedor_id` INTEGER NOT NULL,
  `descricao` TEXT NOT NULL,
  `valor` REAL DEFAULT '0',
  CONSTRAINT `fk_cad_forn_prod` FOREIGN KEY (`fornecedor_id`) REFERENCES `cadastro_fornecedores` (`id`) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS `cadastro_fornecedor_produtos_fk_cad_forn_prod` ON `cadastro_fornecedor_produtos` (`fornecedor_id`);

CREATE TABLE IF NOT EXISTS `cadastro_fornecedores` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `nome` TEXT NOT NULL,
  `telefone` TEXT DEFAULT '',
  `created_at` TEXT NULL DEFAULT (datetime('now','localtime')),
  `email` TEXT DEFAULT '',
  `whatsapp` TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS `cliente_observacoes` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `cliente_id` INTEGER NOT NULL,
  `texto` TEXT NOT NULL,
  `created_at` TEXT NULL DEFAULT (datetime('now','localtime')),
  CONSTRAINT `fk_cliente_obs_cliente` FOREIGN KEY (`cliente_id`) REFERENCES `clientes` (`id`) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS `cliente_observacoes_idx_cliente_obs_cliente_id` ON `cliente_observacoes` (`cliente_id`);

CREATE TABLE IF NOT EXISTS `clientes` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `nome_empresa` TEXT NOT NULL,
  `cnpj_cpf` TEXT DEFAULT '',
  `telefone` TEXT DEFAULT '',
  `email` TEXT DEFAULT '',
  `contato` TEXT DEFAULT '',
  `created_at` TEXT NULL DEFAULT (datetime('now','localtime')),
  `cidade` TEXT DEFAULT '',
  `whatsapp` TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS `cotacao_itens` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `cotacao_id` INTEGER DEFAULT NULL,
  `item_numero` INTEGER DEFAULT NULL,
  `quantidade` REAL DEFAULT '0',
  `unidade` TEXT DEFAULT 'UN',
  `descricao` TEXT,
  `preco_unitario` REAL DEFAULT '0',
  `preco_total` REAL DEFAULT '0',
  CONSTRAINT `fk_cotacao_item` FOREIGN KEY (`cotacao_id`) REFERENCES `cotacoes` (`id`) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS `cotacao_itens_idx_cotacao_itens_cotacao_id` ON `cotacao_itens` (`cotacao_id`);

CREATE TABLE IF NOT EXISTS `cotacao_numero_seq` (
  `prefix` TEXT NOT NULL,
  `last_seq` INTEGER NOT NULL,
  PRIMARY KEY (`prefix`)
);

CREATE TABLE IF NOT EXISTS `cotacao_observacoes` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `cotacao_id` INTEGER NOT NULL,
  `texto` TEXT NOT NULL,
  `created_at` TEXT NULL DEFAULT (datetime('now','localtime')),
  CONSTRAINT `fk_observacao_cotacao` FOREIGN KEY (`cotacao_id`) REFERENCES `cotacoes` (`id`) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS `cotacao_observacoes_idx_cotacao_obs_cotacao_id` ON `cotacao_observacoes` (`cotacao_id`);

CREATE TABLE IF NOT EXISTS `cotacao_secoes` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `chave` TEXT NOT NULL,
  `dados` TEXT NOT NULL,
  `atualizada_em` TEXT NULL DEFAULT (datetime('now','localtime'))
);
CREATE UNIQUE INDEX IF NOT EXISTS `cotacao_secoes_chave` ON `cotacao_secoes` (`chave`);

CREATE TABLE IF NOT EXISTS `cotacoes` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `numero` TEXT DEFAULT NULL,
  `cnpj` TEXT DEFAULT '',
  `razao_social` TEXT DEFAULT '',
  `endereco` TEXT DEFAULT '',
  `bairro` TEXT DEFAULT '',
  `cidade` TEXT DEFAULT '',
  `uf` TEXT DEFAULT '',
  `cep` TEXT DEFAULT '',
  `inscricao_estadual` TEXT DEFAULT '',
  `telefone` TEXT DEFAULT '',
  `celular` TEXT DEFAULT '',
  `email` TEXT DEFAULT '',
  `contato_nome` TEXT DEFAULT '',
  `contato_telefone` TEXT DEFAULT '',
  `cond_pagamento` TEXT DEFAULT '30/45/60',
  `prazo_entrega` TEXT DEFAULT '03 Dias',
  `frete` TEXT DEFAULT 'FOB - Material posto em São Paulo',
  `transportadora` TEXT DEFAULT '',
  `status` TEXT DEFAULT 'pendente',
  `created_at` TEXT NULL DEFAULT (datetime('now','localtime')),
  `vendedor` TEXT DEFAULT '',
  `planilha` TEXT DEFAULT '',
  `pedido_em` TEXT DEFAULT NULL,
  `comissao_percentual` REAL DEFAULT '0'
);
CREATE INDEX IF NOT EXISTS `cotacoes_idx_cotacoes_created_at` ON `cotacoes` (`created_at`);
CREATE INDEX IF NOT EXISTS `cotacoes_idx_cotacoes_status` ON `cotacoes` (`status`);

CREATE TABLE IF NOT EXISTS `empresa_busca_itens` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `busca_id` INTEGER NOT NULL,
  `ordem` INTEGER NOT NULL,
  `descoberta_id` INTEGER DEFAULT NULL,
  `nome_empresa` TEXT DEFAULT NULL,
  `cnpj_cpf` TEXT DEFAULT '',
  `telefone` TEXT DEFAULT '',
  `site` TEXT DEFAULT '',
  `endereco` TEXT,
  `place_resource` TEXT DEFAULT '',
  CONSTRAINT `fk_busca_item_busca` FOREIGN KEY (`busca_id`) REFERENCES `empresa_buscas` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_busca_item_desc` FOREIGN KEY (`descoberta_id`) REFERENCES `empresa_descoberta_places` (`id`) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS `empresa_busca_itens_fk_busca_item_desc` ON `empresa_busca_itens` (`descoberta_id`);
CREATE INDEX IF NOT EXISTS `empresa_busca_itens_idx_empresa_busca_itens_busca` ON `empresa_busca_itens` (`busca_id`);

CREATE TABLE IF NOT EXISTS `empresa_buscas` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `termo` TEXT NOT NULL,
  `uf_filtro` TEXT DEFAULT NULL,
  `quantidade_solicitada` INTEGER NOT NULL,
  `total_retornado` INTEGER NOT NULL DEFAULT '0',
  `criada_em` TEXT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS `empresa_descoberta_places` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `dedup_key` TEXT NOT NULL,
  `place_resource` TEXT DEFAULT '',
  `nome_empresa` TEXT NOT NULL,
  `telefone` TEXT DEFAULT '',
  `site` TEXT DEFAULT '',
  `endereco` TEXT,
  `cidade` TEXT DEFAULT '',
  `criada_em` TEXT NULL DEFAULT (datetime('now','localtime'))
);
CREATE UNIQUE INDEX IF NOT EXISTS `empresa_descoberta_places_uk_empresa_desc_dedup` ON `empresa_descoberta_places` (`dedup_key`);

CREATE TABLE IF NOT EXISTS `finance_categories` (
  `id` TEXT NOT NULL,
  `name` TEXT NOT NULL,
  `type` TEXT NOT NULL,
  `color` TEXT NOT NULL,
  `icon` TEXT DEFAULT NULL,
  `budgetAmount` REAL DEFAULT NULL,
  `createdAt` TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  PRIMARY KEY (`id`)
);

CREATE TABLE IF NOT EXISTS `fornecedor_observacoes` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `fornecedor_id` INTEGER NOT NULL,
  `texto` TEXT NOT NULL,
  `created_at` TEXT NULL DEFAULT (datetime('now','localtime')),
  CONSTRAINT `fk_forn_obs_fornecedor` FOREIGN KEY (`fornecedor_id`) REFERENCES `fornecedores` (`id`) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS `fornecedor_observacoes_idx_forn_obs_fornecedor_id` ON `fornecedor_observacoes` (`fornecedor_id`);

CREATE TABLE IF NOT EXISTS `fornecedor_places_busca_itens` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `busca_id` INTEGER NOT NULL,
  `ordem` INTEGER NOT NULL,
  `descoberta_id` INTEGER DEFAULT NULL,
  `nome_empresa` TEXT DEFAULT NULL,
  `cnpj_cpf` TEXT DEFAULT '',
  `telefone` TEXT DEFAULT '',
  `site` TEXT DEFAULT '',
  `endereco` TEXT,
  `place_resource` TEXT DEFAULT '',
  CONSTRAINT `fk_forn_places_item_busca` FOREIGN KEY (`busca_id`) REFERENCES `fornecedor_places_buscas` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_forn_places_item_desc` FOREIGN KEY (`descoberta_id`) REFERENCES `fornecedor_places_descobertas` (`id`) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS `fornecedor_places_busca_itens_fk_forn_places_item_busca` ON `fornecedor_places_busca_itens` (`busca_id`);
CREATE INDEX IF NOT EXISTS `fornecedor_places_busca_itens_fk_forn_places_item_desc` ON `fornecedor_places_busca_itens` (`descoberta_id`);

CREATE TABLE IF NOT EXISTS `fornecedor_places_buscas` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `termo` TEXT NOT NULL,
  `uf_filtro` TEXT DEFAULT NULL,
  `quantidade_solicitada` INTEGER NOT NULL,
  `total_retornado` INTEGER NOT NULL DEFAULT '0',
  `criada_em` TEXT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS `fornecedor_places_descobertas` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `dedup_key` TEXT NOT NULL,
  `place_resource` TEXT DEFAULT '',
  `nome_empresa` TEXT NOT NULL,
  `telefone` TEXT DEFAULT '',
  `site` TEXT DEFAULT '',
  `endereco` TEXT,
  `cidade` TEXT DEFAULT '',
  `criada_em` TEXT NULL DEFAULT (datetime('now','localtime'))
);
CREATE UNIQUE INDEX IF NOT EXISTS `fornecedor_places_descobertas_uk_forn_places_dedup` ON `fornecedor_places_descobertas` (`dedup_key`);

CREATE TABLE IF NOT EXISTS `fornecedores` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `nome` TEXT NOT NULL,
  `telefone` TEXT DEFAULT '',
  `email` TEXT DEFAULT '',
  `whatsapp` TEXT DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS `fornecedores_nome` ON `fornecedores` (`nome`);

CREATE TABLE IF NOT EXISTS `lembretes` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `entidade_tipo` TEXT NOT NULL,
  `entidade_id` INTEGER NOT NULL,
  `entidade_nome` TEXT DEFAULT '',
  `observacao_id` INTEGER NOT NULL,
  `data_lembrete` TEXT NOT NULL,
  `titulo` TEXT NOT NULL,
  `notificado` INTEGER DEFAULT '0',
  `created_at` TEXT NULL DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS `lembretes_idx_lembretes_data` ON `lembretes` (`data_lembrete`,`notificado`);
CREATE INDEX IF NOT EXISTS `lembretes_idx_lembretes_entidade` ON `lembretes` (`entidade_tipo`,`entidade_id`);

CREATE TABLE IF NOT EXISTS `login_rate_limits` (
  `key` TEXT NOT NULL,
  `attempts` INTEGER NOT NULL DEFAULT '0',
  `windowStartedAt` TEXT NOT NULL,
  `lockedUntil` TEXT DEFAULT NULL,
  `createdAt` TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  `updatedAt` TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  PRIMARY KEY (`key`)
);
CREATE INDEX IF NOT EXISTS `login_rate_limits_login_rate_limits_lockedUntil_idx` ON `login_rate_limits` (`lockedUntil`);

CREATE TABLE IF NOT EXISTS `nomenclaturas` (
  `termo` TEXT NOT NULL,
  `reconhecer_como` TEXT NOT NULL,
  PRIMARY KEY (`termo`)
);

CREATE TABLE IF NOT EXISTS `planilhas_modelo` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `nome` TEXT NOT NULL,
  `arquivo_xls` TEXT NOT NULL,
  `created_at` TEXT NULL DEFAULT (datetime('now','localtime'))
);
CREATE UNIQUE INDEX IF NOT EXISTS `planilhas_modelo_nome` ON `planilhas_modelo` (`nome`);

CREATE TABLE IF NOT EXISTS `produto_categorias` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `parent_id` INTEGER DEFAULT NULL,
  `nome` TEXT NOT NULL,
  `ordem` INTEGER NOT NULL DEFAULT '0',
  CONSTRAINT `fk_pc_parent` FOREIGN KEY (`parent_id`) REFERENCES `produto_categorias` (`id`) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS `produto_categorias_idx_prod_categorias_parent` ON `produto_categorias` (`parent_id`);

CREATE TABLE IF NOT EXISTS `produtos` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `nome_produto` TEXT NOT NULL,
  `bitola` TEXT DEFAULT '',
  `unidade` TEXT DEFAULT 'UN',
  `preco_unitario` REAL DEFAULT '0',
  `fornecedor` TEXT DEFAULT '',
  `created_at` TEXT NULL DEFAULT (datetime('now','localtime')),
  `categoria_id` INTEGER DEFAULT NULL,
  CONSTRAINT `fk_produtos_categoria` FOREIGN KEY (`categoria_id`) REFERENCES `produto_categorias` (`id`) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS `produtos_idx_produtos_nome` ON `produtos` (`nome_produto`);
CREATE INDEX IF NOT EXISTS `produtos_idx_produtos_categoria_id` ON `produtos` (`categoria_id`);

CREATE TABLE IF NOT EXISTS `propaganda_envios` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `vendedor_id` INTEGER NOT NULL,
  `cliente_id` INTEGER NOT NULL,
  `canal` TEXT NOT NULL,
  `criada_em` TEXT NULL DEFAULT (datetime('now','localtime')),
  CONSTRAINT `fk_prop_env_cli` FOREIGN KEY (`cliente_id`) REFERENCES `clientes` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_prop_env_vend` FOREIGN KEY (`vendedor_id`) REFERENCES `vendedores` (`id`) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS `propaganda_envios_fk_prop_env_cli` ON `propaganda_envios` (`cliente_id`);
CREATE INDEX IF NOT EXISTS `propaganda_envios_idx_prop_env_vend_cli_canal` ON `propaganda_envios` (`vendedor_id`,`cliente_id`,`canal`);
CREATE INDEX IF NOT EXISTS `propaganda_envios_idx_prop_env_vend_data` ON `propaganda_envios` (`vendedor_id`,`criada_em`);

CREATE TABLE IF NOT EXISTS `propaganda_ia_treinamento` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `tipo` TEXT NOT NULL,
  `titulo` TEXT DEFAULT '',
  `texto` TEXT NOT NULL,
  `created_at` TEXT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS `propaganda_modelos` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `titulo` TEXT NOT NULL,
  `tipo` TEXT NOT NULL DEFAULT 'ambos',
  `assunto_email` TEXT DEFAULT '',
  `corpo_email` TEXT,
  `corpo_whatsapp` TEXT,
  `atualizado_em` TEXT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS `transactions` (
  `id` TEXT NOT NULL,
  `description` TEXT NOT NULL,
  `amount` REAL NOT NULL,
  `type` TEXT NOT NULL,
  `date` TEXT NOT NULL,
  `notes` TEXT,
  `categoryId` TEXT NOT NULL,
  `isRecurring` INTEGER NOT NULL DEFAULT '0',
  `recurrenceRule` TEXT DEFAULT NULL,
  `recurrenceEnd` TEXT DEFAULT NULL,
  `parentId` TEXT DEFAULT NULL,
  `paid` INTEGER NOT NULL DEFAULT '0',
  `paidAt` TEXT DEFAULT NULL,
  `dueDate` TEXT DEFAULT NULL,
  `createdAt` TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  `updatedAt` TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  PRIMARY KEY (`id`),
  CONSTRAINT `transactions_categoryId_fkey` FOREIGN KEY (`categoryId`) REFERENCES `finance_categories` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `transactions_parentId_fkey` FOREIGN KEY (`parentId`) REFERENCES `transactions` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
);
CREATE UNIQUE INDEX IF NOT EXISTS `transactions_transactions_parentId_date_key` ON `transactions` (`parentId`,`date`);
CREATE INDEX IF NOT EXISTS `transactions_transactions_date_idx` ON `transactions` (`date`);
CREATE INDEX IF NOT EXISTS `transactions_transactions_type_idx` ON `transactions` (`type`);
CREATE INDEX IF NOT EXISTS `transactions_transactions_categoryId_idx` ON `transactions` (`categoryId`);
CREATE INDEX IF NOT EXISTS `transactions_transactions_paid_idx` ON `transactions` (`paid`);
CREATE INDEX IF NOT EXISTS `transactions_transactions_dueDate_idx` ON `transactions` (`dueDate`);
CREATE INDEX IF NOT EXISTS `transactions_transactions_date_type_idx` ON `transactions` (`date`,`type`);

CREATE TABLE IF NOT EXISTS `transportadora_cidades` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `transportadora_id` INTEGER NOT NULL,
  `cidade` TEXT NOT NULL,
  CONSTRAINT `fk_transportadora_cidade` FOREIGN KEY (`transportadora_id`) REFERENCES `transportadoras` (`id`) ON DELETE CASCADE
);
CREATE UNIQUE INDEX IF NOT EXISTS `transportadora_cidades_uk_transp_cidade` ON `transportadora_cidades` (`transportadora_id`,`cidade`);
CREATE INDEX IF NOT EXISTS `transportadora_cidades_idx_transportadora_cidades_transportadora` ON `transportadora_cidades` (`transportadora_id`);
CREATE INDEX IF NOT EXISTS `transportadora_cidades_idx_transportadora_cidades_cidade` ON `transportadora_cidades` (`cidade`);

CREATE TABLE IF NOT EXISTS `transportadora_observacoes` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `transportadora_id` INTEGER NOT NULL,
  `texto` TEXT NOT NULL,
  `created_at` TEXT NULL DEFAULT (datetime('now','localtime')),
  CONSTRAINT `fk_transp_obs` FOREIGN KEY (`transportadora_id`) REFERENCES `transportadoras` (`id`) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS `transportadora_observacoes_idx_transp_obs_transportadora_id` ON `transportadora_observacoes` (`transportadora_id`);

CREATE TABLE IF NOT EXISTS `transportadoras` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `nome` TEXT NOT NULL,
  `cnpj` TEXT DEFAULT '',
  `email` TEXT DEFAULT '',
  `telefone` TEXT DEFAULT '',
  `endereco` TEXT,
  `created_at` TEXT NULL DEFAULT (datetime('now','localtime')),
  `whatsapp` TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS `vendedores` (
  `id` INTEGER PRIMARY KEY AUTOINCREMENT,
  `nome` TEXT NOT NULL,
  `telefone_exibicao` TEXT DEFAULT '',
  `email` TEXT DEFAULT '',
  `whatsapp` TEXT DEFAULT '',
  `created_at` TEXT NULL DEFAULT (datetime('now','localtime')),
  `smtp_senha` TEXT DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS `vendedores_nome` ON `vendedores` (`nome`);
