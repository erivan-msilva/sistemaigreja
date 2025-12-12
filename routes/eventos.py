from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import Evento, InscricaoEvento, Membro
from extensions import db
from datetime import datetime
from sqlalchemy import or_, and_, func
import sys
import os
import secrets
from werkzeug.utils import secure_filename

# Adicionar o diretório utils ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

try:
    from utils.email_service import enviar_confirmacao_inscricao, enviar_lembrete_pagamento
except ImportError:
    # Fallback se o módulo não existir
    def enviar_confirmacao_inscricao(inscricao, evento):
        print(f"Email de confirmação seria enviado para {inscricao.email}")
        return True
    
    def enviar_lembrete_pagamento(inscricao, evento):
        print(f"Lembrete de pagamento seria enviado para {inscricao.email}")
        return True

# Import opcional do MercadoPago
try:
    from utils.mercadopago_service import MercadoPagoService
    from models_config import ConfiguracaoMercadoPago
    MERCADOPAGO_AVAILABLE = True
except ImportError:
    MERCADOPAGO_AVAILABLE = False
    print("⚠️ MercadoPago não disponível - funcionalidades de pagamento desabilitadas")

from models_notificacao import criar_notificacao

from datetime import datetime

eventos_bp = Blueprint('eventos', __name__)

def gerar_slug(titulo):
    """Gera um slug único para o evento"""
    import re
    slug_base = re.sub(r'[^\w\s-]', '', titulo.lower())
    slug_base = re.sub(r'[-\s]+', '-', slug_base).strip('-')
    
    # Verificar se slug já existe
    slug = slug_base
    contador = 1
    while Evento.query.filter_by(slug=slug).first():
        slug = f"{slug_base}-{contador}"
        contador += 1
    
    return slug

@eventos_bp.route('/')
@login_required
def index():
    # Parâmetros de filtro
    categoria = request.args.get('categoria', '')
    status = request.args.get('status', 'futuros')
    busca = request.args.get('busca', '')
    data_inicio_de = request.args.get('data_inicio_de', '')
    data_inicio_ate = request.args.get('data_inicio_ate', '')
    inscricao_status = request.args.get('inscricao_status', '')
    vagas_status = request.args.get('vagas_status', '')
    publico = request.args.get('publico', '')
    pago = request.args.get('pago', '')
    ordenar = request.args.get('ordenar', 'data_asc')
    limite = int(request.args.get('limite', 20))
    
    query = Evento.query
    
    # Filtro de busca textual
    if busca:
        query = query.filter(
            or_(
                Evento.titulo.ilike(f'%{busca}%'),
                Evento.descricao.ilike(f'%{busca}%'),
                Evento.local.ilike(f'%{busca}%')
            )
        )
    
    # Filtro de categoria
    if categoria:
        query = query.filter_by(categoria=categoria)
    
    # Filtro de status (futuros/passados)
    if status == 'futuros':
        query = query.filter(Evento.data_inicio >= datetime.now())
    elif status == 'passados':
        query = query.filter(Evento.data_inicio < datetime.now())
    
    # Filtro de datas
    if data_inicio_de:
        data_de = datetime.strptime(data_inicio_de, '%Y-%m-%d')
        query = query.filter(Evento.data_inicio >= data_de)
    
    if data_inicio_ate:
        data_ate = datetime.strptime(data_inicio_ate, '%Y-%m-%d')
        query = query.filter(Evento.data_inicio <= data_ate)
    
    # Filtro de status de inscrições
    if inscricao_status == 'abertas':
        query = query.filter_by(inscricoes_abertas=True)
    elif inscricao_status == 'fechadas':
        query = query.filter_by(inscricoes_abertas=False)
    
    # Filtro de vagas
    if vagas_status == 'ilimitado':
        query = query.filter(Evento.capacidade_maxima.is_(None))
    elif vagas_status == 'disponiveis':
        # Eventos com capacidade definida e ainda com vagas
        query = query.filter(
            and_(
                Evento.capacidade_maxima.isnot(None),
                Evento.capacidade_maxima > func.count(InscricaoEvento.id)
            )
        )
    elif vagas_status == 'lotado':
        # Eventos com capacidade atingida
        query = query.filter(
            and_(
                Evento.capacidade_maxima.isnot(None),
                Evento.capacidade_maxima <= func.count(InscricaoEvento.id)
            )
        )
    
    # Filtro de público/privado (baseado em publico_alvo)
    if publico == 'sim':
        query = query.filter_by(publico_alvo='Todos')
    elif publico == 'nao':
        query = query.filter(Evento.publico_alvo != 'Todos')
    
    # Filtro de pago/gratuito
    if pago == 'sim':
        query = query.filter(Evento.valor_inscricao > 0)
    elif pago == 'nao':
        query = query.filter(
            or_(
                Evento.valor_inscricao == 0,
                Evento.valor_inscricao.is_(None)
            )
        )
    
    # Ordenação
    if ordenar == 'data_asc':
        query = query.order_by(Evento.data_inicio.asc())
    elif ordenar == 'data_desc':
        query = query.order_by(Evento.data_inicio.desc())
    elif ordenar == 'nome':
        query = query.order_by(Evento.titulo.asc())
    elif ordenar == 'inscricoes':
        # Ordenar por número de inscrições (requer subquery)
        query = query.outerjoin(InscricaoEvento).group_by(Evento.id).order_by(func.count(InscricaoEvento.id).desc())
    
    # Limitação padrão se não especificada
    eventos = query.limit(limite).all() if limite else query.all()
    
    # Estatísticas
    total_eventos = Evento.query.count()
    eventos_ativos = Evento.query.filter(
        Evento.data_inicio >= datetime.now(),
        Evento.inscricoes_abertas == True
    ).count()
    
    total_inscricoes = db.session.query(db.func.count(InscricaoEvento.id)).scalar()
    
    return render_template('eventos/index.html',
                         eventos=eventos,
                         categoria_selecionada=categoria,
                         status_selecionado=status,
                         total_eventos=total_eventos,
                         eventos_ativos=eventos_ativos,
                         total_inscricoes=total_inscricoes)


