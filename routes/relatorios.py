from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from models import RegistroFinanceiro, Membro, Evento, InscricaoEvento, ContaBancaria
from models_config import Configuracao
from extensions import db
from datetime import datetime, timedelta
from sqlalchemy import func, extract, and_

relatorios_bp = Blueprint('relatorios', __name__)

@relatorios_bp.route('/')
@login_required
def index():
    """Página principal unificada de relatórios"""
    # Parâmetros comuns
    ano = request.args.get('ano', datetime.now().year, type=int)
    aba_ativa = request.args.get('aba', 'financeiro')
    
    # Dados para filtros
    contas_bancarias = ContaBancaria.query.filter_by(ativa=True).all()
    
    # Configurações da igreja
    config = {
        'nome_igreja': Configuracao.obter('igreja_nome', 'MEVAM BRASÍLIA'),
        'razao_social': Configuracao.obter('igreja_razao_social', 'MISSÃO EVANGÉLICA VINDE A MIM - MEVAM'),
        'cnpj': Configuracao.obter('igreja_cnpj', '37.705.916/0001-57'),
        'logo': Configuracao.obter('logo_igreja', 'uploads/config/logo_igreja.png'),
    }
    
    return render_template('relatorios/index.html',
                         ano=ano,
                         aba_ativa=aba_ativa,
                         contas_bancarias=contas_bancarias,
                         config=config)


@relatorios_bp.route('/api/financeiro')
@login_required
def api_financeiro():
    """API para dados do relatório financeiro"""
    ano = request.args.get('ano', datetime.now().year, type=int)
    data_inicio = request.args.get('data_inicio')
    data_fim = request.args.get('data_fim')
    conta_id = request.args.get('conta_id', type=int)
    
    # Se há período customizado
    if data_inicio and data_fim:
        data_inicio_obj = datetime.strptime(data_inicio, '%Y-%m-%d').date()
        data_fim_obj = datetime.strptime(data_fim, '%Y-%m-%d').date()
        
        base_query = RegistroFinanceiro.query.filter(
            RegistroFinanceiro.data_registro >= data_inicio_obj,
            RegistroFinanceiro.data_registro <= data_fim_obj,
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
        )
        
        if conta_id:
            base_query = base_query.filter_by(conta_bancaria_id=conta_id)
        
        dizimos_query = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
            RegistroFinanceiro.tipo == 'Dízimo',
            RegistroFinanceiro.data_registro >= data_inicio_obj,
            RegistroFinanceiro.data_registro <= data_fim_obj,
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
        )
        if conta_id:
            dizimos_query = dizimos_query.filter_by(conta_bancaria_id=conta_id)
        dizimos = dizimos_query.scalar() or 0
        
        ofertas_query = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
            RegistroFinanceiro.tipo.in_(['Oferta', 'Doação']),
            RegistroFinanceiro.data_registro >= data_inicio_obj,
            RegistroFinanceiro.data_registro <= data_fim_obj,
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
        )
        if conta_id:
            ofertas_query = ofertas_query.filter_by(conta_bancaria_id=conta_id)
        ofertas = ofertas_query.scalar() or 0
        
        despesas_query = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
            RegistroFinanceiro.tipo == 'Despesa',
            RegistroFinanceiro.data_registro >= data_inicio_obj,
            RegistroFinanceiro.data_registro <= data_fim_obj,
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
        )
        if conta_id:
            despesas_query = despesas_query.filter_by(conta_bancaria_id=conta_id)
        despesas = despesas_query.scalar() or 0
        
        registros = base_query.order_by(RegistroFinanceiro.data_registro.desc()).all()
        
        return jsonify({
            'periodo_customizado': True,
            'data_inicio': data_inicio,
            'data_fim': data_fim,
            'total_dizimos': float(dizimos),
            'total_ofertas': float(ofertas),
            'total_despesas': float(despesas),
            'saldo': float(dizimos) + float(ofertas) - float(despesas),
            'registros': [{
                'id': r.id,
                'data': r.data_registro.strftime('%d/%m/%Y') if r.data_registro else '',
                'tipo': r.tipo,
                'subtipo': r.subtipo,
                'valor': float(r.valor),
                'status': r.status,
                'forma_pagamento': r.forma_pagamento
            } for r in registros]
        })
    
    # Dados mensais do ano
    dados_mensais = []
    total_dizimos_ano = 0
    total_ofertas_ano = 0
    total_despesas_ano = 0
    
    for mes_num in range(1, 13):
        dizimos = db.session.query(func.sum(RegistroFinanceiro.valor)).\
            filter(RegistroFinanceiro.tipo == 'Dízimo',
                   RegistroFinanceiro.status.in_(['Confirmado', 'Pago']),
                   extract('month', RegistroFinanceiro.data_registro) == mes_num,
                   extract('year', RegistroFinanceiro.data_registro) == ano).scalar() or 0
        
        ofertas = db.session.query(func.sum(RegistroFinanceiro.valor)).\
            filter(RegistroFinanceiro.tipo.in_(['Oferta', 'Doação']),
                   RegistroFinanceiro.status.in_(['Confirmado', 'Pago']),
                   extract('month', RegistroFinanceiro.data_registro) == mes_num,
                   extract('year', RegistroFinanceiro.data_registro) == ano).scalar() or 0
        
        despesas = db.session.query(func.sum(RegistroFinanceiro.valor)).\
            filter(RegistroFinanceiro.tipo == 'Despesa',
                   RegistroFinanceiro.status.in_(['Confirmado', 'Pago']),
                   extract('month', RegistroFinanceiro.data_registro) == mes_num,
                   extract('year', RegistroFinanceiro.data_registro) == ano).scalar() or 0
        
        total_dizimos_ano += float(dizimos)
        total_ofertas_ano += float(ofertas)
        total_despesas_ano += float(despesas)
        
        dados_mensais.append({
            'mes': mes_num,
            'nome_mes': ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'][mes_num - 1],
            'dizimos': float(dizimos),
            'ofertas': float(ofertas),
            'despesas': float(despesas),
            'saldo': float(dizimos + ofertas - despesas)
        })
    
    return jsonify({
        'periodo_customizado': False,
        'ano': ano,
        'dados_mensais': dados_mensais,
        'total_dizimos': total_dizimos_ano,
        'total_ofertas': total_ofertas_ano,
        'total_despesas': total_despesas_ano,
        'saldo': total_dizimos_ano + total_ofertas_ano - total_despesas_ano
    })


