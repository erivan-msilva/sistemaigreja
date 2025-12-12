"""
Script para adicionar colunas de recuperação de senha na tabela users
"""
import mysql.connector
import os
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

def adicionar_colunas_recuperacao():
"""
Script para adicionar colunas de recuperação de senha na tabela users
"""
import pymysql
import os
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

def adicionar_colunas_recuperacao():
    try:
        # Conectar diretamente ao MySQL
        config = {
            'host': os.getenv('DATABASE_HOST', '127.0.0.1'),
            'port': int(os.getenv('DATABASE_PORT', '3306')),
            'user': os.getenv('DATABASE_USER', 'root'),
            'password': os.getenv('DATABASE_PASSWORD', ''),
            'database': os.getenv('DATABASE_NAME', 'gestaomevam_db'),
            'charset': 'utf8mb4'
        }
        
        conn = pymysql.connect(**config)
        cursor = conn.cursor()
        
        print("Conectado ao banco de dados...")
        
        # Verificar se as colunas já existem
        cursor.execute("SHOW COLUMNS FROM users LIKE 'reset_token'")
        if cursor.fetchone():
            print("Colunas de recuperação já existem!")
            return
        
        # Adicionar colunas
        sql_commands = [
            "ALTER TABLE users ADD COLUMN reset_token VARCHAR(100) NULL",
            "ALTER TABLE users ADD COLUMN reset_token_expires DATETIME NULL"
        ]
        
        for sql in sql_commands:
            print(f"Executando: {sql}")
            cursor.execute(sql)
        
        conn.commit()
        print("✓ Colunas adicionadas com sucesso!")
        
    except pymysql.Error as e:
        print(f"Erro MySQL: {e}")
    except Exception as e:
        print(f"Erro: {e}")
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    adicionar_colunas_recuperacao()