@eventos_bp.route('/imprimir')
@login_required
def imprimir():
    """Rota para impressão profissional da lista de eventos"""
    from models_config import Configuracao
    
    # Parâmetros de filtro
    categoria = request.args.get('categoria', '')
    status = request.args.get('status', '')
    busca = request.args.get('busca', '')
    data_inicio = request.args.get('data_inicio', '')
    data_fim = request.args.get('data_fim', '')
    ordenar = request.args.get('ordenar', 'data_desc')
    
    # Query base
    query = Evento.query
    
    # Aplicar filtros
    if categoria:
        query = query.filter_by(categoria=categoria)
    
    if status == 'ativo':
        query = query.filter(Evento.data_inicio >= datetime.now())
    elif status == 'encerrado':
        query = query.filter(Evento.data_inicio < datetime.now())
    elif status == 'inscricoes_abertas':
        query = query.filter_by(inscricoes_abertas=True)
    
    if busca:
        query = query.filter(
            or_(
                Evento.titulo.ilike(f'%{busca}%'),
                Evento.descricao.ilike(f'%{busca}%'),
                Evento.local.ilike(f'%{busca}%')
            )
        )
    
    if data_inicio:
        try:
            dt_inicio = datetime.strptime(data_inicio, '%Y-%m-%d')
            query = query.filter(Evento.data_inicio >= dt_inicio)
        except ValueError:
            pass
    
    if data_fim:
        try:
            dt_fim = datetime.strptime(data_fim, '%Y-%m-%d')
            query = query.filter(Evento.data_inicio <= dt_fim)
        except ValueError:
            pass
    
    # Ordenação
    if ordenar == 'data_asc':
        query = query.order_by(Evento.data_inicio.asc())
    elif ordenar == 'data_desc':
        query = query.order_by(Evento.data_inicio.desc())
    elif ordenar == 'nome':
        query = query.order_by(Evento.titulo.asc())
    else:
        query = query.order_by(Evento.data_inicio.desc())
    
    eventos = query.all()
    
    # Estatísticas para o relatório
    total_eventos = len(eventos)
    
    eventos_futuros = sum(1 for e in eventos if e.data_inicio >= datetime.now())
    eventos_passados = total_eventos - eventos_futuros
    
    # Eventos com inscrições abertas
    inscricoes_abertas = sum(1 for e in eventos if e.inscricoes_abertas)
    
    # Total de inscrições nos eventos listados
    total_inscricoes = 0
    total_capacidade = 0
    total_arrecadado = 0
    
    for evento in eventos:
        if hasattr(evento, 'inscricoes'):
            total_inscricoes += len(evento.inscricoes)
            # Calcular arrecadação (inscrições pagas)
            if evento.valor_inscricao and evento.valor_inscricao > 0:
                inscricoes_pagas = sum(1 for i in evento.inscricoes if i.status_pagamento == 'pago')
                total_arrecadado += inscricoes_pagas * float(evento.valor_inscricao)
        if evento.capacidade_maxima:
            total_capacidade += evento.capacidade_maxima
    
    # Categorias presentes
    categorias = set(e.categoria for e in eventos if e.categoria)
    
    # Configuração da igreja
    config_igreja = {
        'nome': Configuracao.obter('igreja_nome', 'Igreja'),
        'cnpj': Configuracao.obter('igreja_cnpj', ''),
        'endereco': Configuracao.obter('igreja_endereco', ''),
        'telefone': Configuracao.obter('igreja_telefone', ''),
        'email': Configuracao.obter('igreja_email', ''),
        'site': Configuracao.obter('igreja_site', ''),
        'logo': Configuracao.obter('logo_igreja', 'uploads/config/logo_igreja.png')
    }
    
    # Montar string de filtros aplicados
    filtros_aplicados = []
    if categoria:
        filtros_aplicados.append(f"Categoria: {categoria}")
    if status:
        status_labels = {
            'ativo': 'Ativos',
            'encerrado': 'Encerrados',
            'inscricoes_abertas': 'Com Inscrições Abertas'
        }
        filtros_aplicados.append(f"Status: {status_labels.get(status, status)}")
    if busca:
        filtros_aplicados.append(f"Busca: {busca}")
    if data_inicio:
        filtros_aplicados.append(f"A partir de: {data_inicio}")
    if data_fim:
        filtros_aplicados.append(f"Até: {data_fim}")
    
    return render_template('eventos/lista_impressao.html',
                         eventos=eventos,
                         total_eventos=total_eventos,
                         eventos_futuros=eventos_futuros,
                         eventos_passados=eventos_passados,
                         inscricoes_abertas=inscricoes_abertas,
                         total_inscricoes=total_inscricoes,
                         total_capacidade=total_capacidade,
                         total_arrecadado=total_arrecadado,
                         categorias=categorias,
                         config_igreja=config_igreja,
                         filtros_aplicados=filtros_aplicados,
                         data_impressao=datetime.now())


