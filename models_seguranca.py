from extensions import db
from datetime import datetime, timedelta
from flask import request
import secrets

class SessaoUsuario(db.Model):
    """Modelo para controle de sessões ativas de usuários"""
    __tablename__ = 'sessoes_usuarios'
    
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.BigInteger, db.ForeignKey('users.id'), nullable=False)
    session_token = db.Column(db.String(255), unique=True, nullable=False)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)
    ultimo_acesso = db.Column(db.DateTime, default=datetime.utcnow)
    expira_em = db.Column(db.DateTime)
    ativo = db.Column(db.Boolean, default=True)
    
    # Relacionamento
    usuario = db.relationship('Usuario', backref=db.backref('sessoes', lazy='dynamic'))
    
    @classmethod
    def criar_sessao(cls, usuario_id, duracao_horas=8):
        """Cria uma nova sessão para o usuário"""
        sessao = cls(
            usuario_id=usuario_id,
            session_token=secrets.token_urlsafe(32),
            ip_address=request.remote_addr if request else None,
            user_agent=request.user_agent.string if request else None,
            expira_em=datetime.utcnow() + timedelta(hours=duracao_horas)
        )
        db.session.add(sessao)
        db.session.commit()
        return sessao
    
    @classmethod
    def invalidar_sessoes_usuario(cls, usuario_id):
        """Invalida todas as sessões ativas de um usuário"""
        cls.query.filter_by(usuario_id=usuario_id, ativo=True).update({'ativo': False})
        db.session.commit()
    
    @classmethod
    def validar_sessao(cls, session_token):
        """Valida se uma sessão está ativa e não expirada"""
        sessao = cls.query.filter_by(session_token=session_token, ativo=True).first()
        if sessao:
            if sessao.expira_em and sessao.expira_em < datetime.utcnow():
                sessao.ativo = False
                db.session.commit()
                return None
            # Atualiza último acesso
            sessao.ultimo_acesso = datetime.utcnow()
            db.session.commit()
            return sessao
        return None
    
    @classmethod
    def limpar_sessoes_expiradas(cls):
        """Remove sessões expiradas do banco"""
        cls.query.filter(
            db.or_(
                cls.expira_em < datetime.utcnow(),
                cls.ativo == False
            )
        ).delete()
        db.session.commit()


class TentativaLogin(db.Model):
    """Modelo para controle de tentativas de login (proteção contra brute force)"""
    __tablename__ = 'tentativas_login'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), nullable=False)
    ip_address = db.Column(db.String(45))
    tentativa_em = db.Column(db.DateTime, default=datetime.utcnow)
    sucesso = db.Column(db.Boolean, default=False)
    
    @classmethod
    def registrar_tentativa(cls, email, sucesso=False):
        """Registra uma tentativa de login"""
        tentativa = cls(
            email=email,
            ip_address=request.remote_addr if request else None,
            sucesso=sucesso
        )
        db.session.add(tentativa)
        db.session.commit()
        return tentativa
    
    @classmethod
    def contar_tentativas_falhas(cls, email, minutos=15):
        """Conta tentativas falhas nos últimos X minutos"""
        tempo_limite = datetime.utcnow() - timedelta(minutes=minutos)
        return cls.query.filter(
            cls.email == email,
            cls.sucesso == False,
            cls.tentativa_em >= tempo_limite
        ).count()
    
    @classmethod
    def esta_bloqueado(cls, email, max_tentativas=5, minutos_bloqueio=15):
        """Verifica se o email está bloqueado por excesso de tentativas"""
        tentativas = cls.contar_tentativas_falhas(email, minutos_bloqueio)
        return tentativas >= max_tentativas
    
    @classmethod
    def limpar_tentativas_antigas(cls, dias=7):
        """Remove tentativas antigas do banco"""
        tempo_limite = datetime.utcnow() - timedelta(days=dias)
        cls.query.filter(cls.tentativa_em < tempo_limite).delete()
        db.session.commit()


class LogAuditoria(db.Model):
    """Modelo para log de auditoria de ações no sistema"""
    __tablename__ = 'log_auditoria'
    
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.BigInteger, db.ForeignKey('users.id'))
    acao = db.Column(db.String(100), nullable=False)
    descricao = db.Column(db.Text)
    tabela_afetada = db.Column(db.String(100))
    registro_id = db.Column(db.Integer)
    dados_anteriores = db.Column(db.JSON)
    dados_novos = db.Column(db.JSON)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relacionamento
    usuario = db.relationship('Usuario', backref=db.backref('logs_auditoria', lazy='dynamic'))
    
    @classmethod
    def registrar(cls, usuario_id, acao, descricao=None, tabela=None, registro_id=None, 
                  dados_anteriores=None, dados_novos=None):
        """Registra uma ação de auditoria"""
        log = cls(
            usuario_id=usuario_id,
            acao=acao,
            descricao=descricao,
            tabela_afetada=tabela,
            registro_id=registro_id,
            dados_anteriores=dados_anteriores,
            dados_novos=dados_novos,
            ip_address=request.remote_addr if request else None,
            user_agent=request.user_agent.string if request else None
        )
        db.session.add(log)
        db.session.commit()
        return log
