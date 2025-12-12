from flask import Blueprint, request, jsonify
from extensions import db
from models import InscricaoEvento  # Mudar de Inscricao para InscricaoEvento

# Import opcional do MercadoPago
try:
    from utils.mercadopago_service import MercadoPagoService
    MERCADOPAGO_AVAILABLE = True
except ImportError:
    MERCADOPAGO_AVAILABLE = False

from datetime import datetime

api_bp = Blueprint('api', __name__, url_prefix='/api')

@api_bp.route('/mercadopago/webhook', methods=['POST'])
def mercadopago_webhook():
    """Webhook para notificações do Mercado Pago"""
    if not MERCADOPAGO_AVAILABLE:
        return jsonify({'error': 'MercadoPago não disponível'}), 503
        
    try:
        data = request.get_json()
        print(f"Webhook recebido: {data}")
        
        mp_service = MercadoPagoService()
        resultado = mp_service.processar_webhook(data)
        
        if resultado:
            inscricao_id = int(resultado['external_reference'])
            inscricao = InscricaoEvento.query.get(inscricao_id)  # Usar InscricaoEvento
            
            if inscricao:
                inscricao.mp_payment_id = resultado['payment_id']
                inscricao.mp_status = resultado['status']
                inscricao.mp_status_detail = resultado['status_detail']
                inscricao.mp_payment_type = resultado['payment_type']
                inscricao.valor_pago = resultado['transaction_amount']
                
                if resultado['status'] == 'approved':
                    inscricao.status_inscricao = 'Confirmada'  # Usar valor do Enum
                    inscricao.status_pagamento = 'Pago'
                    inscricao.data_pagamento = datetime.utcnow()
                    print(f"Pagamento aprovado para inscrição #{inscricao_id}")
                
                elif resultado['status'] == 'rejected':
                    inscricao.status_pagamento = 'Cancelado'
                    print(f"Pagamento rejeitado para inscrição #{inscricao_id}")
                
                elif resultado['status'] == 'pending':
                    inscricao.status_pagamento = 'Pendente'
                    print(f"Pagamento pendente para inscrição #{inscricao_id}")
                
                db.session.commit()
                print(f"Inscrição #{inscricao_id} atualizada com sucesso")
            else:
                print(f"Inscrição #{inscricao_id} não encontrada")
        
        return jsonify({"status": "ok"}), 200
        
    except Exception as e:
        print(f"Erro no webhook: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@api_bp.route('/eventos/consultar-pagamento/<int:inscricao_id>', methods=['GET'])
def consultar_pagamento(inscricao_id):
    """Consulta status do pagamento de uma inscrição"""
    try:
        inscricao = InscricaoEvento.query.get_or_404(inscricao_id)  # Usar InscricaoEvento
        
        if not inscricao.mp_payment_id:
            return jsonify({
                "status": "not_found",
                "message": "Pagamento não encontrado"
            }), 404
        
        mp_service = MercadoPagoService()
        payment_info = mp_service.consultar_pagamento(inscricao.mp_payment_id)
        
        return jsonify({
            "status": "ok",
            "payment": {
                "id": payment_info.get('id'),
                "status": payment_info.get('status'),
                "status_detail": payment_info.get('status_detail'),
                "payment_type": payment_info.get('payment_type_id'),
                "amount": payment_info.get('transaction_amount')
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500