@eventos_bp.route('/novo', methods=['GET', 'POST'])
@login_required
def novo():
    if not current_user.is_lider():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('eventos.index'))
    
    if request.method == 'POST':
        try:
            evento = Evento(
                titulo=request.form.get('titulo'),
                descricao=request.form.get('descricao'),
                categoria=request.form.get('categoria'),  # CORRIGIDO: Adicionado parêntese de fechamento
                data_inicio=datetime.strptime(request.form.get('data_inicio'), '%Y-%m-%dT%H:%M'),
                data_fim=datetime.strptime(request.form.get('data_fim'), '%Y-%m-%dT%H:%M') if request.form.get('data_fim') else None,
                local=request.form.get('local'),
                endereco_completo=request.form.get('endereco_completo'),
                capacidade_maxima=request.form.get('capacidade_maxima', type=int) if request.form.get('capacidade_maxima') else None,
                inscricoes_abertas=request.form.get('inscricoes_abertas') == 'on',
                valor_inscricao=float(request.form.get('valor_inscricao', 0)),
                requer_inscricao=request.form.get('requer_inscricao') == 'on',
                requer_pagamento=request.form.get('requer_pagamento') == 'on',
                metodo_pagamento=request.form.get('metodo_pagamento'),
                chave_pix=request.form.get('chave_pix'),
                publico_alvo=request.form.get('publico_alvo', 'Todos'),
                link_streaming=request.form.get('link_streaming'),
                slug=gerar_slug(request.form.get('titulo')),
                token_seguranca=secrets.token_urlsafe(16),
                criado_por=current_user.id
            )
            
            # Processar imagem do evento
            if 'imagem_evento' in request.files:
                file = request.files['imagem_evento']
                if file and file.filename:
                    ext = os.path.splitext(file.filename)[1].lower()
                    if ext in ['.jpg', '.jpeg', '.png', '.gif']:
                        upload_dir = os.path.join('static', 'uploads', 'eventos')
                        os.makedirs(upload_dir, exist_ok=True)
                        
                        filename = f'evento_{secrets.token_urlsafe(8)}{ext}'
                        filepath = os.path.join(upload_dir, filename)
                        file.save(filepath)
                        evento.imagem_evento = filename
            
            db.session.add(evento)
            db.session.commit()
            
            flash('Evento criado com sucesso!', 'success')
            return redirect(url_for('eventos.visualizar', id=evento.id))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao criar evento: {str(e)}', 'danger')
    
    return render_template('eventos/formulario.html', evento=None)

