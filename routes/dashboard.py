from flask import Blueprint, render_template, jsonify, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from models import Membro, RegistroFinanceiro, Evento, Usuario
from extensions import db
from sqlalchemy import func, extract
from datetime import datetime, timedelta
import os
import urllib.request  # Adicionado para download

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

@dashboard_bp.route('/')
@login_required
def index():
    # Estatísticas gerais
    total_membros = Membro.query.filter_by(status_eclesiastico='Ativo').count()
    total_celulas = 0  # Tabela celulas não existe no banco
    total_eventos = Evento.query.filter(Evento.data_inicio >= datetime.now()).count()
    
    # Cálculo de tendências (comparação com mês anterior)
    mes_atual = datetime.now().month
    ano_atual = datetime.now().year
    
    # Mês anterior
    if mes_atual == 1:
        mes_anterior = 12
        ano_anterior = ano_atual - 1
    else:
        mes_anterior = mes_atual - 1
        ano_anterior = ano_atual
    
    # Membros do mês anterior
    total_membros_anterior = Membro.query.filter(
        Membro.status_eclesiastico == 'Ativo',
        Membro.created_at < datetime(ano_atual, mes_atual, 1)
    ).count()
    
    # Calcular percentual de crescimento de membros
    if total_membros_anterior > 0:
        tendencia_membros = round(((total_membros - total_membros_anterior) / total_membros_anterior) * 100, 1)
    else:
        tendencia_membros = 0.0
    
    # Financeiro do mês atual
    dizimos_mes = db.session.query(func.sum(RegistroFinanceiro.valor)).\
        filter(RegistroFinanceiro.tipo == 'Dízimo',
               extract('month', RegistroFinanceiro.data_registro) == mes_atual,
               extract('year', RegistroFinanceiro.data_registro) == ano_atual,
               RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])).scalar() or 0
    
    ofertas_mes = db.session.query(func.sum(RegistroFinanceiro.valor)).\
        filter(RegistroFinanceiro.tipo == 'Oferta',
               extract('month', RegistroFinanceiro.data_registro) == mes_atual,
               extract('year', RegistroFinanceiro.data_registro) == ano_atual,
               RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])).scalar() or 0
    
    despesas_mes = db.session.query(func.sum(RegistroFinanceiro.valor)).\
        filter(RegistroFinanceiro.tipo == 'Despesa',
               extract('month', RegistroFinanceiro.data_registro) == mes_atual,
               extract('year', RegistroFinanceiro.data_registro) == ano_atual,
               RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])).scalar() or 0
    
    # Financeiro do mês anterior
    dizimos_mes_anterior = db.session.query(func.sum(RegistroFinanceiro.valor)).\
        filter(RegistroFinanceiro.tipo == 'Dízimo',
               extract('month', RegistroFinanceiro.data_registro) == mes_anterior,
               extract('year', RegistroFinanceiro.data_registro) == ano_anterior,
               RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])).scalar() or 0
    
    ofertas_mes_anterior = db.session.query(func.sum(RegistroFinanceiro.valor)).\
        filter(RegistroFinanceiro.tipo == 'Oferta',
               extract('month', RegistroFinanceiro.data_registro) == mes_anterior,
               extract('year', RegistroFinanceiro.data_registro) == ano_anterior,
               RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])).scalar() or 0
    
    # Calcular tendências financeiras (com verificação de divisão por zero)
    if dizimos_mes_anterior > 0:
        tendencia_dizimos = round(((dizimos_mes - dizimos_mes_anterior) / dizimos_mes_anterior) * 100, 1)
    else:
        tendencia_dizimos = 0.0
    
    if ofertas_mes_anterior > 0:
        tendencia_ofertas = round(((ofertas_mes - ofertas_mes_anterior) / ofertas_mes_anterior) * 100, 1)
    else:
        tendencia_ofertas = 0.0
    
    # Saldo do mês
    saldo_mes = float(dizimos_mes + ofertas_mes - despesas_mes)
    
    # Próximos eventos (limitados a 5)
    proximos_eventos = Evento.query.\
        filter(Evento.data_inicio >= datetime.now()).\
        order_by(Evento.data_inicio).\
        limit(5).all()
    
    # Aniversariantes do mês (limitados a 8)
    aniversariantes = Membro.query.\
        filter(extract('month', Membro.data_nascimento) == mes_atual,
               Membro.status_eclesiastico == 'Ativo').\
        order_by(extract('day', Membro.data_nascimento)).\
        limit(8).all()
    
    return render_template('dashboard/index.html',
                         total_membros=total_membros,
                         total_celulas=total_celulas,
                         total_eventos=total_eventos,
                         dizimos_mes=float(dizimos_mes),
                         ofertas_mes=float(ofertas_mes),
                         despesas_mes=float(despesas_mes),
                         saldo_mes=saldo_mes,
                         proximos_eventos=proximos_eventos,
                         aniversariantes=aniversariantes,
                         tendencia_membros=tendencia_membros,
                         tendencia_dizimos=tendencia_dizimos,
                         tendencia_ofertas=tendencia_ofertas)