@relatorios_bp.route('/api/membros')
@login_required
def api_membros():
    """API para dados do relatório de membros"""
    # Total de membros
    total_membros = Membro.query.count()
    
    # Membros ativos
    membros_ativos = Membro.query.filter_by(status_eclesiastico='Ativo').count()
    
    # Membros inativos
    membros_inativos = Membro.query.filter_by(status_eclesiastico='Inativo').count()
    
    # Membros afastados
    membros_afastados = Membro.query.filter_by(status_eclesiastico='Afastado').count()
    
    # Membros transferidos
    membros_transferidos = Membro.query.filter_by(status_eclesiastico='Transferido').count()
    
    # Por estado civil
    por_estado_civil = db.session.query(
        Membro.estado_civil,
        func.count(Membro.id)
    ).group_by(Membro.estado_civil).all()
    
    # Por cargo eclesiástico
    por_cargo = db.session.query(
        Membro.cargo_eclesiastico,
        func.count(Membro.id)
    ).group_by(Membro.cargo_eclesiastico).all()
    
    # Por faixa etária
    hoje = datetime.now().date()
    faixas_etarias = {
        '0-17': 0,
        '18-30': 0,
        '31-50': 0,
        '51-70': 0,
        '70+': 0,
        'Não informado': 0
    }
    
    membros_com_data = Membro.query.filter(Membro.data_nascimento.isnot(None)).all()
    for m in membros_com_data:
        idade = (hoje - m.data_nascimento).days // 365
        if idade < 18:
            faixas_etarias['0-17'] += 1
        elif idade <= 30:
            faixas_etarias['18-30'] += 1
        elif idade <= 50:
            faixas_etarias['31-50'] += 1
        elif idade <= 70:
            faixas_etarias['51-70'] += 1
        else:
            faixas_etarias['70+'] += 1
    
    membros_sem_data = Membro.query.filter(Membro.data_nascimento.is_(None)).count()
    faixas_etarias['Não informado'] = membros_sem_data
    
    # Novos membros por mês (último ano)
    ano_atual = datetime.now().year
    novos_por_mes = []
    for mes_num in range(1, 13):
        count = Membro.query.filter(
            extract('month', Membro.data_entrada) == mes_num,
            extract('year', Membro.data_entrada) == ano_atual
        ).count()
        novos_por_mes.append({
            'mes': mes_num,
            'nome_mes': ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'][mes_num - 1],
            'quantidade': count
        })
    
    # Membros com carteirinha
    com_carteirinha = Membro.query.filter(Membro.numero_membro.isnot(None)).count()
    sem_carteirinha = total_membros - com_carteirinha
    
    # Batizados
    batizados = Membro.query.filter(Membro.data_batismo.isnot(None)).count()
    nao_batizados = total_membros - batizados
    
    return jsonify({
        'total_membros': total_membros,
        'membros_ativos': membros_ativos,
        'membros_inativos': membros_inativos,
        'membros_afastados': membros_afastados,
        'membros_transferidos': membros_transferidos,
        'por_estado_civil': [{'estado': e or 'Não informado', 'quantidade': q} for e, q in por_estado_civil],
        'por_cargo': [{'cargo': c or 'Não informado', 'quantidade': q} for c, q in por_cargo],
        'por_faixa_etaria': [{'faixa': k, 'quantidade': v} for k, v in faixas_etarias.items()],
        'novos_por_mes': novos_por_mes,
        'com_carteirinha': com_carteirinha,
        'sem_carteirinha': sem_carteirinha,
        'batizados': batizados,
        'nao_batizados': nao_batizados
    })