@eventos_bp.route('/<int:id>')
@login_required
def visualizar(id):
    evento = Evento.query.get_or_404(id)
    
    # Buscar inscrições
    inscricoes_query = InscricaoEvento.query.filter(
        InscricaoEvento.evento_id == id
    ).order_by(InscricaoEvento.data_inscricao.desc()).all()
    
    # Estatísticas
    total_inscritos = len(inscricoes_query)
    confirmadas = sum(1 for i in inscricoes_query if i.status_inscricao == 'Confirmada')
    checkins = sum(1 for i in inscricoes_query if i.checkin)
    aguardando_pagamento = sum(1 for i in inscricoes_query if i.status_pagamento == 'Pendente' and evento.requer_pagamento)
    pagamentos_confirmados = sum(1 for i in inscricoes_query if i.status_pagamento == 'Pago')
    
    # Receita total
    receita_total = sum(float(i.valor_pago or 0) for i in inscricoes_query if i.valor_pago)
    
    # Link público de inscrição
    link_publico = url_for('eventos.inscricao_publica', slug=evento.slug, _external=True)
    
    return render_template('eventos/visualizar.html',
                         evento=evento,
                         inscricoes=inscricoes_query,
                         total_inscritos=total_inscritos,
                         confirmadas=confirmadas,
                         checkins=checkins,
                         aguardando_pagamento=aguardando_pagamento,
                         pagamentos_confirmados=pagamentos_confirmados,
                         receita_total=receita_total,
                         link_publico=link_publico)

