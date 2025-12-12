u"""
Script para criar a tabela de previsão de gastos no banco de dados
"""
import os
import sys

# Adicionar diretório raiz ao path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from app import create_app
from extensions import db

app = create_app()

with app.app_context():
    # Criar tabela de previsão de gastos (sem FK para evitar problemas)
    db.session.execute(db.text('''
        CREATE TABLE IF NOT EXISTS previsao_gastos (
            id INT AUTO_INCREMENT PRIMARY KEY,
            descricao VARCHAR(200) NOT NULL,
            categoria VARCHAR(100),
            valor_previsto DECIMAL(12, 2) NOT NULL,
            valor_realizado DECIMAL(12, 2) DEFAULT 0.00,
            mes INT NOT NULL,
            ano INT NOT NULL,
            data_vencimento DATE,
            recorrente BOOLEAN DEFAULT TRUE,
            status ENUM('Previsto', 'Pago', 'Atrasado', 'Cancelado') DEFAULT 'Previsto',
            observacoes TEXT,
            created_by INT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            
            INDEX idx_mes_ano (mes, ano),
            INDEX idx_status (status),
            INDEX idx_categoria (categoria)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    '''))
    db.session.commit()
    print("✓ Tabela 'previsao_gastos' criada com sucesso!")
