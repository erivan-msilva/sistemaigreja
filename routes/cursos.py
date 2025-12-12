from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import Curso, ModuloCurso, Aula, AlunoCurso
from extensions import db

cursos_bp = Blueprint('cursos', __name__)

@cursos_bp.route('/')
@login_required
def index():
    cursos = Curso.query.filter_by(ativo=True).all()
    return render_template('cursos/index.html', cursos=cursos)

@cursos_bp.route('/<int:id>')
@login_required
def visualizar(id):
    curso = Curso.query.get_or_404(id)
    modulos = ModuloCurso.query.filter_by(curso_id=id).all()
    
    # Buscar inscrição do usuário se houver
    inscricao = AlunoCurso.query.filter_by(curso_id=id).first()
    
    return render_template('cursos/visualizar.html',
                         curso=curso,
                         modulos=modulos,
                         inscricao=inscricao)