@eventos_bp.route('/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def editar(id):
    evento = Evento.query.get_or_404(id)
    
    if not current_user.is_lider():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('eventos.visualizar', id=id))
    
    if request.method == 'POST':
        try:
            evento.titulo = request.form.get('titulo')
            evento.descricao = request.form.get('descricao')
            evento.categoria = request.form.get('categoria')
            evento.data_inicio = datetime.strptime(request.form.get('data_inicio'), '%Y-%m-%dT%H:%M')
            evento.data_fim = datetime.strptime(request.form.get('data_fim'), '%Y-%m-%dT%H:%M') if request.form.get('data_fim') else None
            evento.local = request.form.get('local')
            evento.endereco_completo = request.form.get('endereco_completo')
            evento.capacidade_maxima = request.form.get('capacidade_maxima', type=int) if request.form.get('capacidade_maxima') else None
            evento.inscricoes_abertas = request.form.get('inscricoes_abertas') == 'on'
            evento.valor_inscricao = float(request.form.get('valor_inscricao', 0))
            evento.requer_inscricao = request.form.get('requer_inscricao') == 'on'
            evento.requer_pagamento = request.form.get('requer_pagamento') == 'on'
            evento.metodo_pagamento = request.form.get('metodo_pagamento')
            evento.chave_pix = request.form.get('chave_pix')
            evento.publico_alvo = request.form.get('publico_alvo')
            evento.link_streaming = request.form.get('link_streaming')
            
            # Processar nova imagem
            if 'imagem_evento' in request.files:
                file = request.files['imagem_evento']
                if file and file.filename:
                    ext = os.path.splitext(file.filename)[1].lower()
                    if ext in ['.jpg', '.jpeg', '.png', '.gif']:
                        upload_dir = os.path.join('static', 'uploads', 'eventos')
                        os.makedirs(upload_dir, exist_ok=True)
                        
                        # Remover imagem antiga
                        if evento.imagem_evento:
                            old_file = os.path.join(upload_dir, evento.imagem_evento)
                            if os.path.exists(old_file):
                                os.remove(old_file)
                        
                        filename = f'evento_{secrets.token_urlsafe(8)}{ext}'
                        filepath = os.path.join(upload_dir, filename)
                        file.save(filepath)
                        evento.imagem_evento = filename
            
            db.session.commit()
            flash('Evento atualizado com sucesso!', 'success')
            return redirect(url_for('eventos.visualizar', id=id))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao atualizar evento: {str(e)}', 'danger')
    
    return render_template('eventos/formulario.html', evento=evento)

# PÁGINA PÚBLICA DE INSCRIÇÃO
@eventos_bp.route('/inscricao/<slug>', methods=['GET', 'POST'])
def inscricao_publica(slug):
    evento = Evento.query.filter_by(slug=slug).first_or_404()
    
    # Verificar se inscrições estão abertas
    if not evento.inscricoes_abertas:
        return render_template('eventos/inscricao_fechada.html', evento=evento)
    
    # Verificar capacidade
    total_inscritos = InscricaoEvento.query.filter_by(evento_id=evento.id).count()
    if evento.capacidade_maxima and total_inscritos >= evento.capacidade_maxima:
        return render_template('eventos/inscricao_lotada.html', evento=evento)
    
    if request.method == 'POST':
        try:
            # Validar campos obrigatórios
            nome = request.form.get('nome_completo')
            email = request.form.get('email')
            telefone = request.form.get('telefone')
            
            if not all([nome, email, telefone]):
                flash('Por favor, preencha todos os campos obrigatórios.', 'danger')
                return redirect(url_for('eventos.inscricao_publica', slug=slug))
            
            # Verificar se já está inscrito
            ja_inscrito = InscricaoEvento.query.filter_by(
                evento_id=evento.id,
                email=email
            ).first()
            
            if ja_inscrito:
                flash('Este email já está inscrito neste evento.', 'warning')
                return redirect(url_for('eventos.inscricao_publica', slug=slug))
            
            # Criar inscrição
            inscricao = InscricaoEvento(
                evento_id=evento.id,
                nome_completo=nome,
                email=email,
                telefone=telefone,
                cpf=request.form.get('cpf'),
                observacoes=request.form.get('observacoes'),
                token_confirmacao=secrets.token_urlsafe(16), # Alterado para 16 bytes (~22 chars) para evitar truncamento no DB
                status_inscricao='Aguardando Pagamento' if evento.requer_pagamento and evento.valor_inscricao > 0 else 'Confirmada',
                status_pagamento='Pendente' if evento.requer_pagamento and evento.valor_inscricao > 0 else 'Pago',
                valor_pago=evento.valor_inscricao if not evento.requer_pagamento or evento.valor_inscricao == 0 else None
            )
            
            db.session.add(inscricao)
            db.session.commit()
            
            # Enviar email de confirmação
            if enviar_confirmacao_inscricao(inscricao, evento):
                inscricao.email_confirmacao_enviado = True
                db.session.commit()
            
            # REDIRECIONAMENTO AUTOMÁTICO PARA PAGAMENTO
            # Se o evento requer pagamento, vai direto para a tela de pagamento
            if evento.requer_pagamento and evento.valor_inscricao and evento.valor_inscricao > 0:
                return redirect(url_for('eventos.pagamento_evento', token=inscricao.token_confirmacao))
            
            return render_template('eventos/inscricao_sucesso.html', 
                                 evento=evento, 
                                 inscricao=inscricao)
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao realizar inscrição: {str(e)}', 'danger')
    
    return render_template('eventos/inscricao_publica.html', evento=evento)

