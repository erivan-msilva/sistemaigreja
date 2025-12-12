from flask import Blueprint, render_template, redirect, url_for, flash, request, session, current_app
from flask_login import login_user, logout_user, login_required, current_user
from models import Usuario
from extensions import db
from werkzeug.security import generate_password_hash
from datetime import datetime

auth_bp = Blueprint('auth', __name__)

# Importa modelos de segurança (tenta criar tabelas se não existirem)
try:
    from models_seguranca import SessaoUsuario, TentativaLogin, LogAuditoria
    SEGURANCA_ATIVA = True
except ImportError:
    SEGURANCA_ATIVA = False


def verificar_bloqueio(email):
    """Verifica se o usuário está bloqueado por tentativas excessivas"""
    if not SEGURANCA_ATIVA:
        return False, 0
    
    max_tentativas = current_app.config.get('MAX_LOGIN_ATTEMPTS', 5)
    tempo_bloqueio = current_app.config.get('LOGIN_BLOCK_TIME', 15)
    
    if TentativaLogin.esta_bloqueado(email, max_tentativas, tempo_bloqueio):
        tentativas = TentativaLogin.contar_tentativas_falhas(email, tempo_bloqueio)
        return True, tempo_bloqueio
    return False, 0


def registrar_tentativa(email, sucesso):
    """Registra tentativa de login"""
    if SEGURANCA_ATIVA:
        TentativaLogin.registrar_tentativa(email, sucesso)


def criar_sessao_unica(usuario):
    """Cria sessão única, invalidando sessões anteriores se configurado"""
    if not SEGURANCA_ATIVA:
        return None
    
    # Se sessão única está habilitada, invalida sessões anteriores
    if current_app.config.get('SINGLE_SESSION', True):
        SessaoUsuario.invalidar_sessoes_usuario(usuario.id)
    
    # Cria nova sessão
    sessao = SessaoUsuario.criar_sessao(usuario.id)
    session['session_token'] = sessao.session_token
    return sessao


def registrar_auditoria(usuario_id, acao, descricao=None):
    """Registra ação no log de auditoria"""
    if SEGURANCA_ATIVA:
        LogAuditoria.registrar(usuario_id, acao, descricao)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))  # CORRIGIDO
    
    if request.method == 'POST':
        email = request.form.get('email')
        senha = request.form.get('senha')
        lembrar = request.form.get('lembrar', False)
        
        # Verifica se está bloqueado por tentativas excessivas
        bloqueado, tempo_restante = verificar_bloqueio(email)
        if bloqueado:
            flash(f'Conta temporariamente bloqueada. Tente novamente em {tempo_restante} minutos.', 'danger')
            return redirect(url_for('auth.login'))
        
        usuario = Usuario.query.filter_by(email=email).first()
        
        if usuario and usuario.check_password(senha):
            login_user(usuario, remember=lembrar)
            
            # Atualizar último acesso e IP
            usuario.ultimo_acesso = datetime.now()
            usuario.ultimo_ip = request.remote_addr
            db.session.commit()
            
            # Cria sessão única (invalida outras sessões do mesmo usuário)
            criar_sessao_unica(usuario)
            
            # Registra no log de auditoria
            registrar_auditoria(usuario.id, 'LOGIN', f'Login realizado de {request.remote_addr}')
            
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard.index'))  # CORRIGIDO
        else:
            # Registra tentativa falha
            registrar_tentativa(email, False)
            
            # Verifica se bloqueou agora
            bloqueado, tempo_restante = verificar_bloqueio(email)
            if bloqueado:
                flash(f'Conta bloqueada por {tempo_restante} minutos devido a tentativas excessivas.', 'danger')
            else:
                flash('Email ou senha incorretos.', 'danger')
    
    return render_template('auth/login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    # Registra no log de auditoria antes de sair
    if SEGURANCA_ATIVA and current_user.is_authenticated:
        registrar_auditoria(current_user.id, 'LOGOUT', 'Logout realizado')
        
        # Invalida sessão atual
        session_token = session.get('session_token')
        if session_token:
            sessao = SessaoUsuario.query.filter_by(session_token=session_token).first()
            if sessao:
                sessao.ativo = False
                db.session.commit()
    
    logout_user()
    session.clear()
    flash('Você saiu do sistema.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/registro', methods=['GET', 'POST'])
@login_required
def registro():
    # Apenas admin pode acessar
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('dashboard.index'))
    
    if request.method == 'POST':
        nome = request.form.get('nome')
        nome_completo = request.form.get('nome_completo')
        email = request.form.get('email')
        telefone = request.form.get('telefone')
        senha = request.form.get('senha')
        confirmar_senha = request.form.get('confirmar_senha')
        role_id = request.form.get('role_id')
        status = request.form.get('status', 'Ativo')
        cargo = request.form.get('cargo')
        departamento = request.form.get('departamento')
        
        # Validações
        if senha != confirmar_senha:
            flash('As senhas não coincidem.', 'danger')
            return redirect(url_for('auth.registro'))
        
        # Verificar se email já existe
        if Usuario.query.filter_by(email=email).first():
            flash('Este email já está cadastrado.', 'danger')
            return redirect(url_for('auth.registro'))
        
        # Criar novo usuário
        novo_usuario = Usuario(
            nome=nome,
            nome_completo=nome_completo,
            email=email,
            telefone=telefone,
            role_id=int(role_id),
            status=status,  # Status já vem como 'Ativo' ou 'Inativo'
            cargo=cargo,
            departamento=departamento
        )
        novo_usuario.set_password(senha)
        
        db.session.add(novo_usuario)
        db.session.commit()
        
        flash(f'Usuário {nome} cadastrado com sucesso!', 'success')
        return redirect(url_for('usuarios.index'))
    
    return render_template('auth/registro.html')