@relatorios_bp.route('/api/eventos')
@login_required
def api_eventos():
    """API para dados do relatório de eventos"""
    ano = request.args.get('ano', datetime.now().year, type=int)
    
    # Total de eventos no ano
    total_eventos = Evento.query.filter(
        extract('year', Evento.data_inicio) == ano
    ).count()
    
    # Eventos realizados
    eventos_realizados = Evento.query.filter(
        extract('year', Evento.data_inicio) == ano,
        Evento.data_inicio < datetime.now()
    ).count()
    
    # Eventos futuros
    eventos_futuros = Evento.query.filter(
        extract('year', Evento.data_inicio) == ano,
        Evento.data_inicio >= datetime.now()
    ).count()
    
    # Total de inscrições
    total_inscricoes = db.session.query(func.count(InscricaoEvento.id)).join(
        Evento, InscricaoEvento.evento_id == Evento.id
    ).filter(
        extract('year', Evento.data_inicio) == ano
    ).scalar() or 0
    
    # Total arrecadado em eventos
    total_arrecadado = db.session.query(func.sum(InscricaoEvento.valor_pago)).join(
        Evento, InscricaoEvento.evento_id == Evento.id
    ).filter(
        extract('year', Evento.data_inicio) == ano,
        InscricaoEvento.valor_pago.isnot(None)
    ).scalar() or 0
    
    # Por categoria
    por_categoria = db.session.query(
        Evento.categoria,
        func.count(Evento.id)
    ).filter(
        extract('year', Evento.data_inicio) == ano
    ).group_by(Evento.categoria).all()
    
    # Eventos por mês
    eventos_por_mes = []
    for mes_num in range(1, 13):
        count = Evento.query.filter(
            extract('month', Evento.data_inicio) == mes_num,
            extract('year', Evento.data_inicio) == ano
        ).count()
        eventos_por_mes.append({
            'mes': mes_num,
            'nome_mes': ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'][mes_num - 1],
            'quantidade': count
        })
    
    # Top 5 eventos com mais inscrições
    top_eventos = db.session.query(
        Evento.titulo,
        func.count(InscricaoEvento.id).label('total_inscricoes')
    ).join(
        InscricaoEvento, Evento.id == InscricaoEvento.evento_id
    ).filter(
        extract('year', Evento.data_inicio) == ano
    ).group_by(
        Evento.id, Evento.titulo
    ).order_by(
        func.count(InscricaoEvento.id).desc()
    ).limit(5).all()
    
    # Média de inscrições por evento
    media_inscricoes = round(total_inscricoes / total_eventos, 1) if total_eventos > 0 else 0
    
    # Taxa de check-in geral
    total_checkins = db.session.query(func.count(InscricaoEvento.id)).join(
        Evento, InscricaoEvento.evento_id == Evento.id
    ).filter(
        extract('year', Evento.data_inicio) == ano,
        InscricaoEvento.checkin == True
    ).scalar() or 0
    
    taxa_checkin = round((total_checkins / total_inscricoes) * 100, 1) if total_inscricoes > 0 else 0
    
    return jsonify({
        'ano': ano,
        'total_eventos': total_eventos,
        'eventos_realizados': eventos_realizados,
        'eventos_futuros': eventos_futuros,
        'total_inscricoes': total_inscricoes,
        'total_arrecadado': float(total_arrecadado),
        'por_categoria': [{'categoria': c or 'Não categorizado', 'quantidade': q} for c, q in por_categoria],
        'eventos_por_mes': eventos_por_mes,
        'top_eventos': [{'titulo': t, 'inscricoes': i} for t, i in top_eventos],
        'media_inscricoes': media_inscricoes,
        'total_checkins': total_checkins,
        'taxa_checkin': taxa_checkin
    })


