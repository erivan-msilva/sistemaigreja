from extensions import db
from datetime import datetime

class Configuracao(db.Model):
    """Configurações gerais do sistema"""
    __tablename__ = 'configuracoes'
    
    id = db.Column(db.Integer, primary_key=True)
    chave = db.Column(db.String(100), unique=True, nullable=False)
    valor = db.Column(db.Text)
    tipo = db.Column(db.Enum('texto', 'numero', 'booleano', 'json', 'data', 'email', 'url', 'cor'), default='texto')
    categoria = db.Column(db.String(50))  # 'geral', 'financeiro', 'notificacoes', 'aparencia'
    descricao = db.Column(db.Text)
    editavel = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @staticmethod
    def obter(chave, padrao=None):
        """Obtém o valor de uma configuração"""
        config = Configuracao.query.filter_by(chave=chave).first()
        if config:
            # Converter conforme o tipo
            if config.tipo == 'numero':
                try:
                    return float(config.valor)
                except:
                    return padrao
            elif config.tipo == 'booleano':
                return config.valor.lower() in ('true', '1', 'sim', 'yes')
            elif config.tipo == 'json':
                import json
                try:
                    return json.loads(config.valor)
                except:
                    return padrao
            return config.valor
        return padrao
    
    @staticmethod
    def definir(chave, valor, tipo='texto', categoria='geral', descricao=''):
        """Define ou atualiza uma configuração"""
        config = Configuracao.query.filter_by(chave=chave).first()
        
        # Converter valor para string
        if tipo == 'booleano':
            valor_str = 'true' if valor else 'false'
        elif tipo == 'json':
            import json
            valor_str = json.dumps(valor)
        else:
            valor_str = str(valor)
        
        if config:
            config.valor = valor_str
            config.updated_at = datetime.utcnow()
        else:
            config = Configuracao(
                chave=chave,
                valor=valor_str,
                tipo=tipo,
                categoria=categoria,
                descricao=descricao
            )
            db.session.add(config)
        
        db.session.commit()
        return config


class DepartamentoFinanceiro(db.Model):
    """Departamentos/Ministérios para controle orçamentário"""
    __tablename__ = 'departamentos_financeiros'
    
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False, unique=True)
    descricao = db.Column(db.Text)
    responsavel_nome = db.Column(db.String(200))
    responsavel_telefone = db.Column(db.String(20))
    responsavel_email = db.Column(db.String(100))
    cor_identificacao = db.Column(db.String(7), default='#007bff')  # Cor hexadecimal
    ativo = db.Column(db.Boolean, default=True)
    ordem = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class CategoriaFinanceira(db.Model):
    """Categorias personalizadas para classificação financeira"""
    __tablename__ = 'categorias_financeiras'
    
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    tipo = db.Column(db.Enum('Entrada', 'Saida'), nullable=False)
    descricao = db.Column(db.Text)
    icone = db.Column(db.String(50), default='bi-circle')
    cor = db.Column(db.String(7), default='#6c757d')
    ativo = db.Column(db.Boolean, default=True)
    ordem = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class MetodosPagamento(db.Model):
    """Métodos de pagamento personalizados"""
    __tablename__ = 'metodos_pagamento'
    
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False, unique=True)
    descricao = db.Column(db.Text)
    icone = db.Column(db.String(50), default='bi-credit-card')
    ativo = db.Column(db.Boolean, default=True)
    taxa_percentual = db.Column(db.Numeric(5, 2), default=0.00)  # Taxa em %
    taxa_fixa = db.Column(db.Numeric(10, 2), default=0.00)  # Taxa fixa em R$
    ordem = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class ConfiguracaoMercadoPago(db.Model):
    """Configurações do Mercado Pago"""
    __tablename__ = 'configuracao_mercado_pago'
    
    id = db.Column(db.Integer, primary_key=True)
    access_token = db.Column(db.String(500), nullable=False)  # Access Token
    public_key = db.Column(db.String(500), nullable=False)  # Public Key
    ambiente = db.Column(db.String(20), default='producao')  # producao ou sandbox
    ativo = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @staticmethod
    def get_config():
        """Retorna a configuração ativa"""
        return ConfiguracaoMercadoPago.query.filter_by(ativo=True).first()
