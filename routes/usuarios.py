from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import Usuario
from extensions import db
import secrets
import string

usuarios_bp = Blueprint('usuarios', __name__, url_prefix='/usuarios')

@usuarios_bp.route('/')
@login_required
def index():
    """Gestão de usuários do sistema"""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('dashboard.index'))
    
    usuarios = Usuario.query.order_by(Usuario.criado_em.desc()).all()
    return render_template('usuarios/usuarios.html', usuarios=usuarios)


@usuarios_bp.route('/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def editar(id):
    """Editar dados de um usuário"""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('dashboard.index'))
    
    usuario = Usuario.query.get_or_404(id)
    
    if request.method == 'POST':
        usuario.nome = request.form.get('nome')
        usuario.nome_completo = request.form.get('nome_completo')
        usuario.email = request.form.get('email')
        
        # Atualizar role_id baseado no perfil selecionado
        perfil_selecionado = request.form.get('perfil')
        if perfil_selecionado == 'Administrador':
            usuario.role_id = 1
        elif perfil_selecionado == 'Tesoureiro':
            usuario.role_id = 2
        elif perfil_selecionado == 'Secretaria':
            usuario.role_id = 3
        else:
            usuario.role_id = 4  # Usuário comum
        
        try:
            db.session.commit()
            flash(f'Usuário "{usuario.nome}" atualizado com sucesso!', 'success')
            return redirect(url_for('usuarios.index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao atualizar usuário: {str(e)}', 'danger')
    
    return render_template('usuarios/editar.html', usuario=usuario)


@usuarios_bp.route('/<int:id>/ativar')
@login_required
def ativar(id):
    """Ativar um usuário"""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('dashboard.index'))
    
    usuario = Usuario.query.get_or_404(id)
    
    if usuario.id == current_user.id:
        flash('Você não pode alterar seu próprio status.', 'warning')
        return redirect(url_for('usuarios.index'))
    
    usuario.status = 'ativo'
    db.session.commit()
    
    flash(f'Usuário "{usuario.nome}" ativado com sucesso!', 'success')
    return redirect(url_for('usuarios.index'))


@usuarios_bp.route('/<int:id>/desativar')
@login_required
def desativar(id):
    """Desativar um usuário"""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('dashboard.index'))
    
    usuario = Usuario.query.get_or_404(id)
    
    if usuario.id == current_user.id:
        flash('Você não pode desativar a si mesmo.', 'warning')
        return redirect(url_for('usuarios.index'))
    
    usuario.status = 'inativo'
    db.session.commit()
    
    flash(f'Usuário "{usuario.nome}" desativado com sucesso!', 'success')
    return redirect(url_for('usuarios.index'))


@usuarios_bp.route('/<int:id>/redefinir-senha', methods=['GET', 'POST'])
@login_required
def redefinir_senha(id):
    """Redefinir senha de um usuário (admin)"""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('dashboard.index'))
    
    usuario = Usuario.query.get_or_404(id)
    
    if request.method == 'POST':
        nova_senha = request.form.get('nova_senha')
        confirmar_senha = request.form.get('confirmar_senha')
        
        if nova_senha != confirmar_senha:
            flash('As senhas não coincidem.', 'danger')
            return redirect(url_for('usuarios.redefinir_senha', id=id))
        
        if len(nova_senha) < 6:
            flash('A senha deve ter no mínimo 6 caracteres.', 'danger')
            return redirect(url_for('usuarios.redefinir_senha', id=id))
        
        usuario.set_password(nova_senha)
        db.session.commit()
        
        flash(f'Senha do usuário "{usuario.nome}" redefinida com sucesso!', 'success')
        return redirect(url_for('usuarios.index'))
    
    return render_template('usuarios/redefinir_senha.html', usuario=usuario)


@usuarios_bp.route('/<int:id>/gerar-senha-temporaria')
@login_required
def gerar_senha_temporaria(id):
    """Gerar uma senha temporária aleatória para o usuário"""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('dashboard.index'))
    
    usuario = Usuario.query.get_or_404(id)
    
    # Gerar senha aleatória de 8 caracteres
    caracteres = string.ascii_letters + string.digits
    senha_temporaria = ''.join(secrets.choice(caracteres) for _ in range(8))
    
    usuario.set_password(senha_temporaria)
    db.session.commit()
    
    flash(f'Senha temporária gerada para "{usuario.nome}": {senha_temporaria}', 'success')
    return redirect(url_for('usuarios.index'))


@usuarios_bp.route('/trocar-senha', methods=['GET', 'POST'])
@login_required
def trocar_senha():
    """Rota para o usuário trocar sua própria senha"""
    if request.method == 'POST':
        senha_atual = request.form.get('senha_atual')
        senha_nova = request.form.get('senha_nova')
        senha_confirmacao = request.form.get('senha_confirmacao')
        
        # Validações
        if not senha_atual or not senha_nova or not senha_confirmacao:
            flash('Por favor, preencha todos os campos.', 'warning')
            return redirect(url_for('usuarios.trocar_senha'))
        
        # Verificar senha atual
        if not current_user.check_password(senha_atual):
            flash('Senha atual incorreta.', 'danger')
            return redirect(url_for('usuarios.trocar_senha'))
        
        # Verificar se as senhas novas coincidem
        if senha_nova != senha_confirmacao:
            flash('As senhas novas não coincidem.', 'warning')
            return redirect(url_for('usuarios.trocar_senha'))
        
        # Verificar comprimento mínimo
        if len(senha_nova) < 6:
            flash('A nova senha deve ter no mínimo 6 caracteres.', 'warning')
            return redirect(url_for('usuarios.trocar_senha'))
        
        # Atualizar senha
        from werkzeug.security import generate_password_hash
        current_user.senha = generate_password_hash(senha_nova)
        
        try:
            db.session.commit()
            
            # Criar notificação
            from models_notificacao import criar_notificacao
            criar_notificacao(
                usuario_id=current_user.id,
                titulo="Senha Alterada",
                mensagem="Sua senha foi alterada com sucesso!",
                tipo='sucesso',
                icone='bi-shield-check'
            )
            
            flash('Senha alterada com sucesso!', 'success')
            return redirect(url_for('auth.perfil'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao alterar senha: {str(e)}', 'danger')
    
    return render_template('usuarios/trocar_senha.html')
