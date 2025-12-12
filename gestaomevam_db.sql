-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1:3308
-- Tempo de geração: 21/11/2025 às 15:24
-- Versão do servidor: 10.4.32-MariaDB
-- Versão do PHP: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Banco de dados: `gestaomevam_db`
--

-- --------------------------------------------------------

--
-- Estrutura para tabela `active_sessions`
--

CREATE TABLE `active_sessions` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `user_id` bigint(20) UNSIGNED NOT NULL,
  `token` varchar(255) NOT NULL,
  `ip_address` varchar(45) DEFAULT NULL,
  `user_agent` text DEFAULT NULL,
  `last_activity` timestamp NULL DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `activity_logs`
--

CREATE TABLE `activity_logs` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `user_id` bigint(20) UNSIGNED DEFAULT NULL,
  `action` varchar(100) NOT NULL,
  `module` varchar(50) NOT NULL,
  `description` text DEFAULT NULL,
  `ip_address` varchar(45) DEFAULT NULL,
  `user_agent` text DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `backups`
--

CREATE TABLE `backups` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `filename` varchar(255) NOT NULL,
  `path` varchar(500) NOT NULL,
  `size` bigint(20) NOT NULL,
  `created_by` bigint(20) UNSIGNED DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `cache`
--

CREATE TABLE `cache` (
  `key` varchar(255) NOT NULL,
  `value` mediumtext NOT NULL,
  `expiration` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `cache_locks`
--

CREATE TABLE `cache_locks` (
  `key` varchar(255) NOT NULL,
  `owner` varchar(255) NOT NULL,
  `expiration` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `configuracoes_igreja`
--

CREATE TABLE `configuracoes_igreja` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `nome_igreja` varchar(200) NOT NULL,
  `cnpj` varchar(18) DEFAULT NULL,
  `telefone` varchar(20) DEFAULT NULL,
  `email` varchar(120) DEFAULT NULL,
  `endereco` varchar(255) DEFAULT NULL,
  `cidade` varchar(100) DEFAULT NULL,
  `uf` char(2) DEFAULT NULL,
  `cep` varchar(10) DEFAULT NULL,
  `logo` text DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Despejando dados para a tabela `configuracoes_igreja`
--

INSERT INTO `configuracoes_igreja` (`id`, `nome_igreja`, `cnpj`, `telefone`, `email`, `endereco`, `cidade`, `uf`, `cep`, `logo`, `created_at`, `updated_at`) VALUES
(1, 'MEVAM Brasília', NULL, '(61) 99999-9999', 'contato@mevambrasilia.com', NULL, 'Brasília', 'DF', NULL, NULL, '2025-10-17 14:55:55', '2025-10-17 14:55:55');

-- --------------------------------------------------------

--
-- Estrutura para tabela `contas_bancarias`
--

CREATE TABLE `contas_bancarias` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `nome` varchar(100) NOT NULL,
  `tipo` enum('Conta Corrente','Conta Poupança','Caixa','Carteira Digital') NOT NULL,
  `banco` varchar(100) DEFAULT NULL,
  `agencia` varchar(20) DEFAULT NULL,
  `conta` varchar(30) DEFAULT NULL,
  `saldo_inicial` decimal(12,2) DEFAULT 0.00,
  `saldo_atual` decimal(12,2) DEFAULT 0.00,
  `ativa` tinyint(1) DEFAULT 1,
  `observacoes` text DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Despejando dados para a tabela `contas_bancarias`
--

INSERT INTO `contas_bancarias` (`id`, `nome`, `tipo`, `banco`, `agencia`, `conta`, `saldo_inicial`, `saldo_atual`, `ativa`, `observacoes`, `created_at`, `updated_at`) VALUES
(1, 'Caixa Principal', 'Caixa', NULL, NULL, NULL, 0.00, 0.00, 1, NULL, '2025-10-17 14:55:55', '2025-10-17 14:55:55');

-- --------------------------------------------------------

--
-- Estrutura para tabela `contas_financeiras`
--

CREATE TABLE `contas_financeiras` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `nome_conta` varchar(100) NOT NULL,
  `descricao` text DEFAULT NULL,
  `tipo_conta` enum('Receita','Despesa') DEFAULT 'Receita',
  `ativa` tinyint(1) DEFAULT 1,
  `saldo_atual` decimal(12,2) DEFAULT 0.00,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `eventos`
--

CREATE TABLE `eventos` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `titulo` varchar(150) NOT NULL,
  `descricao` text DEFAULT NULL,
  `categoria` varchar(100) DEFAULT NULL,
  `data_inicio` datetime NOT NULL,
  `data_fim` datetime DEFAULT NULL,
  `local` varchar(150) DEFAULT NULL,
  `endereco_completo` varchar(255) DEFAULT NULL,
  `capacidade_maxima` int(11) DEFAULT NULL,
  `inscricoes_abertas` tinyint(1) DEFAULT 1,
  `valor_inscricao` decimal(10,2) DEFAULT 0.00,
  `requer_inscricao` tinyint(1) DEFAULT 0,
  `publico_alvo` enum('Todos','Membros','Líderes','Ministério') DEFAULT 'Todos',
  `pagina_publica_ativa` tinyint(1) DEFAULT 0,
  `slug` varchar(200) DEFAULT NULL,
  `imagem_capa` text DEFAULT NULL,
  `criado_por` bigint(20) UNSIGNED DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `failed_jobs`
--

CREATE TABLE `failed_jobs` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `uuid` varchar(255) NOT NULL,
  `connection` text NOT NULL,
  `queue` text NOT NULL,
  `payload` longtext NOT NULL,
  `exception` longtext NOT NULL,
  `failed_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `inscricoes_eventos`
--

CREATE TABLE `inscricoes_eventos` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `evento_id` bigint(20) UNSIGNED NOT NULL,
  `membro_id` bigint(20) UNSIGNED DEFAULT NULL,
  `nome_completo` varchar(150) DEFAULT NULL,
  `email` varchar(120) DEFAULT NULL,
  `telefone` varchar(20) DEFAULT NULL,
  `data_inscricao` timestamp NOT NULL DEFAULT current_timestamp(),
  `checkin` tinyint(1) DEFAULT 0,
  `data_checkin` timestamp NULL DEFAULT NULL,
  `status_inscricao` enum('Confirmada','Cancelada','Lista de espera') DEFAULT 'Confirmada',
  `observacoes` text DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `jobs`
--

CREATE TABLE `jobs` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `queue` varchar(255) NOT NULL,
  `payload` longtext NOT NULL,
  `attempts` tinyint(3) UNSIGNED NOT NULL,
  `reserved_at` int(10) UNSIGNED DEFAULT NULL,
  `available_at` int(10) UNSIGNED NOT NULL,
  `created_at` int(10) UNSIGNED NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `job_batches`
--

CREATE TABLE `job_batches` (
  `id` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `total_jobs` int(11) NOT NULL,
  `pending_jobs` int(11) NOT NULL,
  `failed_jobs` int(11) NOT NULL,
  `failed_job_ids` longtext NOT NULL,
  `options` mediumtext DEFAULT NULL,
  `cancelled_at` int(11) DEFAULT NULL,
  `created_at` int(11) NOT NULL,
  `finished_at` int(11) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `lancamentos_dizimos`
--

CREATE TABLE `lancamentos_dizimos` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `membro_id` bigint(20) UNSIGNED NOT NULL,
  `valor` decimal(10,2) NOT NULL,
  `data_lancamento` date NOT NULL,
  `forma_pagamento` enum('Dinheiro','PIX','Transferência','Cartão','Cheque') DEFAULT 'Dinheiro',
  `observacoes` text DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `membros`
--

CREATE TABLE `membros` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `nome_completo` varchar(150) NOT NULL,
  `data_nascimento` date DEFAULT NULL,
  `cpf` varchar(14) DEFAULT NULL,
  `rg` varchar(20) DEFAULT NULL,
  `filiacao_pai` varchar(150) DEFAULT NULL,
  `filiacao_mae` varchar(150) DEFAULT NULL,
  `nacionalidade` varchar(50) DEFAULT NULL,
  `naturalidade` varchar(50) DEFAULT NULL,
  `telefone` varchar(20) DEFAULT NULL,
  `whatsapp` varchar(20) DEFAULT NULL,
  `email` varchar(120) DEFAULT NULL,
  `endereco` varchar(255) DEFAULT NULL,
  `cidade` varchar(100) DEFAULT NULL,
  `uf` char(2) DEFAULT NULL,
  `cep` varchar(10) DEFAULT NULL,
  `estado_civil` enum('Solteiro','Casado','Divorciado','Viúvo') DEFAULT 'Solteiro',
  `status_eclesiastico` enum('Ativo','Inativo','Visitante','Em Treinamento','Membro em Potencial') DEFAULT 'Ativo',
  `cargo_eclesiastico` enum('Membro','Diácono','Diaconisa','Evangelista','Missionário','Missionária','Presbítero','Pastor','Pastora','Apóstolo') NOT NULL DEFAULT 'Membro',
  `data_conversao` date DEFAULT NULL,
  `data_batismo` date DEFAULT NULL,
  `data_entrada` date DEFAULT NULL,
  `foto_perfil` longtext DEFAULT NULL,
  `profissao` varchar(100) DEFAULT NULL,
  `escolaridade` enum('Fundamental','Médio','Superior','Pós-graduação') DEFAULT NULL,
  `aceita_comunicacoes` tinyint(1) DEFAULT 1,
  `observacoes` text DEFAULT NULL,
  `criado_por` bigint(20) UNSIGNED DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `migrations`
--

CREATE TABLE `migrations` (
  `id` int(10) UNSIGNED NOT NULL,
  `migration` varchar(255) NOT NULL,
  `batch` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `password_reset_tokens`
--

CREATE TABLE `password_reset_tokens` (
  `email` varchar(255) NOT NULL,
  `token` varchar(255) NOT NULL,
  `created_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `permissions`
--

CREATE TABLE `permissions` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `name` varchar(100) NOT NULL,
  `slug` varchar(100) NOT NULL,
  `module` varchar(50) NOT NULL,
  `description` text DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Despejando dados para a tabela `permissions`
--

INSERT INTO `permissions` (`id`, `name`, `slug`, `module`, `description`, `created_at`, `updated_at`) VALUES
(1, 'Visualizar Membros', 'membros.view', 'Membros', 'Ver lista de membros', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(2, 'Criar Membros', 'membros.create', 'Membros', 'Cadastrar novos membros', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(3, 'Editar Membros', 'membros.edit', 'Membros', 'Editar dados dos membros', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(4, 'Excluir Membros', 'membros.delete', 'Membros', 'Remover membros', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(5, 'Exportar Membros', 'membros.export', 'Membros', 'Exportar lista de membros', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(6, 'Visualizar Eventos', 'eventos.view', 'Eventos', 'Ver lista de eventos', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(7, 'Criar Eventos', 'eventos.create', 'Eventos', 'Cadastrar novos eventos', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(8, 'Editar Eventos', 'eventos.edit', 'Eventos', 'Editar eventos', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(9, 'Excluir Eventos', 'eventos.delete', 'Eventos', 'Remover eventos', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(10, 'Visualizar Entradas', 'financeiro.entradas.view', 'Financeiro', 'Ver lançamentos de entrada', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(11, 'Criar Entradas', 'financeiro.entradas.create', 'Financeiro', 'Lançar novas entradas', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(12, 'Editar Entradas', 'financeiro.entradas.edit', 'Financeiro', 'Editar lançamentos de entrada', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(13, 'Excluir Entradas', 'financeiro.entradas.delete', 'Financeiro', 'Remover lançamentos de entrada', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(14, 'Visualizar Saídas', 'financeiro.saidas.view', 'Financeiro', 'Ver lançamentos de saída', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(15, 'Criar Saídas', 'financeiro.saidas.create', 'Financeiro', 'Lançar novas saídas', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(16, 'Editar Saídas', 'financeiro.saidas.edit', 'Financeiro', 'Editar lançamentos de saída', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(17, 'Excluir Saídas', 'financeiro.saidas.delete', 'Financeiro', 'Remover lançamentos de saída', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(18, 'Visualizar Relatórios', 'financeiro.relatorios.view', 'Financeiro', 'Ver relatórios financeiros', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(19, 'Exportar Relatórios', 'financeiro.relatorios.export', 'Financeiro', 'Exportar relatórios', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(20, 'Visualizar Configurações', 'configuracoes.view', 'Configurações', 'Ver configurações da igreja', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(21, 'Editar Configurações', 'configuracoes.edit', 'Configurações', 'Alterar configurações da igreja', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(22, 'Visualizar Usuários', 'usuarios.view', 'Usuários', 'Ver lista de usuários', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(23, 'Criar Usuários', 'usuarios.create', 'Usuários', 'Cadastrar novos usuários', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(24, 'Editar Usuários', 'usuarios.edit', 'Usuários', 'Editar dados dos usuários', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(25, 'Excluir Usuários', 'usuarios.delete', 'Usuários', 'Remover usuários', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(26, 'Gerenciar Perfis', 'perfis.manage', 'Usuários', 'Criar e editar perfis de acesso', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(27, 'Gerenciar Permissões', 'permissoes.manage', 'Usuários', 'Atribuir permissões aos perfis', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(28, 'Visualizar Logs', 'logs.view', 'Auditoria', 'Ver logs de auditoria do sistema', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(29, 'Visualizar Backups', 'backups.view', 'Sistema', 'Ver backups do sistema', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(30, 'Criar Backups', 'backups.create', 'Sistema', 'Criar novos backups', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(31, 'Restaurar Backups', 'backups.restore', 'Sistema', 'Restaurar backups', '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(32, 'Excluir Backups', 'backups.delete', 'Sistema', 'Remover backups', '2025-10-17 14:55:55', '2025-10-17 14:55:55');

-- --------------------------------------------------------

--
-- Estrutura para tabela `personal_access_tokens`
--

CREATE TABLE `personal_access_tokens` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `tokenable_type` varchar(255) NOT NULL,
  `tokenable_id` bigint(20) UNSIGNED NOT NULL,
  `name` varchar(255) NOT NULL,
  `token` varchar(64) NOT NULL,
  `abilities` text DEFAULT NULL,
  `last_used_at` timestamp NULL DEFAULT NULL,
  `expires_at` timestamp NULL DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `registros_financeiros`
--

CREATE TABLE `registros_financeiros` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `numero_recibo` varchar(50) DEFAULT NULL,
  `tipo` enum('Entrada','Saida','Dizimo','Oferta','Doação','Despesa') NOT NULL,
  `categoria` varchar(100) DEFAULT NULL,
  `status` enum('Confirmado','Pendente','Cancelado','Em Análise','Pago','Vencido','Agendado','Parcial') DEFAULT 'Pendente',
  `cancelado` tinyint(1) DEFAULT 0,
  `motivo_cancelamento` text DEFAULT NULL,
  `data_cancelamento` timestamp NULL DEFAULT NULL,
  `subtipo` varchar(50) DEFAULT NULL COMMENT 'Ex: Missões, Construção, etc',
  `categoria_dizimo` enum('Integral','Parcial','Primeira Fruta','Outro') DEFAULT NULL,
  `centro_custo` varchar(100) DEFAULT NULL,
  `valor` decimal(10,2) NOT NULL,
  `data_registro` date DEFAULT NULL,
  `data_competencia` date DEFAULT NULL,
  `data_vencimento` date DEFAULT NULL,
  `membro_id` bigint(20) UNSIGNED DEFAULT NULL,
  `conta_bancaria_id` bigint(20) UNSIGNED DEFAULT NULL,
  `conta_financeira_id` bigint(20) UNSIGNED DEFAULT NULL,
  `forma_pagamento` enum('Dinheiro','PIX','Cartão Débito','Cartão Crédito','Transferência','Boleto','Cheque') DEFAULT 'Dinheiro',
  `referencia_externa` varchar(100) DEFAULT NULL,
  `observacoes` text DEFAULT NULL,
  `recorrente` tinyint(1) NOT NULL DEFAULT 0,
  `frequencia_recorrencia` varchar(20) DEFAULT NULL COMMENT 'Ex: mensal, semanal, anual',
  `comprovante` varchar(255) DEFAULT NULL,
  `comprovante_enviado` tinyint(1) DEFAULT 0,
  `comprovante_enviado_em` datetime DEFAULT NULL,
  `agradecimento_enviado` tinyint(1) DEFAULT 0,
  `agradecimento_tipo` enum('email','sms','whatsapp') DEFAULT NULL,
  `agradecimento_enviado_em` datetime DEFAULT NULL,
  `registrado_por` bigint(20) UNSIGNED DEFAULT NULL,
  `aprovado_por` bigint(20) UNSIGNED DEFAULT NULL,
  `data_aprovacao` timestamp NULL DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `roles`
--

CREATE TABLE `roles` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `name` varchar(100) NOT NULL,
  `slug` varchar(100) NOT NULL,
  `description` text DEFAULT NULL,
  `is_system` tinyint(1) NOT NULL DEFAULT 0,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Despejando dados para a tabela `roles`
--

INSERT INTO `roles` (`id`, `name`, `slug`, `description`, `is_system`, `created_at`, `updated_at`) VALUES
(1, 'Administrador', 'admin', 'Acesso total ao sistema', 1, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(2, 'Tesoureiro', 'tesoureiro', 'Gestão financeira completa', 1, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(3, 'Secretaria', 'secretaria', 'Gestão administrativa (membros e eventos)', 1, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(4, 'Líder de Evento', 'lider-evento', 'Gestão de eventos específicos', 1, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(5, 'Contador/Consultor', 'contador', 'Acesso somente leitura para auditoria', 1, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(6, 'Usuário Básico', 'usuario-basico', 'Acesso mínimo ao sistema', 1, '2025-10-17 14:55:55', '2025-10-17 14:55:55');

-- --------------------------------------------------------

--
-- Estrutura para tabela `role_permission`
--

CREATE TABLE `role_permission` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `role_id` bigint(20) UNSIGNED NOT NULL,
  `permission_id` bigint(20) UNSIGNED NOT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Despejando dados para a tabela `role_permission`
--

INSERT INTO `role_permission` (`id`, `role_id`, `permission_id`, `created_at`, `updated_at`) VALUES
(1, 1, 30, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(2, 1, 32, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(3, 1, 31, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(4, 1, 29, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(5, 1, 21, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(6, 1, 20, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(7, 1, 7, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(8, 1, 9, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(9, 1, 8, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(10, 1, 6, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(11, 1, 11, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(12, 1, 13, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(13, 1, 12, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(14, 1, 10, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(15, 1, 19, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(16, 1, 18, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(17, 1, 15, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(18, 1, 17, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(19, 1, 16, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(20, 1, 14, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(21, 1, 28, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(22, 1, 2, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(23, 1, 4, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(24, 1, 3, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(25, 1, 5, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(26, 1, 1, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(27, 1, 26, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(28, 1, 27, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(29, 1, 23, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(30, 1, 25, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(31, 1, 24, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(32, 1, 22, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(64, 2, 20, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(65, 2, 6, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(66, 2, 11, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(67, 2, 13, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(68, 2, 12, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(69, 2, 10, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(70, 2, 19, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(71, 2, 18, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(72, 2, 15, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(73, 2, 17, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(74, 2, 16, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(75, 2, 14, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(76, 2, 1, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(79, 3, 20, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(80, 3, 7, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(81, 3, 9, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(82, 3, 8, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(83, 3, 6, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(84, 3, 2, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(85, 3, 4, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(86, 3, 3, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(87, 3, 5, '2025-10-17 14:55:55', '2025-10-17 14:55:55'),
(88, 3, 1, '2025-10-17 14:55:55', '2025-10-17 14:55:55');

-- --------------------------------------------------------

--
-- Estrutura para tabela `sessions`
--

CREATE TABLE `sessions` (
  `id` varchar(255) NOT NULL,
  `user_id` bigint(20) UNSIGNED DEFAULT NULL,
  `ip_address` varchar(45) DEFAULT NULL,
  `user_agent` text DEFAULT NULL,
  `payload` longtext NOT NULL,
  `last_activity` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `system_settings`
--

CREATE TABLE `system_settings` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `key` varchar(100) NOT NULL,
  `value` text DEFAULT NULL,
  `type` varchar(50) DEFAULT 'string',
  `group` varchar(50) DEFAULT 'general',
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `users`
--

CREATE TABLE `users` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `name` varchar(255) NOT NULL,
  `email` varchar(255) NOT NULL,
  `email_verified_at` timestamp NULL DEFAULT NULL,
  `password` varchar(255) NOT NULL,
  `role_id` bigint(20) UNSIGNED DEFAULT NULL,
  `status` enum('Ativo','Inativo','Bloqueado') DEFAULT 'Ativo',
  `ultimo_acesso` timestamp NULL DEFAULT NULL,
  `ultimo_ip` varchar(45) DEFAULT NULL,
  `foto_perfil` text DEFAULT NULL,
  `nome_completo` varchar(255) DEFAULT NULL,
  `telefone` varchar(20) DEFAULT NULL,
  `cargo` varchar(100) DEFAULT NULL,
  `departamento` varchar(100) DEFAULT NULL,
  `data_admissao` date DEFAULT NULL,
  `remember_token` varchar(100) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Despejando dados para a tabela `users`
--

INSERT INTO `users` (`id`, `name`, `email`, `email_verified_at`, `password`, `role_id`, `status`, `ultimo_acesso`, `ultimo_ip`, `foto_perfil`, `nome_completo`, `telefone`, `cargo`, `departamento`, `data_admissao`, `remember_token`, `created_at`, `updated_at`) VALUES
(1, 'Administrador', 'admin@mevambrasilia.com', NULL, '123456', 1, 'Ativo', NULL, NULL, NULL, 'Administrador do Sistema', NULL, NULL, NULL, NULL, NULL, '2025-10-17 14:55:55', '2025-10-17 14:55:55');

-- --------------------------------------------------------

--
-- Estrutura para tabela `vinculos_familiares`
--

CREATE TABLE `vinculos_familiares` (
  `id` bigint(20) UNSIGNED NOT NULL,
  `membro_principal_id` bigint(20) UNSIGNED NOT NULL,
  `membro_relacionado_id` bigint(20) UNSIGNED NOT NULL,
  `tipo_vinculo` enum('Cônjuge','Filho','Filha','Pai','Mãe','Irmão','Irmã','Avô','Avó','Neto','Neta') NOT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Índices para tabelas despejadas
--

--
-- Índices de tabela `active_sessions`
--
ALTER TABLE `active_sessions`
  ADD PRIMARY KEY (`id`),
  ADD KEY `active_sessions_user_id_index` (`user_id`),
  ADD KEY `active_sessions_token_index` (`token`);

--
-- Índices de tabela `activity_logs`
--
ALTER TABLE `activity_logs`
  ADD PRIMARY KEY (`id`),
  ADD KEY `activity_logs_user_id_index` (`user_id`),
  ADD KEY `activity_logs_module_index` (`module`);

--
-- Índices de tabela `backups`
--
ALTER TABLE `backups`
  ADD PRIMARY KEY (`id`),
  ADD KEY `backups_created_by_index` (`created_by`);

--
-- Índices de tabela `cache`
--
ALTER TABLE `cache`
  ADD PRIMARY KEY (`key`);

--
-- Índices de tabela `cache_locks`
--
ALTER TABLE `cache_locks`
  ADD PRIMARY KEY (`key`);

--
-- Índices de tabela `configuracoes_igreja`
--
ALTER TABLE `configuracoes_igreja`
  ADD PRIMARY KEY (`id`);

--
-- Índices de tabela `contas_bancarias`
--
ALTER TABLE `contas_bancarias`
  ADD PRIMARY KEY (`id`),
  ADD KEY `contas_bancarias_tipo_index` (`tipo`),
  ADD KEY `contas_bancarias_ativa_index` (`ativa`);

--
-- Índices de tabela `contas_financeiras`
--
ALTER TABLE `contas_financeiras`
  ADD PRIMARY KEY (`id`);

--
-- Índices de tabela `eventos`
--
ALTER TABLE `eventos`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `eventos_slug_unique` (`slug`),
  ADD KEY `eventos_criado_por_index` (`criado_por`);

--
-- Índices de tabela `failed_jobs`
--
ALTER TABLE `failed_jobs`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `failed_jobs_uuid_unique` (`uuid`);

--
-- Índices de tabela `inscricoes_eventos`
--
ALTER TABLE `inscricoes_eventos`
  ADD PRIMARY KEY (`id`),
  ADD KEY `inscricoes_eventos_evento_id_index` (`evento_id`),
  ADD KEY `inscricoes_eventos_membro_id_index` (`membro_id`);

--
-- Índices de tabela `jobs`
--
ALTER TABLE `jobs`
  ADD PRIMARY KEY (`id`),
  ADD KEY `jobs_queue_index` (`queue`);

--
-- Índices de tabela `job_batches`
--
ALTER TABLE `job_batches`
  ADD PRIMARY KEY (`id`);

--
-- Índices de tabela `lancamentos_dizimos`
--
ALTER TABLE `lancamentos_dizimos`
  ADD PRIMARY KEY (`id`),
  ADD KEY `lancamentos_dizimos_membro_id_index` (`membro_id`);

--
-- Índices de tabela `membros`
--
ALTER TABLE `membros`
  ADD PRIMARY KEY (`id`),
  ADD KEY `membros_criado_por_index` (`criado_por`);

--
-- Índices de tabela `migrations`
--
ALTER TABLE `migrations`
  ADD PRIMARY KEY (`id`);

--
-- Índices de tabela `password_reset_tokens`
--
ALTER TABLE `password_reset_tokens`
  ADD PRIMARY KEY (`email`);

--
-- Índices de tabela `permissions`
--
ALTER TABLE `permissions`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `permissions_slug_unique` (`slug`),
  ADD KEY `permissions_module_slug_index` (`module`,`slug`);

--
-- Índices de tabela `personal_access_tokens`
--
ALTER TABLE `personal_access_tokens`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `personal_access_tokens_token_unique` (`token`),
  ADD KEY `personal_access_tokens_tokenable_type_tokenable_id_index` (`tokenable_type`,`tokenable_id`);

--
-- Índices de tabela `registros_financeiros`
--
ALTER TABLE `registros_financeiros`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `registros_financeiros_numero_recibo_unique` (`numero_recibo`),
  ADD KEY `registros_financeiros_membro_id_index` (`membro_id`),
  ADD KEY `registros_financeiros_conta_bancaria_id_index` (`conta_bancaria_id`),
  ADD KEY `registros_financeiros_conta_financeira_id_index` (`conta_financeira_id`),
  ADD KEY `registros_financeiros_status_index` (`status`),
  ADD KEY `registros_financeiros_data_competencia_index` (`data_competencia`),
  ADD KEY `registros_financeiros_centro_custo_index` (`centro_custo`),
  ADD KEY `registros_financeiros_aprovado_por_index` (`aprovado_por`),
  ADD KEY `registros_financeiros_cancelado_index` (`cancelado`),
  ADD KEY `registros_financeiros_data_vencimento_index` (`data_vencimento`);

--
-- Índices de tabela `roles`
--
ALTER TABLE `roles`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `roles_name_unique` (`name`),
  ADD UNIQUE KEY `roles_slug_unique` (`slug`);

--
-- Índices de tabela `role_permission`
--
ALTER TABLE `role_permission`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `role_permission_role_id_permission_id_unique` (`role_id`,`permission_id`),
  ADD KEY `role_permission_role_id_index` (`role_id`),
  ADD KEY `role_permission_permission_id_index` (`permission_id`);

--
-- Índices de tabela `sessions`
--
ALTER TABLE `sessions`
  ADD PRIMARY KEY (`id`),
  ADD KEY `sessions_user_id_index` (`user_id`),
  ADD KEY `sessions_last_activity_index` (`last_activity`);

--
-- Índices de tabela `system_settings`
--
ALTER TABLE `system_settings`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `system_settings_key_unique` (`key`);

--
-- Índices de tabela `users`
--
ALTER TABLE `users`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `users_email_unique` (`email`),
  ADD KEY `users_role_id_index` (`role_id`);

--
-- Índices de tabela `vinculos_familiares`
--
ALTER TABLE `vinculos_familiares`
  ADD PRIMARY KEY (`id`),
  ADD KEY `vinculos_familiares_membro_principal_id_index` (`membro_principal_id`),
  ADD KEY `vinculos_familiares_membro_relacionado_id_index` (`membro_relacionado_id`);

--
-- AUTO_INCREMENT para tabelas despejadas
--

--
-- AUTO_INCREMENT de tabela `active_sessions`
--
ALTER TABLE `active_sessions`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `activity_logs`
--
ALTER TABLE `activity_logs`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `backups`
--
ALTER TABLE `backups`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `configuracoes_igreja`
--
ALTER TABLE `configuracoes_igreja`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT de tabela `contas_bancarias`
--
ALTER TABLE `contas_bancarias`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT de tabela `contas_financeiras`
--
ALTER TABLE `contas_financeiras`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `eventos`
--
ALTER TABLE `eventos`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `failed_jobs`
--
ALTER TABLE `failed_jobs`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `inscricoes_eventos`
--
ALTER TABLE `inscricoes_eventos`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `jobs`
--
ALTER TABLE `jobs`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `lancamentos_dizimos`
--
ALTER TABLE `lancamentos_dizimos`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `membros`
--
ALTER TABLE `membros`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `migrations`
--
ALTER TABLE `migrations`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `permissions`
--
ALTER TABLE `permissions`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=33;

--
-- AUTO_INCREMENT de tabela `personal_access_tokens`
--
ALTER TABLE `personal_access_tokens`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `registros_financeiros`
--
ALTER TABLE `registros_financeiros`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `roles`
--
ALTER TABLE `roles`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=7;

--
-- AUTO_INCREMENT de tabela `role_permission`
--
ALTER TABLE `role_permission`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=89;

--
-- AUTO_INCREMENT de tabela `system_settings`
--
ALTER TABLE `system_settings`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de tabela `users`
--
ALTER TABLE `users`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT de tabela `vinculos_familiares`
--
ALTER TABLE `vinculos_familiares`
  MODIFY `id` bigint(20) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- Restrições para tabelas despejadas
--

--
-- Restrições para tabelas `inscricoes_eventos`
--
ALTER TABLE `inscricoes_eventos`
  ADD CONSTRAINT `inscricoes_eventos_evento_foreign` FOREIGN KEY (`evento_id`) REFERENCES `eventos` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `inscricoes_eventos_membro_foreign` FOREIGN KEY (`membro_id`) REFERENCES `membros` (`id`) ON DELETE SET NULL;

--
-- Restrições para tabelas `lancamentos_dizimos`
--
ALTER TABLE `lancamentos_dizimos`
  ADD CONSTRAINT `lancamentos_dizimos_membro_foreign` FOREIGN KEY (`membro_id`) REFERENCES `membros` (`id`) ON DELETE CASCADE;

--
-- Restrições para tabelas `registros_financeiros`
--
ALTER TABLE `registros_financeiros`
  ADD CONSTRAINT `registros_financeiros_conta_bancaria_foreign` FOREIGN KEY (`conta_bancaria_id`) REFERENCES `contas_bancarias` (`id`) ON DELETE SET NULL,
  ADD CONSTRAINT `registros_financeiros_conta_financeira_foreign` FOREIGN KEY (`conta_financeira_id`) REFERENCES `contas_financeiras` (`id`) ON DELETE SET NULL,
  ADD CONSTRAINT `registros_financeiros_membro_foreign` FOREIGN KEY (`membro_id`) REFERENCES `membros` (`id`) ON DELETE SET NULL;

--
-- Restrições para tabelas `role_permission`
--
ALTER TABLE `role_permission`
  ADD CONSTRAINT `role_permission_permission_id_foreign` FOREIGN KEY (`permission_id`) REFERENCES `permissions` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `role_permission_role_id_foreign` FOREIGN KEY (`role_id`) REFERENCES `roles` (`id`) ON DELETE CASCADE;

--
-- Restrições para tabelas `vinculos_familiares`
--
ALTER TABLE `vinculos_familiares`
  ADD CONSTRAINT `vinculos_familiares_principal_foreign` FOREIGN KEY (`membro_principal_id`) REFERENCES `membros` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `vinculos_familiares_relacionado_foreign` FOREIGN KEY (`membro_relacionado_id`) REFERENCES `membros` (`id`) ON DELETE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