# CONFIRMAÇÃO E ENVIO DE COMPROVANTE
@eventos_bp.route('/confirmacao/<token>', methods=['GET', 'POST'])
def confirmacao(token):
    """Página pública de confirmação/comprovante (SEM login required)"""
    # Debug para verificar se a rota está sendo chamada
    print(f"Acessando confirmação com token: {token}")
    
    inscricao = InscricaoEvento.query.filter_by(token_confirmacao=token).first_or_404()
    evento = Evento.query.get(inscricao.evento_id)
    
    if request.method == 'POST':
        if 'comprovante' in request.files:
            file = request.files['comprovante']
            if file and file.filename:
                try:
                    import base64
                    comprovante_b64 = base64.b64encode(file.read()).decode('utf-8')
                    inscricao.comprovante_pagamento = comprovante_b64
                    inscricao.data_envio_comprovante = datetime.utcnow()
                    
                    # Criar notificação para admin
                    criar_notificacao(
                        usuario_id=1,  # Admin
                        titulo="Novo Comprovante Recebido",
                        mensagem=f"{inscricao.nome_completo} enviou comprovante para {evento.titulo}",
                        tipo='info',
                        icone='bi-receipt',
                        link=url_for('eventos.visualizar', id=evento.id)
                    )
                    
                    db.session.commit()
                    flash('Comprovante enviado com sucesso! Aguarde a confirmação.', 'success')
                except Exception as e:
                    db.session.rollback()
                    flash(f'Erro ao enviar comprovante: {str(e)}', 'danger')
    
    return render_template('eventos/confirmacao_publica.html', 
                         inscricao=inscricao, 
                         evento=evento)


@eventos_bp.route('/pagamento/<token>')
def pagamento_evento(token):
    """Página de pagamento PÚBLICA (SEM login required)"""
    inscricao = InscricaoEvento.query.filter_by(token_confirmacao=token).first_or_404()
    evento = Evento.query.get_or_404(inscricao.evento_id)
    
    # Verificar se já foi pago
    if inscricao.status_pagamento == 'Pago':
        flash('Pagamento já confirmado!', 'info')
        return render_template('eventos/pagamento_confirmado.html', 
                             inscricao=inscricao, 
                             evento=evento)
    
    # Verificar se evento requer pagamento
    if not evento.requer_pagamento or not evento.valor_inscricao or evento.valor_inscricao == 0:
        flash('Este evento não requer pagamento.', 'info')
        return render_template('eventos/confirmacao_publica.html', 
                             inscricao=inscricao, 
                             evento=evento)
    
    # Gerar preferência de pagamento (Mercado Pago)
    preferencia = None
    public_key = None
    
    if evento.metodo_pagamento == 'mercadopago':
        try:
            mp_service = MercadoPagoService()
            preferencia = mp_service.criar_preferencia_pagamento(inscricao, evento)
            inscricao.mp_preference_id = preferencia['preference_id']
            db.session.commit()
            
            # Obter chave pública para o frontend
            config_mp = ConfiguracaoMercadoPago.get_config()
            if config_mp:
                public_key = config_mp.public_key
                
        except Exception as e:
            error_msg = str(e)
            print(f"Erro MP: {error_msg}")
            # Tratamento específico para erro de política (comum em localhost)
            if 'PA_UNAUTHORIZED_RESULT_FROM_POLICIES' in error_msg:
                flash('Aviso: Pagamento via cartão indisponível em ambiente local (localhost) devido a políticas de segurança do Mercado Pago.', 'warning')
            else:
                # Não mostra erro para usuário se for apenas configuração ausente
                if "Configuração do Mercado Pago não encontrada" not in error_msg:
                    flash(f'Pagamento online indisponível no momento. Use o PIX se disponível.', 'warning')
    
    return render_template('eventos/pagamento_publico.html',
                         inscricao=inscricao,
                         evento=evento,
                         preferencia=preferencia,
                         public_key=public_key)