# ========== ROTAS DE IMPRESSÃO ==========

@relatorios_bp.route('/filtro/financeiro')
@login_required
def filtro_financeiro():
    """Página de seleção de filtros para relatório financeiro"""
    contas_bancarias = ContaBancaria.query.filter_by(ativa=True).all()
    
    config_igreja = {
        'nome': Configuracao.obter('igreja_nome', 'Igreja'),
    }
    
    return render_template('relatorios/filtro_financeiro.html',
                         ano_atual=datetime.now().year,
                         contas_bancarias=contas_bancarias,
                         config_igreja=config_igreja)


@relatorios_bp.route('/imprimir/financeiro')
@login_required
def imprimir_financeiro():
    """Relatório financeiro para impressão profissional A4 com filtros avançados"""
    
    # Parâmetros de filtro
    tipo_periodo = request.args.get('tipo_periodo', 'ano')
    conta_id = request.args.get('conta_id', type=int)
    tipo_registro = request.args.get('tipo_registro', '')
    incluir_detalhes = request.args.get('incluir_detalhes', '0') == '1'
    agrupar_categoria = request.args.get('agrupar_categoria', '0') == '1'
    
    # Determinar período baseado no tipo
    hoje = datetime.now()
    ano_atual = hoje.year
    
    if tipo_periodo == 'ano':
        ano = request.args.get('ano', ano_atual, type=int)
        data_inicio = datetime(ano, 1, 1).date()
        data_fim = datetime(ano, 12, 31).date()
        periodo_texto = f'Exercício de {ano}'
        mostrar_mensal = True
        meses_filtro = range(1, 13)
        
    elif tipo_periodo == 'mes':
        mes = request.args.get('mes', hoje.month, type=int)
        ano = request.args.get('ano_mes', ano_atual, type=int)
        data_inicio = datetime(ano, mes, 1).date()
        # Último dia do mês
        if mes == 12:
            data_fim = datetime(ano, 12, 31).date()
        else:
            data_fim = (datetime(ano, mes + 1, 1) - timedelta(days=1)).date()
        meses_nomes = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
                      'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']
        periodo_texto = f'{meses_nomes[mes - 1]} de {ano}'
        mostrar_mensal = False
        meses_filtro = [mes]
        
    elif tipo_periodo == 'trimestre':
        trimestre = request.args.get('trimestre', 1, type=int)
        ano = request.args.get('ano_trimestre', ano_atual, type=int)
        mes_inicio = (trimestre - 1) * 3 + 1
        mes_fim = trimestre * 3
        data_inicio = datetime(ano, mes_inicio, 1).date()
        if mes_fim == 12:
            data_fim = datetime(ano, 12, 31).date()
        else:
            data_fim = (datetime(ano, mes_fim + 1, 1) - timedelta(days=1)).date()
        trimestre_nomes = ['1º Trimestre (Jan-Mar)', '2º Trimestre (Abr-Jun)',
                          '3º Trimestre (Jul-Set)', '4º Trimestre (Out-Dez)']
        periodo_texto = f'{trimestre_nomes[trimestre - 1]} de {ano}'
        mostrar_mensal = True
        meses_filtro = range(mes_inicio, mes_fim + 1)
        
    elif tipo_periodo == 'semestre':
        semestre = request.args.get('semestre', 1, type=int)
        ano = request.args.get('ano_semestre', ano_atual, type=int)
        if semestre == 1:
            data_inicio = datetime(ano, 1, 1).date()
            data_fim = datetime(ano, 6, 30).date()
            meses_filtro = range(1, 7)
        else:
            data_inicio = datetime(ano, 7, 1).date()
            data_fim = datetime(ano, 12, 31).date()
            meses_filtro = range(7, 13)
        periodo_texto = f'{semestre}º Semestre de {ano}'
        mostrar_mensal = True
        
    elif tipo_periodo == 'personalizado':
        data_inicio_str = request.args.get('data_inicio', '')
        data_fim_str = request.args.get('data_fim', '')
        try:
            data_inicio = datetime.strptime(data_inicio_str, '%Y-%m-%d').date()
            data_fim = datetime.strptime(data_fim_str, '%Y-%m-%d').date()
        except:
            data_inicio = datetime(ano_atual, 1, 1).date()
            data_fim = datetime(ano_atual, 12, 31).date()
        periodo_texto = f'{data_inicio.strftime("%d/%m/%Y")} a {data_fim.strftime("%d/%m/%Y")}'
        mostrar_mensal = False
        ano = data_inicio.year
        meses_filtro = []
        
    else:
        ano = ano_atual
        data_inicio = datetime(ano, 1, 1).date()
        data_fim = datetime(ano, 12, 31).date()
        periodo_texto = f'Exercício de {ano}'
        mostrar_mensal = True
        meses_filtro = range(1, 13)
    
    # Construir query base
    def build_query(tipo_filtro):
        query = db.session.query(func.sum(RegistroFinanceiro.valor))
        query = query.filter(
            RegistroFinanceiro.data_registro >= data_inicio,
            RegistroFinanceiro.data_registro <= data_fim,
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
        )
        
        if tipo_filtro == 'dizimo':
            query = query.filter(RegistroFinanceiro.tipo == 'Dízimo')
        elif tipo_filtro == 'oferta':
            query = query.filter(RegistroFinanceiro.tipo.in_(['Oferta', 'Doação']))
        elif tipo_filtro == 'despesa':
            query = query.filter(RegistroFinanceiro.tipo == 'Despesa')
        
        if conta_id:
            query = query.filter(RegistroFinanceiro.conta_bancaria_id == conta_id)
        
        return query
    
    # Buscar totais gerais
    total_dizimos = build_query('dizimo').scalar() or 0
    total_ofertas = build_query('oferta').scalar() or 0
    total_despesas = build_query('despesa').scalar() or 0
    
    # Buscar dados mensais se aplicável
    dados_mensais = []
    if mostrar_mensal and meses_filtro:
        meses_nomes = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
                      'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']
        
        for mes_num in meses_filtro:
            # Construir query para cada mês
            def build_mes_query(tipo_filtro, mes):
                query = db.session.query(func.sum(RegistroFinanceiro.valor))
                query = query.filter(
                    extract('month', RegistroFinanceiro.data_registro) == mes,
                    extract('year', RegistroFinanceiro.data_registro) == ano,
                    RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
                )
                
                if tipo_filtro == 'dizimo':
                    query = query.filter(RegistroFinanceiro.tipo == 'Dízimo')
                elif tipo_filtro == 'oferta':
                    query = query.filter(RegistroFinanceiro.tipo.in_(['Oferta', 'Doação']))
                elif tipo_filtro == 'despesa':
                    query = query.filter(RegistroFinanceiro.tipo == 'Despesa')
                
                if conta_id:
                    query = query.filter(RegistroFinanceiro.conta_bancaria_id == conta_id)
                
                return query
            
            dizimos_mes = build_mes_query('dizimo', mes_num).scalar() or 0
            ofertas_mes = build_mes_query('oferta', mes_num).scalar() or 0
            despesas_mes = build_mes_query('despesa', mes_num).scalar() or 0
            
            dados_mensais.append({
                'mes': mes_num,
                'nome_mes': meses_nomes[mes_num - 1],
                'dizimos': float(dizimos_mes),
                'ofertas': float(ofertas_mes),
                'despesas': float(despesas_mes),
                'saldo': float(dizimos_mes) + float(ofertas_mes) - float(despesas_mes)
            })
    
    # Buscar detalhes se solicitado
    registros_detalhados = []
    if incluir_detalhes:
        query = RegistroFinanceiro.query.filter(
            RegistroFinanceiro.data_registro >= data_inicio,
            RegistroFinanceiro.data_registro <= data_fim,
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
        )
        
        if conta_id:
            query = query.filter(RegistroFinanceiro.conta_bancaria_id == conta_id)
        
        if tipo_registro == 'entradas':
            query = query.filter(RegistroFinanceiro.tipo.in_(['Dízimo', 'Oferta', 'Doação']))
        elif tipo_registro == 'saidas':
            query = query.filter(RegistroFinanceiro.tipo == 'Despesa')
        
        registros_detalhados = query.order_by(RegistroFinanceiro.data_registro.desc()).all()
    
    # Agrupar por categoria se solicitado
    dados_por_categoria = []
    if agrupar_categoria:
        # Entradas por tipo
        entradas_grupo = db.session.query(
            RegistroFinanceiro.tipo,
            func.sum(RegistroFinanceiro.valor)
        ).filter(
            RegistroFinanceiro.data_registro >= data_inicio,
            RegistroFinanceiro.data_registro <= data_fim,
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago']),
            RegistroFinanceiro.tipo.in_(['Dízimo', 'Oferta', 'Doação'])
        )
        if conta_id:
            entradas_grupo = entradas_grupo.filter(RegistroFinanceiro.conta_bancaria_id == conta_id)
        entradas_grupo = entradas_grupo.group_by(RegistroFinanceiro.tipo).all()
        
        for tipo, valor in entradas_grupo:
            dados_por_categoria.append({
                'categoria': tipo,
                'tipo': 'Entrada',
                'valor': float(valor or 0)
            })
        
        # Despesas por subtipo
        despesas_grupo = db.session.query(
            RegistroFinanceiro.subtipo,
            func.sum(RegistroFinanceiro.valor)
        ).filter(
            RegistroFinanceiro.data_registro >= data_inicio,
            RegistroFinanceiro.data_registro <= data_fim,
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago']),
            RegistroFinanceiro.tipo == 'Despesa'
        )
        if conta_id:
            despesas_grupo = despesas_grupo.filter(RegistroFinanceiro.conta_bancaria_id == conta_id)
        despesas_grupo = despesas_grupo.group_by(RegistroFinanceiro.subtipo).all()
        
        for subtipo, valor in despesas_grupo:
            dados_por_categoria.append({
                'categoria': subtipo or 'Outros',
                'tipo': 'Despesa',
                'valor': float(valor or 0)
            })
    
    dados = {
        'dados_mensais': dados_mensais,
        'total_dizimos': float(total_dizimos),
        'total_ofertas': float(total_ofertas),
        'total_despesas': float(total_despesas),
        'saldo': float(total_dizimos) + float(total_ofertas) - float(total_despesas),
        'mostrar_mensal': mostrar_mensal,
        'registros_detalhados': registros_detalhados,
        'dados_por_categoria': dados_por_categoria,
        'incluir_detalhes': incluir_detalhes,
        'agrupar_categoria': agrupar_categoria
    }
    
    # Configuração da igreja
    config_igreja = {
        'nome': Configuracao.obter('igreja_nome', 'Igreja'),
        'cnpj': Configuracao.obter('igreja_cnpj', ''),
        'endereco': Configuracao.obter('igreja_endereco', ''),
        'telefone': Configuracao.obter('igreja_telefone', ''),
        'email': Configuracao.obter('igreja_email', ''),
        'logo': Configuracao.obter('logo_igreja', 'uploads/config/logo_igreja.png')
    }
    
    return render_template('relatorios/impressao_financeiro.html',
                         tipo_relatorio='financeiro',
                         titulo_relatorio='Relatório Financeiro',
                         icone_relatorio='cash-stack',
                         periodo=periodo_texto,
                         ano=ano,
                         dados=dados,
                         config_igreja=config_igreja,
                         data_impressao=datetime.now())