@auth_bp.route('/trocar-senha', methods=['GET', 'POST'])
@login_required
def trocar_senha():
    """Trocar senha do usuário logado"""
    if request.method == 'POST':
        senha_atual = request.form.get('senha_atual')
        senha_nova = request.form.get('senha_nova')
        senha_confirmacao = request.form.get('senha_confirmacao')
        
        # Validar senha atual
        if not current_user.check_password(senha_atual):
            flash('Senha atual incorreta!', 'danger')
            return redirect(url_for('auth.trocar_senha'))
        
        # Validar nova senha
        if senha_nova != senha_confirmacao:
            flash('As senhas não coincidem!', 'danger')
            return redirect(url_for('auth.trocar_senha'))
        
        if len(senha_nova) < 6:
            flash('A senha deve ter no mínimo 6 caracteres!', 'danger')
            return redirect(url_for('auth.trocar_senha'))
        
        # Atualizar senha
        from werkzeug.security import generate_password_hash
        current_user.senha = generate_password_hash(senha_nova)
        db.session.commit()
        
        # Enviar e-mail de confirmação para mudança manual de senha
        try:
            from utils.email_service import enviar_email_senha_alterada
            nome_exibicao = current_user.nome_completo or current_user.nome or current_user.email.split('@')[0]
            enviar_email_senha_alterada(current_user.email, nome_exibicao, metodo="manual")
        except Exception as e:
            print(f"Erro ao enviar email de confirmação: {e}")
        
        # Log da ação
        if SEGURANCA_ATIVA:
            LogAuditoria.registrar(
                usuario_id=current_user.id,
                acao='senha_alterada',
                descricao=f'Senha alterada manualmente pelo usuário {current_user.email}'
            )
        
        flash('✅ Senha alterada com sucesso! Foi enviado um e-mail de confirmação para sua segurança.', 'success')
        return redirect(url_for('index'))
    
    return render_template('auth/trocar_senha.html')

@auth_bp.route('/perfil')
@login_required
def perfil():
    return render_template('auth/perfil.html')


@auth_bp.route('/esqueci-senha', methods=['GET', 'POST'])
def esqueci_senha():
    """Página para solicitar recuperação de senha"""
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        
        if not email:
            flash('Por favor, digite seu e-mail.', 'danger')
            return render_template('auth/esqueci_senha.html')
        
        # Buscar usuário
        usuario = Usuario.query.filter_by(email=email).first()
        
        if usuario:
            # Gerar token de recuperação
            token = usuario.gerar_token_recuperacao()
            db.session.commit()
            
            # Enviar e-mail (implementar serviço de e-mail)
            try:
                from utils.email_service import enviar_email_recuperacao
                sucesso = enviar_email_recuperacao(usuario.email, token)
                
                if sucesso:
                    flash('Instruções para recuperação de senha enviadas para seu e-mail!', 'success')
                else:
                    flash('Erro ao enviar e-mail. Tente novamente.', 'danger')
            except ImportError:
                # Se não tem serviço de e-mail, mostrar o token (apenas para desenvolvimento)
                if current_app.debug:
                    reset_url = url_for('auth.redefinir_senha', token=token, _external=True)
                    flash(f'Link de recuperação (DEV): {reset_url}', 'info')
                else:
                    flash('Instruções para recuperação enviadas para seu e-mail!', 'success')
        else:
            # Por segurança, sempre mostrar a mesma mensagem
            flash('Se este e-mail estiver cadastrado, você receberá instruções para recuperação.', 'success')
        
        return redirect(url_for('auth.login'))
    
    return render_template('auth/esqueci_senha.html')


@auth_bp.route('/redefinir-senha/<token>', methods=['GET', 'POST'])
def redefinir_senha(token):
    """Página para redefinir senha com token"""
    # Verificar token
    usuario = Usuario.verificar_token_recuperacao(token)
    
    if not usuario:
        flash('Link inválido ou expirado. Solicite uma nova recuperação de senha.', 'danger')
        return redirect(url_for('auth.esqueci_senha'))
    
    if request.method == 'POST':
        senha = request.form.get('senha', '')
        confirmar_senha = request.form.get('confirmar_senha', '')
        
        # Validações
        if len(senha) < 6:
            flash('A senha deve ter pelo menos 6 caracteres.', 'danger')
            return render_template('auth/redefinir_senha.html', token=token)
        
        if senha != confirmar_senha:
            flash('As senhas não coincidem.', 'danger')
            return render_template('auth/redefinir_senha.html', token=token)
        
        # Atualizar senha
        usuario.set_password(senha)
        usuario.limpar_token_recuperacao()  # Remove o token usado
        db.session.commit()
        
        # Enviar e-mail de confirmação
        try:
            from utils.email_service import enviar_email_senha_alterada
            nome_exibicao = usuario.nome_completo or usuario.nome or usuario.email.split('@')[0]
            enviar_email_senha_alterada(usuario.email, nome_exibicao, metodo="recuperacao")
        except Exception as e:
            print(f"Erro ao enviar email de confirmação: {e}")
        
        # Log da ação
        if SEGURANCA_ATIVA:
            LogAuditoria.registrar(
                usuario_id=usuario.id,
                acao='senha_redefinida',
                descricao=f'Senha redefinida via token para {usuario.email}'
            )
        
        flash('✅ Senha redefinida com sucesso! Foi enviado um e-mail de confirmação para sua segurança. Faça login com sua nova senha.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/redefinir_senha.html', token=token)
