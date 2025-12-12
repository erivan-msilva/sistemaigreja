from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import current_user, login_required
from extensions import db, login_manager
from config import config
import os

@login_manager.user_loader
def load_user(user_id):
    """Carrega o usuário pelo ID"""
    from models import Usuario
    return Usuario.query.get(int(user_id))


def valor_por_extenso(valor):
    """Converte um valor numérico para sua representação por extenso."""
    try:
        valor_float = float(valor)
        reais = int(valor_float)
        centavos = int(round((valor_float - reais) * 100))
        
        # Unidades e dezenas
        unidades = ['', 'um', 'dois', 'três', 'quatro', 'cinco', 'seis', 'sete', 'oito', 'nove']
        especiais = ['dez', 'onze', 'doze', 'treze', 'quatorze', 'quinze', 'dezesseis', 
                     'dezessete', 'dezoito', 'dezenove']
        dezenas = ['', '', 'vinte', 'trinta', 'quarenta', 'cinquenta', 'sessenta', 
                   'setenta', 'oitenta', 'noventa']
        centenas = ['', 'cento', 'duzentos', 'trezentos', 'quatrocentos', 'quinhentos',
                    'seiscentos', 'setecentos', 'oitocentos', 'novecentos']
        
        def converter_grupo(num):
            if num == 0:
                return ''
            elif num == 100:
                return 'cem'
            elif num < 10:
                return unidades[num]
            elif num < 20:
                return especiais[num - 10]
            elif num < 100:
                d = num // 10
                u = num % 10
                return dezenas[d] + (' e ' + unidades[u] if u > 0 else '')
            else:
                c = num // 100
                resto = num % 100
                return centenas[c] + (' e ' + converter_grupo(resto) if resto > 0 else '')
        
        def converter_numero(num):
            if num == 0:
                return 'zero'
            
            resultado = []
            
            # Milhões
            milhoes = num // 1000000
            if milhoes > 0:
                if milhoes == 1:
                    resultado.append('um milhão')
                else:
                    resultado.append(converter_grupo(milhoes) + ' milhões')
            
            # Milhares
            resto = num % 1000000
            milhares = resto // 1000
            if milhares > 0:
                if milhares == 1:
                    resultado.append('mil')
                else:
                    resultado.append(converter_grupo(milhares) + ' mil')
            
            # Centenas
            centenas_val = resto % 1000
            if centenas_val > 0:
                resultado.append(converter_grupo(centenas_val))
            
            return ' e '.join(resultado)
        
        # Converter reais
        texto_reais = converter_numero(reais)
        if reais == 1:
            texto_reais += ' real'
        else:
            texto_reais += ' reais'
        
        # Converter centavos
        if centavos > 0:
            texto_centavos = converter_numero(centavos)
            if centavos == 1:
                texto_centavos += ' centavo'
            else:
                texto_centavos += ' centavos'
            return texto_reais.capitalize() + ' e ' + texto_centavos
        else:
            return texto_reais.capitalize()
            
    except (ValueError, TypeError):
        return 'Valor inválido'


