from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import Celula, CelulaMembro, EncontroCelula, Membro
from extensions import db
from datetime import datetime

celulas_bp = Blueprint('celulas', __name__)

@celulas_bp.route('/')
@login_required
def index():
    celulas = Celula.query.filter_by(ativa=True).all()
    
    # Adicionar contagem de membros para cada célula
    for celula in celulas:
        celula.total_membros = CelulaMembro.query.filter_by(celula_id=celula.id).count()
    
    return render_template('celulas/index.html', celulas=celulas)

@celulas_bp.route('/nova', methods=['GET', 'POST'])
@login_required
def nova():
    if not current_user.is_lider():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('celulas.index'))
    
    if request.method == 'POST':
        try:
            celula = Celula(
                nome=request.form.get('nome'),
                lider_id=request.form.get('lider_id') if request.form.get('lider_id') else None,
                endereco=request.form.get('endereco'),
                cidade=request.form.get('cidade'),
                uf=request.form.get('uf'),
                cep=request.form.get('cep'),
                dia_semana=request.form.get('dia_semana'),
                horario=datetime.strptime(request.form.get('horario'), '%H:%M').time() if request.form.get('horario') else None,
                capacidade_maxima=request.form.get('capacidade_maxima', type=int)
            )
            
            db.session.add(celula)
            db.session.commit()
            
            flash('Célula criada com sucesso!', 'success')
            return redirect(url_for('celulas.visualizar', id=celula.id))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao criar célula: {str(e)}', 'danger')
    
    lideres = Membro.query.filter_by(status_eclesiastico='Ativo').order_by(Membro.nome_completo).all()
    return render_template('celulas/formulario.html', celula=None, lideres=lideres)

@celulas_bp.route('/<int:id>')
@login_required
def visualizar(id):
    celula = Celula.query.get_or_404(id)
    
    # Membros da célula
    membros_celula = db.session.query(Membro).join(CelulaMembro).filter(
        CelulaMembro.celula_id == id
    ).all()
    
    # Encontros recentes
    encontros = EncontroCelula.query.filter_by(celula_id=id).order_by(
        EncontroCelula.data_encontro.desc()
    ).limit(10).all()
    
    return render_template('celulas/visualizar.html',
                         celula=celula,
                         membros=membros_celula,
                         encontros=encontros)

@celulas_bp.route('/<int:id>/adicionar-membro', methods=['POST'])
@login_required
def adicionar_membro(id):
    celula = Celula.query.get_or_404(id)
    membro_id = request.form.get('membro_id')
    
    # Verificar se já está na célula
    ja_existe = CelulaMembro.query.filter_by(celula_id=id, membro_id=membro_id).first()
    if ja_existe:
        flash('Membro já está nesta célula.', 'warning')
    else:
        try:
            vinculo = CelulaMembro(celula_id=id, membro_id=membro_id)
            db.session.add(vinculo)
            db.session.commit()
            flash('Membro adicionado à célula!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao adicionar membro: {str(e)}', 'danger')
    
    return redirect(url_for('celulas.visualizar', id=id))

@celulas_bp.route('/<int:id>/encontro/novo', methods=['GET', 'POST'])
@login_required
def novo_encontro(id):
    celula = Celula.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            encontro = EncontroCelula(
                celula_id=id,
                data_encontro=datetime.strptime(request.form.get('data_encontro'), '%Y-%m-%d').date(),
                qtd_presentes=request.form.get('qtd_presentes', type=int),
                relatorio=request.form.get('relatorio')
            )
            
            db.session.add(encontro)
            db.session.commit()
            
            flash('Encontro registrado com sucesso!', 'success')
            return redirect(url_for('celulas.visualizar', id=id))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao registrar encontro: {str(e)}', 'danger')
    
    return render_template('celulas/encontro_formulario.html', celula=celula)