@relatorios_bp.route('/imprimir/membros')
@login_required
def imprimir_membros():
    """Relatório de membros para impressão profissional A4"""
    ano = request.args.get('ano', datetime.now().year, type=int)
    
    # Total de membros
    total_membros = Membro.query.count()
    membros_ativos = Membro.query.filter_by(status_eclesiastico='Ativo').count()
    membros_inativos = Membro.query.filter_by(status_eclesiastico='Inativo').count()
    membros_afastados = Membro.query.filter_by(status_eclesiastico='Afastado').count()
    membros_transferidos = Membro.query.filter_by(status_eclesiastico='Transferido').count()
    
    # Por estado civil
    por_estado_civil = db.session.query(
        Membro.estado_civil,
        func.count(Membro.id)
    ).group_by(Membro.estado_civil).all()
    
    # Por cargo
    por_cargo = db.session.query(
        Membro.cargo_eclesiastico,
        func.count(Membro.id)
    ).group_by(Membro.cargo_eclesiastico).all()
    
    # Por faixa etária
    hoje = datetime.now().date()
    faixas_etarias = {
        '0-17 anos': 0,
        '18-30 anos': 0,
        '31-50 anos': 0,
        '51-70 anos': 0,
        '70+ anos': 0,
        'Não informado': 0
    }
    
    membros_com_data = Membro.query.filter(Membro.data_nascimento.isnot(None)).all()
    for m in membros_com_data:
        idade = (hoje - m.data_nascimento).days // 365
        if idade < 18:
            faixas_etarias['0-17 anos'] += 1
        elif idade <= 30:
            faixas_etarias['18-30 anos'] += 1
        elif idade <= 50:
            faixas_etarias['31-50 anos'] += 1
        elif idade <= 70:
            faixas_etarias['51-70 anos'] += 1
        else:
            faixas_etarias['70+ anos'] += 1
    
    membros_sem_data = Membro.query.filter(Membro.data_nascimento.is_(None)).count()
    faixas_etarias['Não informado'] = membros_sem_data
    
    # Novos por mês
    novos_por_mes = []
    for mes_num in range(1, 13):
        count = Membro.query.filter(
            extract('month', Membro.data_entrada) == mes_num,
            extract('year', Membro.data_entrada) == ano
        ).count()
        novos_por_mes.append({
            'mes': mes_num,
            'nome_mes': ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
                        'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'][mes_num - 1],
            'quantidade': count
        })
    
    com_carteirinha = Membro.query.filter(Membro.numero_membro.isnot(None)).count()
    batizados = Membro.query.filter(Membro.data_batismo.isnot(None)).count()
    
    dados = {
        'total_membros': total_membros,
        'membros_ativos': membros_ativos,
        'membros_inativos': membros_inativos,
        'membros_afastados': membros_afastados,
        'membros_transferidos': membros_transferidos,
        'por_estado_civil': [{'estado': e or 'Não informado', 'quantidade': q} for e, q in por_estado_civil],
        'por_cargo': [{'cargo': c or 'Não informado', 'quantidade': q} for c, q in por_cargo],
        'por_faixa_etaria': [{'faixa': k, 'quantidade': v} for k, v in faixas_etarias.items()],
        'novos_por_mes': novos_por_mes,
        'com_carteirinha': com_carteirinha,
        'batizados': batizados
    }
    
    # Configuração da igreja
    config_igreja = {
        'nome': Configuracao.obter('igreja_nome', 'Igreja'),
        'cnpj': Configuracao.obter('igreja_cnpj', ''),
        'endereco': Configuracao.obter('igreja_endereco', ''),
        'telefone': Configuracao.obter('igreja_telefone', ''),
        'email': Configuracao.obter('igreja_email', ''),
        'logo': Configuracao.obter('logo_igreja', 'uploads/config/logo_igreja.png')
    }
    
    return render_template('relatorios/impressao.html',
                         tipo_relatorio='membros',
                         titulo_relatorio='Relatório de Membros',
                         icone_relatorio='people',
                         periodo=f'Situação atual - {datetime.now().strftime("%B de %Y")}',
                         ano=ano,
                         dados=dados,
                         config_igreja=config_igreja,
                         data_impressao=datetime.now())