def create_app(config_name='default'):
    """Factory para criar a aplicação Flask"""
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Segurança: SECRET_KEY obrigatório em produção
    secret = os.getenv('SECRET_KEY')
    if not secret and os.getenv('FLASK_ENV') == 'production':
        raise RuntimeError("SECRET_KEY não definido. Defina SECRET_KEY em produção.")
    app.config['SECRET_KEY'] = secret or app.config.get('SECRET_KEY', 'dev-secret')
    
    # Cookies seguros (HTTPS em produção)
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SECURE'] = os.getenv('SESSION_COOKIE_SECURE', '0') == '1'
    app.config['REMEMBER_COOKIE_HTTPONLY'] = True
    app.config['REMEMBER_COOKIE_SECURE'] = os.getenv('REMEMBER_COOKIE_SECURE', '0') == '1'
    app.config['SESSION_COOKIE_SAMESITE'] = os.getenv('SESSION_COOKIE_SAMESITE', 'Lax')
    
    # Inicializar extensões
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Por favor, faça login para acessar esta página.'
    login_manager.login_message_category = 'info'
    
    # ProxyFix para produção (nginx/reverse proxy)
    if os.getenv('FLASK_ENV') == 'production':
        try:
            from werkzeug.middleware.proxy_fix import ProxyFix
            num_proxies = int(os.getenv('NUM_PROXIES', '1'))
            app.wsgi_app = ProxyFix(app.wsgi_app, x_for=num_proxies, x_proto=num_proxies, x_host=num_proxies)
        except Exception:
            pass
    
    # Criar pasta de uploads se não existir
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'membros'), exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'comprovantes'), exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'eventos'), exist_ok=True)
    
    # Registrar blueprints
    from routes.auth import auth_bp
    from routes.membros import membros_bp
    from routes.financeiro import financeiro_bp
    from routes.eventos import eventos_bp
    from routes.notificacoes import notificacoes_bp
    from routes.busca import busca_bp
    from routes.relatorios import relatorios_bp
    from routes.configuracoes import configuracoes_bp
    from routes.usuarios import usuarios_bp
    from routes.dashboard import dashboard_bp
    from routes.previsao import previsao_bp
    
    # Importar blueprint da API
    try:
        from routes.api_eventos import api_bp
        app.register_blueprint(api_bp)
        print("✓ Blueprint API registrado com sucesso")
    except ImportError as e:
        print(f"⚠️ Erro ao importar api_eventos: {e}")
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(membros_bp, url_prefix='/membros')
    app.register_blueprint(financeiro_bp, url_prefix='/financeiro')
    app.register_blueprint(eventos_bp, url_prefix='/eventos')
    app.register_blueprint(notificacoes_bp)
    app.register_blueprint(busca_bp)
    app.register_blueprint(relatorios_bp, url_prefix='/relatorios')
    app.register_blueprint(configuracoes_bp, url_prefix='/configuracoes')
    app.register_blueprint(usuarios_bp, url_prefix='/usuarios')
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(previsao_bp)
    
    # Rota principal
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard.index'))
        return redirect(url_for('auth.login'))
    
    # Headers de segurança
    @app.after_request
    def set_security_headers(response):
        if app.config.get('SESSION_COOKIE_SECURE'):
            response.headers.setdefault('Strict-Transport-Security', 'max-age=31536000; includeSubDomains')
        response.headers.setdefault('X-Frame-Options', 'SAMEORIGIN')
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
        csp = os.getenv('CSP_DIRECTIVES', "default-src 'self'; script-src 'self' 'unsafe-inline' https:; style-src 'self' 'unsafe-inline' https:; img-src 'self' data: https:;")
        response.headers.setdefault('Content-Security-Policy', csp)
        return response
    
    # Logging para produção
    if not app.debug and not app.testing:
        import logging
        from logging.handlers import RotatingFileHandler
        log_dir = os.path.join(os.path.dirname(__file__), 'logs')
        os.makedirs(log_dir, exist_ok=True)
        file_handler = RotatingFileHandler(
            os.path.join(log_dir, 'app.log'),
            maxBytes=10*1024*1024,
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]')
        file_handler.setFormatter(formatter)
        app.logger.addHandler(file_handler)
        app.logger.setLevel(logging.INFO)
        app.logger.info('Aplicação iniciada')
    
    # Registrar filtros customizados
    @app.template_filter('format_currency')
    def format_currency(value):
        """Formata valores monetários"""
        if value is None:
            return "R$ 0,00"
        try:
            return f"R$ {float(value):,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
        except (ValueError, TypeError):
            return "R$ 0,00"

    @app.template_filter('format_date')
    def format_date(value):
        """Formata datas no padrão brasileiro"""
        if value is None:
            return ""
        try:
            if hasattr(value, 'strftime'):
                return value.strftime('%d/%m/%Y')
            return str(value)
        except:
            return str(value)
    
    # Registrar funções globais do template
    @app.template_global()
    def now():
        """Retorna datetime atual"""
        return datetime.now()
    
    @app.template_global()
    def abs_value(value):
        """Função abs para templates"""
        try:
            return abs(float(value or 0))
        except (ValueError, TypeError):
            return 0
    
    # Registrar a função abs nativa também
    app.jinja_env.globals['abs'] = abs
    
    # Contexto global dos templates
    @app.context_processor
    def inject_globals():
        """Injeta variáveis globais em todos os templates"""
        from datetime import datetime
        from models_config import Configuracao
        
        # Configurações da igreja para uso global (especialmente impressão)
        config_igreja = {
            'nome': Configuracao.obter('igreja_nome', 'Igreja'),
            'cnpj': Configuracao.obter('igreja_cnpj', ''),
            'endereco': Configuracao.obter('igreja_endereco', ''),
            'telefone': Configuracao.obter('igreja_telefone', ''),
            'email': Configuracao.obter('igreja_email', ''),
            'site': Configuracao.obter('igreja_site', ''),
            'logo': Configuracao.obter('logo_igreja', 'uploads/config/logo_igreja.png')
        }
        
        return {
            'now': datetime.now,
            'datetime': datetime,
            'config_igreja': config_igreja
        }
    
    # ========================================
    # CONFIGURAÇÕES DE SEGURANÇA PARA RECURSOS ESTÁTICOS
    # ========================================
    
    @app.after_request
    def add_security_headers(response):
        """Adiciona headers de segurança SEM bloquear recursos estáticos"""
        
        # Content Security Policy - PERMISSIVO para CDNs e fontes
        csp_policy = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' "
            "https://cdn.jsdelivr.net https://code.jquery.com https://unpkg.com https://cdnjs.cloudflare.com; "
            "style-src 'self' 'unsafe-inline' "
            "https://cdn.jsdelivr.net https://unpkg.com https://cdnjs.cloudflare.com; "
            "font-src 'self' data: "
            "https://cdn.jsdelivr.net https://unpkg.com https://cdnjs.cloudflare.com; "
            "img-src 'self' data: blob: https:; "
            "connect-src 'self' https://api.mercadopago.com; "
            "frame-src https://www.mercadopago.com;"
        )
        
        # NÃO aplicar CSP em rotas de desenvolvimento/teste
        if request.endpoint not in ['static', 'dashboard.test_frontend']:
            response.headers['Content-Security-Policy'] = csp_policy
        
        # Permitir cache de recursos estáticos
        if request.endpoint == 'static':
            response.headers['Cache-Control'] = 'public, max-age=31536000'
        
        # Outros headers de segurança
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        
        # Referrer Policy menos restritivo para CDNs
        response.headers['Referrer-Policy'] = 'no-referrer-when-downgrade'
        
        return response
    
    # ========================================
    # CONFIGURAÇÃO PARA SERVIR ARQUIVOS ESTÁTICOS
    # ========================================
    @app.after_request
    def add_headers(response):
        """Headers para recursos estáticos"""
        # Permitir cache de arquivos estáticos
        if request.path.startswith('/static/'):
            response.headers['Cache-Control'] = 'public, max-age=31536000'
            response.headers['Access-Control-Allow-Origin'] = '*'
        
        return response
    
    return app

if __name__ == '__main__':
    app = create_app(os.getenv('FLASK_ENV', 'development'))
    app.run(host='0.0.0.0', port=5000, debug=True)
