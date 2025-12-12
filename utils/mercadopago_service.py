import mercadopago
import os
from models_config import ConfiguracaoMercadoPago

class MercadoPagoService:
    """Serviço de integração com Mercado Pago"""
    
    def __init__(self):
        self.config = ConfiguracaoMercadoPago.get_config()
        if not self.config:
            raise Exception("Configuração do Mercado Pago não encontrada no banco de dados")
        
        self.sdk = mercadopago.SDK(self.config.access_token)

    def criar_preferencia_pagamento(self, inscricao, evento):
        """
        Cria uma preferência de pagamento no Mercado Pago
        
        Args:
            inscricao: Objeto Inscricao
            evento: Objeto Evento
            
        Returns:
            dict com preference_id e init_point (URL de pagamento)
        """
        if not self.sdk:
            raise Exception("Mercado Pago não configurado")
        
        # URL base da aplicação
        base_url = os.getenv('APP_URL', 'http://localhost:5000')
        
        # Webhook URL
        notification_url = f"{base_url}/api/mercadopago/webhook"
        
        # IMPORTANTE: Mercado Pago bloqueia webhooks para localhost/127.0.0.1
        # Se estiver em ambiente de desenvolvimento local, removemos a notification_url
        # para evitar o erro "PA_UNAUTHORIZED_RESULT_FROM_POLICIES"
        if 'localhost' in base_url or '127.0.0.1' in base_url:
            print(f"⚠️ AMBIENTE LOCAL DETECTADO: Webhook desabilitado para evitar erro 403 do Mercado Pago.")
            notification_url = None

        # Dados da preferência de pagamento
        preference_data = {
            "items": [
                {
                    "id": str(evento.id),
                    "title": f"Inscrição: {evento.titulo}",
                    "description": f"Inscrição para {inscricao.nome_completo}",
                    "quantity": 1,
                    "currency_id": "BRL",
                    "unit_price": float(evento.valor_inscricao)
                }
            ],
            "payer": {
                "name": inscricao.nome_completo.split()[0],
                "surname": " ".join(inscricao.nome_completo.split()[1:]) if " " in inscricao.nome_completo else "Participante",
                "email": inscricao.email,
                "phone": {
                    "area_code": inscricao.telefone[:2] if inscricao.telefone and len(inscricao.telefone) >= 10 else "11",
                    "number": inscricao.telefone[2:] if inscricao.telefone and len(inscricao.telefone) >= 10 else "999999999"
                },
                "identification": {
                    "type": "CPF",
                    "number": inscricao.cpf.replace('.', '').replace('-', '') if inscricao.cpf else ""
                }
            },
            "back_urls": {
                "success": f"{base_url}/eventos/pagamento/sucesso/{inscricao.token_confirmacao}",
                "failure": f"{base_url}/eventos/pagamento/falha/{inscricao.token_confirmacao}",
                "pending": f"{base_url}/eventos/pagamento/pendente/{inscricao.token_confirmacao}"
            },
            "auto_return": "approved",
            "external_reference": str(inscricao.id),
            "statement_descriptor": "MEVAM",
            "binary_mode": True  # Requer aprovação instantânea
        }

        # Adicionar notification_url apenas se for válida (não localhost)
        if notification_url:
            preference_data["notification_url"] = notification_url

        # Criar preferência
        preference_response = self.sdk.preference().create(preference_data)
        
        # RETRY AUTOMÁTICO: Se der erro 403 (Política de Segurança) e tivermos enviado URL de notificação,
        # tentamos novamente sem a URL (assumindo que é um bloqueio de localhost/IP local não detectado antes)
        if preference_response["status"] == 403 and "notification_url" in preference_data:
            print(f"⚠️ Erro 403 do Mercado Pago detectado. Tentando criar preferência sem Webhook...")
            del preference_data["notification_url"]
            preference_response = self.sdk.preference().create(preference_data)
        
        if preference_response["status"] not in [200, 201]:
            error_detail = preference_response.get("response", {})
            raise Exception(f"Erro ao criar preferência: {preference_response['status']} - {error_detail}")

        response = preference_response["response"]
        
        # Retorna URLs de redirecionamento e ID
        return {
            "preference_id": response.get("id"),
            "init_point": response.get("init_point"),           # Link para produção
            "sandbox_init_point": response.get("sandbox_init_point") # Link para testes
        }

    def consultar_pagamento(self, payment_id):
        """
        Consulta status de um pagamento
        
        Args:
            payment_id: ID do pagamento no Mercado Pago
            
        Returns:
            dict com dados do pagamento
        """
        if not self.sdk:
            raise Exception("Mercado Pago não configurado")
        
        payment_response = self.sdk.payment().get(payment_id)
        
        if payment_response["status"] != 200:
            raise Exception("Erro ao consultar pagamento")
            
        return payment_response["response"]

    def processar_webhook(self, data):
        """
        Processa notificação de webhook do Mercado Pago
        
        Args:
            data: Dados recebidos do webhook
            
        Returns:
            dict com status do processamento
        """
        if not self.sdk:
            raise Exception("Mercado Pago não configurado")
        
        # Verifica se é notificação de pagamento
        if data.get("type") == "payment" or data.get("topic") == "payment":
            payment_id = data.get("data", {}).get("id")
            if not payment_id:
                # Tenta pegar do query param se vier diferente
                payment_id = data.get("id")
                
            if payment_id:
                return self.consultar_pagamento(payment_id)
        
        return None
