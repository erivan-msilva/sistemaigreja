from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from models import Membro, Evento, RegistroFinanceiro, Usuario
from extensions import db
from sqlalchemy import or_, func
from datetime import datetime

api_bp = Blueprint('api', __name__)


@api_bp.route('/busca-global', methods=['GET'])
@login_required
def busca_global():
    """
    Busca global no sistema (membros, eventos, transações)
    Query params: q (termo de busca)
    """
    termo = request.args.get('q', '').strip()
    
    if len(termo) < 2:
        return jsonify({'results': []})
    
    resultados = []
    termo_like = f'%{termo}%'
    
    # ========== BUSCAR MEMBROS ==========
    membros = Membro.query.filter(
        or_(
            Membro.nome_completo.ilike(termo_like),
            Membro.cpf.ilike(termo_like),
            Membro.email.ilike(termo_like),
            Membro.telefone.ilike(termo_like)
        )
    ).limit(5).all()
    
    for membro in membros:
        resultados.append({
            'tipo': 'membro',
            'icone': 'person-fill',
            'cor': '#6366f1',
            'titulo': membro.nome_completo,
            'subtitulo': f'{membro.status_eclesiastico} • {membro.telefone or "Sem telefone"}',
            'url': f'/membros/visualizar/{membro.id}'
        })
    
    # ========== BUSCAR EVENTOS ==========
    eventos = Evento.query.filter(
        or_(
            Evento.titulo.ilike(termo_like),
            Evento.local.ilike(termo_like)
        )
    ).order_by(Evento.data_inicio.desc()).limit(5).all()
    
    for evento in eventos:
        resultados.append({
            'tipo': 'evento',
            'icone': 'calendar-event-fill',
            'cor': '#10b981',
            'titulo': evento.titulo,
            'subtitulo': f'{evento.data_inicio.strftime("%d/%m/%Y")} • {evento.local}',
            'url': f'/eventos/visualizar/{evento.id}'
        })
    
    # ========== BUSCAR TRANSAÇÕES FINANCEIRAS ==========
    transacoes = RegistroFinanceiro.query.filter(
        or_(
            RegistroFinanceiro.numero_recibo.ilike(termo_like),
            RegistroFinanceiro.observacoes.ilike(termo_like)
        )
    ).order_by(RegistroFinanceiro.created_at.desc()).limit(5).all()
    
    for transacao in transacoes:
        resultados.append({
            'tipo': 'financeiro',
            'icone': 'cash-stack',
            'cor': '#f59e0b',
            'titulo': f'{transacao.tipo} - {transacao.numero_recibo or "#" + str(transacao.id)}',
            'subtitulo': f'R$ {float(transacao.valor):,.2f} • {transacao.data_registro.strftime("%d/%m/%Y")}',
            'url': f'/financeiro/visualizar/{transacao.id}'
        })
    
    return jsonify({
        'results': resultados[:15],  # Limita a 15 resultados totais
        'total': len(resultados)
    })
