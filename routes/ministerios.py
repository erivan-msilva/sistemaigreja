from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import Ministerio, MinisterioLider, EscalaServico, Membro
from extensions import db
from datetime import datetime

ministerios_bp = Blueprint('ministerios', __name__)

@ministerios_bp.route('/')
@login_required
def index():
    ministerios = Ministerio.query.filter_by(ativo=True).all()
    
    # Adicionar contagem de líderes para cada ministério
    for ministerio in ministerios:
        ministerio.total_lideres = MinisterioLider.query.filter_by(ministerio_id=ministerio.id).count()
    
    return render_template('ministerios/index.html', ministerios=ministerios)

@ministerios_bp.route('/novo', methods=['GET', 'POST'])
@login_required
def novo():
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('ministerios.index'))
    
    if request.method == 'POST':
        try:
            ministerio = Ministerio(
                nome=request.form.get('nome'),
                descricao=request.form.get('descricao'),
                ativo=True
            )
            
            db.session.add(ministerio)
            db.session.commit()
            
            flash('Ministério criado com sucesso!', 'success')
            return redirect(url_for('ministerios.visualizar', id=ministerio.id))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao criar ministério: {str(e)}', 'danger')
    
    return render_template('ministerios/formulario.html', ministerio=None)

@ministerios_bp.route('/<int:id>')
@login_required
def visualizar(id):
    ministerio = Ministerio.query.get_or_404(id)
    
    # Líderes do ministério
    lideres = db.session.query(Membro).join(MinisterioLider).filter(
        MinisterioLider.ministerio_id == id
    ).all()
    
    # Escalas futuras
    escalas = EscalaServico.query.filter_by(ministerio_id=id).filter(
        EscalaServico.data_servico >= datetime.now().date()
    ).order_by(EscalaServico.data_servico).all()
    
    return render_template('ministerios/visualizar.html',
                         ministerio=ministerio,
                         lideres=lideres,
                         escalas=escalas)

@ministerios_bp.route('/<int:id>/adicionar-lider', methods=['POST'])
@login_required
def adicionar_lider(id):
    if not current_user.is_lider():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('ministerios.index'))
    
    ministerio = Ministerio.query.get_or_404(id)
    membro_id = request.form.get('membro_id')
    
    # Verificar se já é líder
    ja_lider = MinisterioLider.query.filter_by(ministerio_id=id, membro_id=membro_id).first()
    if ja_lider:
        flash('Membro já é líder deste ministério.', 'warning')
    else:
        try:
            lider = MinisterioLider(ministerio_id=id, membro_id=membro_id)
            db.session.add(lider)
            db.session.commit()
            flash('Líder adicionado ao ministério!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao adicionar líder: {str(e)}', 'danger')
    
    return redirect(url_for('ministerios.visualizar', id=id))

@ministerios_bp.route('/<int:id>/escala/nova', methods=['GET', 'POST'])
@login_required
def nova_escala(id):
    ministerio = Ministerio.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            escala = EscalaServico(
                ministerio_id=id,
                membro_id=request.form.get('membro_id'),
                data_servico=datetime.strptime(request.form.get('data_servico'), '%Y-%m-%d').date(),
                funcao=request.form.get('funcao'),
                observacoes=request.form.get('observacoes')
            )
            
            db.session.add(escala)
            db.session.commit()
            
            flash('Escala criada com sucesso!', 'success')
            return redirect(url_for('ministerios.visualizar', id=id))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao criar escala: {str(e)}', 'danger')
    
    membros = Membro.query.filter_by(status_eclesiastico='Ativo').order_by(Membro.nome_completo).all()
    return render_template('ministerios/escala_formulario.html', ministerio=ministerio, membros=membros)