@dashboard_bp.route('/graficos/financeiro')
@login_required
def grafico_financeiro():
    """Retorna dados para gráfico financeiro dos últimos 6 meses"""
    meses_labels = []
    dizimos_data = []
    ofertas_data = []
    despesas_data = []
    
    for i in range(5, -1, -1):
        data = datetime.now() - timedelta(days=30*i)
        mes = data.month
        ano = data.year
        
        meses_labels.append(data.strftime('%b/%Y'))
        
        dizimos = db.session.query(func.sum(RegistroFinanceiro.valor)).\
            filter(RegistroFinanceiro.tipo == 'Dízimo',
                   extract('month', RegistroFinanceiro.data_registro) == mes,
                   extract('year', RegistroFinanceiro.data_registro) == ano).scalar() or 0
        
        ofertas = db.session.query(func.sum(RegistroFinanceiro.valor)).\
            filter(RegistroFinanceiro.tipo == 'Oferta',
                   extract('month', RegistroFinanceiro.data_registro) == mes,
                   extract('year', RegistroFinanceiro.data_registro) == ano).scalar() or 0
        
        despesas = db.session.query(func.sum(RegistroFinanceiro.valor)).\
            filter(RegistroFinanceiro.tipo == 'Despesa',
                   extract('month', RegistroFinanceiro.data_registro) == mes,
                   extract('year', RegistroFinanceiro.data_registro) == ano).scalar() or 0
        
        dizimos_data.append(float(dizimos))
        ofertas_data.append(float(ofertas))
        despesas_data.append(float(despesas))
    
    return jsonify({
        'labels': meses_labels,
        'dizimos': dizimos_data,
        'ofertas': ofertas_data,
        'despesas': despesas_data
    })

@dashboard_bp.route('/test-frontend')
def test_frontend():
    """Página de teste do frontend"""
    return render_template('test_frontend.html')

@dashboard_bp.route('/diagnostico-frontend')
@login_required
def diagnostico_frontend():
    """Diagnóstico completo do frontend"""
    
    # Verificar arquivos Bootstrap Icons
    bi_path = os.path.join('static', 'vendor', 'bootstrap-icons')
    bi_css = os.path.join(bi_path, 'bootstrap-icons.min.css')
    bi_font_woff = os.path.join(bi_path, 'fonts', 'bootstrap-icons.woff')
    bi_font_woff2 = os.path.join(bi_path, 'fonts', 'bootstrap-icons.woff2')
    
    diagnostico = {
        'arquivos_locais': {
            'css_existe': os.path.exists(bi_css),
            'css_path': bi_css,
            'woff_existe': os.path.exists(bi_font_woff),
            'woff_path': bi_font_woff,
            'woff2_existe': os.path.exists(bi_font_woff2),
            'woff2_path': bi_font_woff2
        },
        'estrutura_pastas': {},
        'config_flask': {
            'static_folder': current_app.static_folder,
            'static_url_path': current_app.static_url_path,
            'max_content_length': current_app.config.get('MAX_CONTENT_LENGTH'),
            'send_file_max_age': current_app.config.get('SEND_FILE_MAX_AGE_DEFAULT')
        }
    }
    
    # Listar estrutura de pastas
    if os.path.exists(bi_path):
        for root, dirs, files in os.walk(bi_path):
            rel_path = os.path.relpath(root, bi_path)
            diagnostico['estrutura_pastas'][rel_path] = {
                'dirs': dirs,
                'files': files
            }
    
    return jsonify(diagnostico)

@dashboard_bp.route('/instalar-icones')
@login_required
def instalar_icones():
    """Rota utilitária para baixar e instalar ícones do Bootstrap localmente"""
    if not current_user.is_lider():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('dashboard.index'))
        
    try:
        # Caminho base: static/vendor/bootstrap-icons
        base_path = os.path.join(current_app.static_folder, 'vendor', 'bootstrap-icons')
        os.makedirs(os.path.join(base_path, 'fonts'), exist_ok=True)
        
        # URLs do CDN (versão 1.11.3)
        cdn_base = "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font"
        files = [
            ("bootstrap-icons.min.css", "bootstrap-icons.min.css"),
            ("fonts/bootstrap-icons.woff", "fonts/bootstrap-icons.woff"),
            ("fonts/bootstrap-icons.woff2", "fonts/bootstrap-icons.woff2")
        ]
        
        for remote, local in files:
            url = f"{cdn_base}/{remote}"
            dest = os.path.join(base_path, local)
            print(f"Baixando {url} para {dest}...")
            urllib.request.urlretrieve(url, dest)
            
        flash('Ícones do Bootstrap instalados com sucesso na pasta static!', 'success')
    except Exception as e:
        flash(f'Erro ao instalar ícones: {str(e)}', 'danger')
        
    return redirect(url_for('dashboard.index'))


