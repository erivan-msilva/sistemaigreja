-- Script SQL para adicionar funcionalidade de recuperação de senha
-- Execute este script no seu banco de dados MySQL

USE gestaomevam_db;

-- Adicionar colunas para recuperação de senha na tabela users
ALTER TABLE users 
ADD COLUMN reset_token VARCHAR(100) NULL,
ADD COLUMN reset_token_expires DATETIME NULL;

-- Criar índice para melhorar performance das consultas de token
CREATE INDEX idx_users_reset_token ON users(reset_token);

-- Verificar se as colunas foram criadas
DESCRIBE users;