@relatorios_bp.route('/imprimir/eventos')
@login_required
def imprimir_eventos():
    """Relatório de eventos para impressão profissional A4"""
    ano = request.args.get('ano', datetime.now().year, type=int)
    
    # Total de eventos
    total_eventos = Evento.query.filter(
        extract('year', Evento.data_inicio) == ano
    ).count()
    
    eventos_realizados = Evento.query.filter(
        extract('year', Evento.data_inicio) == ano,
        Evento.data_inicio < datetime.now()
    ).count()
    
    eventos_futuros = Evento.query.filter(
        extract('year', Evento.data_inicio) == ano,
        Evento.data_inicio >= datetime.now()
    ).count()
    
    # Inscrições
    total_inscricoes = db.session.query(func.count(InscricaoEvento.id)).join(
        Evento, InscricaoEvento.evento_id == Evento.id
    ).filter(
        extract('year', Evento.data_inicio) == ano
    ).scalar() or 0
    
    total_arrecadado = db.session.query(func.sum(InscricaoEvento.valor_pago)).join(
        Evento, InscricaoEvento.evento_id == Evento.id
    ).filter(
        extract('year', Evento.data_inicio) == ano,
        InscricaoEvento.valor_pago.isnot(None)
    ).scalar() or 0
    
    # Por categoria
    por_categoria = db.session.query(
        Evento.categoria,
        func.count(Evento.id)
    ).filter(
        extract('year', Evento.data_inicio) == ano
    ).group_by(Evento.categoria).all()
    
    # Por mês
    eventos_por_mes = []
    for mes_num in range(1, 13):
        count = Evento.query.filter(
            extract('month', Evento.data_inicio) == mes_num,
            extract('year', Evento.data_inicio) == ano
        ).count()
        eventos_por_mes.append({
            'mes': mes_num,
            'nome_mes': ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
                        'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'][mes_num - 1],
            'quantidade': count
        })
    
    # Top eventos
    top_eventos = db.session.query(
        Evento.titulo,
        func.count(InscricaoEvento.id).label('total_inscricoes')
    ).join(
        InscricaoEvento, Evento.id == InscricaoEvento.evento_id
    ).filter(
        extract('year', Evento.data_inicio) == ano
    ).group_by(
        Evento.id, Evento.titulo
    ).order_by(
        func.count(InscricaoEvento.id).desc()
    ).limit(5).all()
    
    # Check-ins
    total_checkins = db.session.query(func.count(InscricaoEvento.id)).join(
        Evento, InscricaoEvento.evento_id == Evento.id
    ).filter(
        extract('year', Evento.data_inicio) == ano,
        InscricaoEvento.checkin == True
    ).scalar() or 0
    
    taxa_checkin = round((total_checkins / total_inscricoes) * 100, 1) if total_inscricoes > 0 else 0
    
    dados = {
        'total_eventos': total_eventos,
        'eventos_realizados': eventos_realizados,
        'eventos_futuros': eventos_futuros,
        'total_inscricoes': total_inscricoes,
        'total_arrecadado': float(total_arrecadado),
        'por_categoria': [{'categoria': c or 'Não categorizado', 'quantidade': q} for c, q in por_categoria],
        'eventos_por_mes': eventos_por_mes,
        'top_eventos': [{'titulo': t, 'inscricoes': i} for t, i in top_eventos],
        'taxa_checkin': taxa_checkin
    }
    
    # Configuração da igreja
    config_igreja = {
        'nome': Configuracao.obter('igreja_nome', 'Igreja'),
        'cnpj': Configuracao.obter('igreja_cnpj', ''),
        'endereco': Configuracao.obter('igreja_endereco', ''),
        'telefone': Configuracao.obter('igreja_telefone', ''),
        'email': Configuracao.obter('igreja_email', ''),
        'logo': Configuracao.obter('logo_igreja', 'uploads/config/logo_igreja.png')
    }
    
    return render_template('relatorios/impressao.html',
                         tipo_relatorio='eventos',
                         titulo_relatorio='Relatório de Eventos',
                         icone_relatorio='calendar-event',
                         periodo=f'Exercício de {ano}',
                         ano=ano,
                         dados=dados,
                         config_igreja=config_igreja,
                         data_impressao=datetime.now())
