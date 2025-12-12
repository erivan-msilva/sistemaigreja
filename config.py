import os
from dotenv import load_dotenv
from datetime import timedelta

load_dotenv()

basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    """Configurações base da aplicação"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'

    # Configurações de banco de dados
    # Prioriza variável de ambiente DATABASE_URL (ex: mysql+pymysql://user:pw@host/db)
    DATABASE_URL = os.environ.get('DATABASE_URL')
    USE_SQLITE = os.environ.get('USE_SQLITE', '0') == '1'

    DB_HOST = os.environ.get('DATABASE_HOST', '127.0.0.1')
    DB_PORT = os.environ.get('DATABASE_PORT', '3306')
    DB_USER = os.environ.get('DATABASE_USER', 'root')
    DB_PASSWORD = os.environ.get('DATABASE_PASSWORD', '')
    DB_NAME = os.environ.get('DATABASE_NAME', 'gestaomevam_db')

    if DATABASE_URL:
        SQLALCHEMY_DATABASE_URI = DATABASE_URL
    elif USE_SQLITE:
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(basedir, 'gestaomevam_dev.sqlite')
    else:
        if DB_PORT:
            SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4'
        else:
            SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}?charset=utf8mb4'

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False

    # Upload de arquivos
    UPLOAD_FOLDER = os.path.join(basedir, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf'}

    # Paginação
    ITEMS_PER_PAGE = 20

    # ========== CONFIGURAÇÕES DE SEGURANÇA ==========
    
    # Sessão
    SESSION_COOKIE_SECURE = False  # False para desenvolvimento (HTTP)
    SESSION_COOKIE_HTTPONLY = True  # Previne acesso via JavaScript
    SESSION_COOKIE_SAMESITE = 'Lax'  # Lax permite requisições cross-origin para GET
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)  # Sessão expira em 24 horas
    
    # CSRF
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = None  # Sem expiração de token CSRF
    WTF_CSRF_SSL_STRICT = False  # Permitir em desenvolvimento HTTP
    
    # Mercado Pago
    MERCADOPAGO_ACCESS_TOKEN = os.getenv('MERCADOPAGO_ACCESS_TOKEN')
    MERCADOPAGO_PUBLIC_KEY = os.getenv('MERCADOPAGO_PUBLIC_KEY')


class DevelopmentConfig(Config):
    """Configurações de desenvolvimento"""
    DEBUG = True
    SQLALCHEMY_ECHO = True
    SESSION_COOKIE_SECURE = False  # Não requer HTTPS em dev


class ProductionConfig(Config):
    """Configurações de produção"""
    DEBUG = False
    SQLALCHEMY_ECHO = False
    SESSION_COOKIE_SECURE = True  # Requer HTTPS em produção

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
