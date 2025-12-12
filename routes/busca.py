from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import Membro, RegistroFinanceiro, Evento, Fornecedor
from extensions import db
from sqlalchemy import or_, func
from datetime import datetime

busca_bp = Blueprint('busca', __name__)

@busca_bp.route('/api/busca-global', methods=['GET'])
@login_required
def busca_global():
    """Busca global em todo o sistema"""
    query = request.args.get('q', '').strip()
    
    if len(query) < 2:
        return jsonify({'results': []})
    
    resultados = []
    
    # Buscar em Membros
    membros = Membro.query.filter(
        or_(
            Membro.nome_completo.ilike(f'%{query}%'),
            Membro.email.ilike(f'%{query}%'),
            Membro.telefone.ilike(f'%{query}%'),
            Membro.cpf.ilike(f'%{query}%')
        )
    ).limit(5).all()
    
    for membro in membros:
        resultados.append({
            'tipo': 'membro',
            'icone': 'bi-person-fill',
            'titulo': membro.nome_completo,
            'subtitulo': membro.email or membro.telefone,
            'url': f'/membros/{membro.id}',
            'badge': 'Membro',
            'badge_class': 'bg-primary'
        })
    
    # Buscar em Eventos
    eventos = Evento.query.filter(
        or_(
            Evento.titulo.ilike(f'%{query}%'),
            Evento.descricao.ilike(f'%{query}%'),
            Evento.local.ilike(f'%{query}%')
        )
    ).limit(5).all()
    
    for evento in eventos:
        resultados.append({
            'tipo': 'evento',
            'icone': 'bi-calendar-event',
            'titulo': evento.titulo,
            'subtitulo': f"{evento.data_inicio.strftime('%d/%m/%Y')} - {evento.local}" if evento.data_inicio else evento.local,
            'url': f'/eventos/{evento.id}',
            'badge': 'Evento',
            'badge_class': 'bg-warning'
        })
    
    # Buscar em Fornecedores (se admin/líder)
    if current_user.is_lider():
        fornecedores = Fornecedor.query.filter(
            or_(
                Fornecedor.nome.ilike(f'%{query}%'),
                Fornecedor.cnpj.ilike(f'%{query}%'),
                Fornecedor.cpf.ilike(f'%{query}%'),
                Fornecedor.email.ilike(f'%{query}%')
            )
        ).limit(5).all()
        
        for fornecedor in fornecedores:
            resultados.append({
                'tipo': 'fornecedor',
                'icone': 'bi-building',
                'titulo': fornecedor.nome,
                'subtitulo': fornecedor.cnpj or fornecedor.cpf,
                'url': f'/financeiro/fornecedores/{fornecedor.id}',
                'badge': 'Fornecedor',
                'badge_class': 'bg-info'
            })
        
        # Buscar em Transações Financeiras
        try:
            valor_busca = float(query.replace(',', '.'))
            transacoes = RegistroFinanceiro.query.filter(
                RegistroFinanceiro.valor == valor_busca
            ).limit(5).all()
        except:
            transacoes = RegistroFinanceiro.query.filter(
                or_(
                    RegistroFinanceiro.observacoes.ilike(f'%{query}%'),
                    RegistroFinanceiro.numero_recibo.ilike(f'%{query}%'),
                    RegistroFinanceiro.numero_documento.ilike(f'%{query}%')
                )
            ).limit(5).all()
        
        for transacao in transacoes:
            tipo_icone = 'bi-arrow-down-circle' if transacao.tipo in ['Despesa', 'Saida'] else 'bi-arrow-up-circle'
            tipo_classe = 'bg-danger' if transacao.tipo in ['Despesa', 'Saida'] else 'bg-success'
            
            resultados.append({
                'tipo': 'financeiro',
                'icone': tipo_icone,
                'titulo': f"{transacao.tipo}: R$ {transacao.valor:.2f}",
                'subtitulo': transacao.observacoes or transacao.numero_recibo or transacao.numero_documento,
                'url': '/financeiro',
                'badge': transacao.tipo,
                'badge_class': tipo_classe
            })
    
    return jsonify({
        'results': resultados[:15],  # Limitar a 15 resultados
        'total': len(resultados)
    })