@eventos_bp.route('/iniciar-checkout/<token>')
def iniciar_checkout(token):
    """
    Rota que gera o link e REDIRECIONA o usuário para o Mercado Pago (Checkout Pro)
    """
    inscricao = InscricaoEvento.query.filter_by(token_confirmacao=token).first_or_404()
    evento = Evento.query.get_or_404(inscricao.evento_id)
    
    try:
        mp_service = MercadoPagoService()
        resultado = mp_service.criar_preferencia_pagamento(inscricao, evento)
        
        # Salvar ID da preferência
        inscricao.mp_preference_id = resultado['preference_id']
        db.session.commit()
        
        # Determinar qual link usar (Sandbox ou Produção)
        config_mp = ConfiguracaoMercadoPago.get_config()
        # Se estiver em sandbox ou sem configuração explícita (assumindo dev), usa sandbox
        usar_sandbox = config_mp.ambiente == 'sandbox' if config_mp else True
        
        url_pagamento = resultado['sandbox_init_point'] if usar_sandbox else resultado['init_point']
        
        return redirect(url_pagamento)
        
    except Exception as e:
        flash(f'Erro ao iniciar pagamento: {str(e)}', 'danger')
        return redirect(url_for('eventos.pagamento_evento', token=token))


@eventos_bp.route('/simular-aprovacao/<token>')
def simular_aprovacao(token):
    """
    ROTA DE DESENVOLVIMENTO: Simula uma aprovação de pagamento imediata.
    Útil para testar o fluxo quando não se pode usar Webhooks em localhost.
    """
    inscricao = InscricaoEvento.query.filter_by(token_confirmacao=token).first_or_404()
    evento = Evento.query.get_or_404(inscricao.evento_id)
    
    # Simular dados do MP
    inscricao.status_inscricao = 'Confirmada'
    inscricao.status_pagamento = 'Pago'
    inscricao.data_pagamento = datetime.utcnow()
    inscricao.mp_status = 'approved'
    inscricao.mp_status_detail = 'accredited'
    inscricao.mp_payment_type = 'simulacao_local'
    inscricao.valor_pago = evento.valor_inscricao
    
    db.session.commit()
    
    flash('✅ Pagamento SIMULADO com sucesso! (Ambiente de Desenvolvimento)', 'success')
    return redirect(url_for('eventos.confirmacao', token=token))


@eventos_bp.route('/minha-inscricao/<token>')
def minha_inscricao(token):
    """Página pública para visualizar status da inscrição"""
    inscricao = InscricaoEvento.query.filter_by(token_confirmacao=token).first_or_404()
    evento = Evento.query.get_or_404(inscricao.evento_id)
    
    return render_template('eventos/minha_inscricao.html',
                         inscricao=inscricao,
                         evento=evento)

# CONFIRMAR PAGAMENTO (Admin)
@eventos_bp.route('/confirmar-pagamento/<int:id>', methods=['POST'])
@login_required
def confirmar_pagamento(id):
    if not current_user.is_lider():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('eventos.index'))
    
    inscricao = InscricaoEvento.query.get_or_404(id)
    inscricao.status_pagamento = 'Pago'
    inscricao.status_inscricao = 'Confirmada'
    inscricao.valor_pago = Evento.query.get(inscricao.evento_id).valor_inscricao
    
    db.session.commit()
    flash('Pagamento confirmado!', 'success')
    
    return redirect(url_for('eventos.visualizar', id=inscricao.evento_id))

