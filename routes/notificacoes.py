from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from models_notificacao import Notificacao
from extensions import db

notificacoes_bp = Blueprint('notificacoes', __name__)


@notificacoes_bp.route('/api/notificacoes', methods=['GET'])
@login_required
def listar_notificacoes():
    """Lista todas as notificações do usuário atual"""
    limite = request.args.get('limite', 10, type=int)
    apenas_nao_lidas = request.args.get('nao_lidas', 'false') == 'true'
    
    query = Notificacao.query.filter_by(usuario_id=current_user.id)
    
    if apenas_nao_lidas:
        query = query.filter_by(lida=False)
    
    notificacoes = query.order_by(Notificacao.created_at.desc()).limit(limite).all()
    
    return jsonify({
        'notificacoes': [n.to_dict() for n in notificacoes],
        'total': query.count(),
        'nao_lidas': Notificacao.query.filter_by(usuario_id=current_user.id, lida=False).count()
    })


@notificacoes_bp.route('/api/notificacoes/contador', methods=['GET'])
@login_required
def contador_nao_lidas():
    """Retorna apenas o contador de notificações não lidas"""
    count = Notificacao.query.filter_by(usuario_id=current_user.id, lida=False).count()
    return jsonify({'nao_lidas': count})


@notificacoes_bp.route('/api/notificacoes/<int:id>/marcar-lida', methods=['POST'])
@login_required
def marcar_como_lida(id):
    """Marca uma notificação como lida"""
    notificacao = Notificacao.query.filter_by(id=id, usuario_id=current_user.id).first_or_404()
    notificacao.marcar_como_lida()
    
    return jsonify({
        'success': True,
        'nao_lidas': Notificacao.query.filter_by(usuario_id=current_user.id, lida=False).count()
    })


@notificacoes_bp.route('/api/notificacoes/marcar-todas-lidas', methods=['POST'])
@login_required
def marcar_todas_lidas():
    """Marca todas as notificações como lidas"""
    from datetime import datetime
    
    Notificacao.query.filter_by(usuario_id=current_user.id, lida=False).update({
        'lida': True,
        'data_leitura': datetime.utcnow()
    })
    db.session.commit()
    
    return jsonify({'success': True, 'nao_lidas': 0})


@notificacoes_bp.route('/api/notificacoes/<int:id>', methods=['DELETE'])
@login_required
def deletar_notificacao(id):
    """Deleta uma notificação"""
    notificacao = Notificacao.query.filter_by(id=id, usuario_id=current_user.id).first_or_404()
    db.session.delete(notificacao)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'nao_lidas': Notificacao.query.filter_by(usuario_id=current_user.id, lida=False).count()
    })


@notificacoes_bp.route('/api/notificacoes/limpar-lidas', methods=['POST'])
@login_required
def limpar_notificacoes_lidas():
    """Remove todas as notificações já lidas"""
    Notificacao.query.filter_by(usuario_id=current_user.id, lida=True).delete()
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Notificações lidas removidas'})