# REALIZAR CHECK-IN (Admin)
@eventos_bp.route('/checkin/<int:id>', methods=['POST'])
@login_required
def checkin(id):
    """Realiza ou cancela o check-in de uma inscrição"""
    if not current_user.is_lider():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('eventos.index'))
    
    inscricao = InscricaoEvento.query.get_or_404(id)
    
    # Alternar status de check-in
    if inscricao.checkin:
        inscricao.checkin = False
        inscricao.data_checkin = None
        flash('Check-in cancelado.', 'info')
    else:
        inscricao.checkin = True
        inscricao.data_checkin = datetime.utcnow()
        flash('Check-in realizado com sucesso!', 'success')
    
    db.session.commit()
    
    return redirect(url_for('eventos.visualizar', id=inscricao.evento_id))

# RELATÓRIO DE INSCRIÇÕES
@eventos_bp.route('/<int:id>/relatorio')
@login_required
def relatorio(id):
    evento = Evento.query.get_or_404(id)
    inscricoes = InscricaoEvento.query.filter_by(evento_id=id).all()
    
    return render_template('eventos/relatorio.html', 
                         evento=evento, 
                         inscricoes=inscricoes)

@eventos_bp.route('/pagamento/sucesso/<token>')
def pagamento_sucesso(token):
    """Callback de sucesso do pagamento"""
    inscricao = InscricaoEvento.query.filter_by(token_confirmacao=token).first_or_404()
    evento = Evento.query.get_or_404(inscricao.evento_id)
    
    # Pegar payment_id da URL
    payment_id = request.args.get('payment_id')
    
    if payment_id:
        try:
            from utils.mercadopago_service import MercadoPagoService
            mp_service = MercadoPagoService()
            payment_info = mp_service.consultar_pagamento(payment_id)
            
            # Atualizar inscrição
            inscricao.mp_payment_id = payment_id
            inscricao.mp_status = payment_info.get('status')
            inscricao.mp_status_detail = payment_info.get('status_detail')
            inscricao.mp_payment_type = payment_info.get('payment_type_id')
            inscricao.valor_pago = payment_info.get('transaction_amount')
            
            if payment_info.get('status') == 'approved':
                inscricao.status_inscricao = 'Confirmada'
                inscricao.status_pagamento = 'Pago'
                inscricao.data_pagamento = datetime.utcnow()
                
                flash('Pagamento aprovado com sucesso!', 'success')
            
            db.session.commit()
            
        except Exception as e:
            print(f"Erro ao processar pagamento: {str(e)}")
            flash('Erro ao processar pagamento. Tente novamente.', 'warning')
    
    return render_template('eventos/pagamento_sucesso.html',
                         inscricao=inscricao,
                         evento=evento)


@eventos_bp.route('/pagamento/falha/<token>')
def pagamento_falha(token):
    """Callback de falha do pagamento"""
    inscricao = InscricaoEvento.query.filter_by(token_confirmacao=token).first_or_404()
    evento = Evento.query.get_or_404(inscricao.evento_id)
    
    flash('Pagamento não foi aprovado. Tente novamente.', 'warning')
    
    return render_template('eventos/pagamento_falha.html',
                         inscricao=inscricao,
                         evento=evento)


@eventos_bp.route('/pagamento/pendente/<token>')
def pagamento_pendente(token):
    """Callback de pagamento pendente"""
    inscricao = InscricaoEvento.query.filter_by(token_confirmacao=token).first_or_404()
    evento = Evento.query.get_or_404(inscricao.evento_id)
    
    flash('Pagamento está sendo processado. Aguarde a confirmação.', 'info')
    
    return render_template('eventos/pagamento_pendente.html',
                         inscricao=inscricao,
                         evento=evento)
