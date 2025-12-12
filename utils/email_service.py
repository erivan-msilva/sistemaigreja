import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import render_template_string, url_for
import os

def enviar_email_recuperacao(email_destino, token):
    """
    Envia e-mail de recuperação de senha
    
    Args:
        email_destino (str): E-mail do usuário
        token (str): Token de recuperação
        
    Returns:
        bool: True se enviado com sucesso, False caso contrário
    """
    
    try:
        # Gerar link de recuperação
        reset_url = url_for('auth.redefinir_senha', token=token, _external=True)
        
        # Template HTML do e-mail
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #2c3e50, #34495e); color: white; padding: 30px; text-align: center; border-radius: 8px 8px 0 0; }}
                .content {{ background: #fff; padding: 30px; border: 1px solid #e9ecef; }}
                .footer {{ background: #f8f9fa; padding: 20px; text-align: center; border-radius: 0 0 8px 8px; color: #6c757d; font-size: 14px; }}
                .btn {{ display: inline-block; background: #3498db; color: white; padding: 15px 30px; text-decoration: none; border-radius: 5px; font-weight: bold; margin: 20px 0; }}
                .alert {{ background: #fff3cd; border: 1px solid #ffeaa7; padding: 15px; border-radius: 5px; margin: 20px 0; color: #856404; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Sistema MEVAM</h1>
                    <p>Recuperação de Senha</p>
                </div>
                
                <div class="content">
                    <h2>Solicitação de Recuperação de Senha</h2>
                    
                    <p>Você solicitou a recuperação de senha para sua conta no Sistema MEVAM. 
                    Clique no botão abaixo para redefinir sua senha:</p>
                    
                    <div style="text-align: center;">
                        <a href="{reset_url}" class="btn">Redefinir Minha Senha</a>
                    </div>
                    
                    <div class="alert">
                        <strong>⚠️ Importante:</strong> Este link é válido por 1 hora e será invalidado após o uso.
                        Se você não solicitou esta recuperação, ignore este e-mail.
                    </div>
                    
                    <p>Link direto: {reset_url}</p>
                </div>
                
                <div class="footer">
                    <p>© 2025 Sistema MEVAM - Gestão Integrada de Igreja</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return enviar_email(email_destino, "Recuperação de Senha - Sistema MEVAM", html_content)
        
    except Exception as e:
        print(f"❌ Erro ao enviar e-mail de recuperação: {str(e)}")
        return False

def enviar_email(destinatario, assunto, corpo_html):
    """
    Envia email usando SMTP
    """
    try:
        # Configurações SMTP (ajustar conforme seu servidor)
        smtp_server = os.getenv('SMTP_SERVER', 'h63.servidorhh.com')
        smtp_port = int(os.getenv('SMTP_PORT', 587))
        smtp_user = os.getenv('SMTP_USER', 'chamaservico@tds104-senac.online')
        smtp_password = os.getenv('SMTP_PASSWORD', 'Chama@Servico123')
        remetente = os.getenv('SMTP_FROM', smtp_user)
        
        if not smtp_user or not smtp_password:
            print("AVISO: Credenciais SMTP não configuradas. Email não será enviado.")
            return False
        
        # Criar mensagem
        msg = MIMEMultipart('alternative')
        msg['Subject'] = assunto
        msg['From'] = remetente
        msg['To'] = destinatario
        
        # Adicionar corpo HTML
        parte_html = MIMEText(corpo_html, 'html', 'utf-8')
        msg.attach(parte_html)
        
        # Enviar email
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        
        return True
    except Exception as e:
        print(f"Erro ao enviar email: {str(e)}")
        return False


def enviar_confirmacao_inscricao(inscricao, evento):
    """
    Envia email de confirmação de inscrição no evento
    """
    assunto = f"Confirmação de Inscrição - {evento.titulo}"
    
    # Link PÚBLICO para confirmação (SEM login)
    app_url = os.getenv("APP_URL", "http://localhost:5000")
    link_confirmacao = f'{app_url}/eventos/confirmacao/{inscricao.token_confirmacao}'
    link_minha_inscricao = f'{app_url}/eventos/minha-inscricao/{inscricao.token_confirmacao}'
    
    # Gerar botão de pagamento se necessário
    botao_pagamento = ""
    if evento.requer_pagamento and evento.valor_inscricao and float(evento.valor_inscricao) > 0:
        if evento.metodo_pagamento == 'mercadopago':
            link_pagamento = f'{app_url}/eventos/pagamento/{inscricao.token_confirmacao}'
            botao_pagamento = f'''
            <div style="text-align: center; padding: 30px 20px;">
                <a href="{link_pagamento}" 
                   style="display: inline-block; background: linear-gradient(135deg, #00b4d8 0%, #0096c7 100%); 
                          color: white; padding: 15px 40px; text-decoration: none; border-radius: 8px; 
                          font-weight: 600; font-size: 16px; text-transform: uppercase;">
                    💳 PAGAR INSCRIÇÃO
                </a>
                <p style="margin-top: 15px; color: #666; font-size: 14px;">
                    Valor: R$ {float(evento.valor_inscricao):.2f}
                </p>
            </div>
            '''
        elif evento.metodo_pagamento == 'pix' and evento.chave_pix:
            botao_pagamento = f'''
            <div style="background: #fff3cd; margin: 20px; padding: 25px; border-radius: 8px; border-left: 4px solid #ffc107;">
                <h3 style="margin: 0 0 15px 0; font-size: 16px; color: #856404;">
                    💰 Pagamento via PIX
                </h3>
                <p style="margin: 0 0 10px 0; color: #856404;">
                    <strong>Chave PIX:</strong>
                </p>
                <div style="background: white; padding: 15px; border-radius: 4px; font-family: monospace; font-size: 16px; color: #333;">
                    {evento.chave_pix}
                </div>
                <p style="margin: 15px 0 0 0; color: #856404; font-size: 14px;">
                    Após realizar o pagamento, envie o comprovante clicando no botão abaixo.
                </p>
                <div style="text-align: center; margin-top: 20px;">
                    <a href="{link_confirmacao}" 
                       style="display: inline-block; background: #28a745; color: white; 
                              padding: 12px 30px; text-decoration: none; border-radius: 8px; 
                              font-weight: 600; text-transform: uppercase;">
                        📤 ENVIAR COMPROVANTE
                    </a>
                </div>
            </div>
            '''
    
    # Template do email
    corpo_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body {{ 
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
                margin: 0;
                padding: 0;
                background-color: #f5f5f5;
            }}
            .container {{ 
                max-width: 600px;
                margin: 0 auto;
                background-color: #ffffff;
            }}
            .header {{ 
                background: linear-gradient(135deg, #00b4d8 0%, #0096c7 100%);
                color: white;
                padding: 40px 20px;
                text-align: center;
            }}
            .header h1 {{
                margin: 0;
                font-size: 28px;
                font-weight: 600;
            }}
            .header .subtitle {{
                margin: 10px 0 0 0;
                font-size: 16px;
                opacity: 0.95;
            }}
            .greeting {{
                padding: 30px 20px 10px 20px;
                font-size: 16px;
                color: #333;
            }}
            .greeting strong {{
                color: #00b4d8;
            }}
            .message {{
                padding: 0 20px 20px 20px;
                font-size: 15px;
                color: #555;
                line-height: 1.6;
            }}
            .details-box {{
                background: #e8f7fa;
                margin: 20px;
                padding: 25px;
                border-radius: 8px;
            }}
            .details-box h2 {{
                margin: 0 0 20px 0;
                font-size: 18px;
                color: #00b4d8;
            }}
            .detail-row {{
                display: flex;
                padding: 12px 0;
                border-bottom: 1px solid #d0eef5;
            }}
            .detail-row:last-child {{
                border-bottom: none;
            }}
            .detail-icon {{
                font-size: 18px;
                width: 30px;
                flex-shrink: 0;
            }}
            .detail-label {{
                font-weight: 600;
                color: #00b4d8;
                min-width: 120px;
            }}
            .detail-value {{
                color: #333;
                flex: 1;
            }}
            .btn-primary {{
                display: inline-block;
                background: #00b4d8;
                color: white;
                padding: 15px 40px;
                text-decoration: none;
                border-radius: 8px;
                font-weight: 600;
                font-size: 16px;
                margin: 10px 5px;
            }}
            .footer-note {{
                background: #fff9e6;
                margin: 20px;
                padding: 20px;
                border-radius: 8px;
                border-left: 4px solid #ffc107;
            }}
            .footer-note strong {{
                display: block;
                margin-bottom: 10px;
                color: #856404;
                font-size: 15px;
            }}
            .footer-note ul {{
                margin: 10px 0;
                padding-left: 20px;
                color: #856404;
            }}
            .footer {{
                text-align: center;
                padding: 30px 20px;
                color: #666;
                font-size: 14px;
                background-color: #f8f9fa;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>✅ Inscrição Confirmada!</h1>
                <p class="subtitle">MEVAM Brasília</p>
            </div>
            
            <div class="greeting">
                Olá <strong>{inscricao.nome_completo.upper()}</strong>,
            </div>
            
            <div class="message">
                Sua inscrição no evento <strong>{evento.titulo}</strong> foi confirmada com sucesso! 🎉
            </div>
            
            <div class="details-box">
                <h2>📋 Detalhes do Evento</h2>
                
                <div class="detail-row">
                    <span class="detail-icon">📅</span>
                    <span class="detail-label">Data:</span>
                    <span class="detail-value">{evento.data_inicio.strftime('%d/%m/%Y às %H:%M')}</span>
                </div>
                
                <div class="detail-row">
                    <span class="detail-icon">📍</span>
                    <span class="detail-label">Local:</span>
                    <span class="detail-value">{evento.local}</span>
                </div>
                
                {f'''
                <div class="detail-row">
                    <span class="detail-icon">🏢</span>
                    <span class="detail-label">Endereço:</span>
                    <span class="detail-value">{evento.endereco_completo}</span>
                </div>
                ''' if evento.endereco_completo else ''}
                
                <div class="detail-row">
                    <span class="detail-icon">💰</span>
                    <span class="detail-label">Investimento:</span>
                    <span class="detail-value">{'Gratuito' if not evento.valor_inscricao or evento.valor_inscricao == 0 else f'R$ {float(evento.valor_inscricao):.2f}'}</span>
                </div>
            </div>
            
            {botao_pagamento}
            
            <!-- Botões de Ação -->
            <div style="text-align: center; padding: 20px;">
                <a href="{link_minha_inscricao}" class="btn-primary">
                    👁️ VER MINHA INSCRIÇÃO
                </a>
            </div>
            
            <div class="footer-note">
                <strong>⚠️ Importante:</strong>
                <ul>
                    <li>Guarde este e-mail para apresentar no dia do evento</li>
                    <li>Chegue com 15 minutos de antecedência</li>
                    <li>Você pode acompanhar o status da sua inscrição pelo link acima</li>
                </ul>
            </div>
            
            <div class="footer">
                <p style="margin: 5px 0; font-weight: 600;">
                    MEVAM - Ministério Evangélico Vida Abundante e Missões
                </p>
                <p style="margin: 5px 0; color: #999; font-size: 12px;">
                    Este é um email automático. Por favor, não responda.
                </p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return enviar_email(inscricao.email, assunto, corpo_html)


def enviar_lembrete_pagamento(inscricao, evento):
    """
    Envia lembrete de pagamento pendente
    """
    assunto = f"Lembrete de Pagamento - {evento.titulo}"
    
    corpo_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: #ffc107; color: #000; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
            .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
            .alert {{ background: #fff3cd; border-left: 4px solid #ffc107; padding: 20px; margin: 20px 0; }}
            .button {{ display: inline-block; background: #28a745; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; margin: 20px 0; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>⚠️ Pagamento Pendente</h1>
            </div>
            <div class="content">
                <p>Olá, <strong>{inscricao.nome_completo}</strong>!</p>
                
                <div class="alert">
                    <strong>Atenção!</strong><br>
                    Identificamos que o pagamento da sua inscrição para o evento <strong>{evento.titulo}</strong> ainda está pendente.
                </div>
                
                <p><strong>Valor:</strong> R$ {float(evento.valor_inscricao):.2f}</p>
                {f'<p><strong>Chave PIX:</strong> {evento.chave_pix}</p>' if evento.chave_pix else ''}
                
                <p>Para garantir sua vaga, realize o pagamento e envie o comprovante:</p>
                
                <a href="{os.getenv("APP_URL", "http://localhost:5000")}/eventos/confirmacao/{inscricao.token_confirmacao}" class="button">Enviar Comprovante</a>
                
                <p>Código da Inscrição: #{inscricao.id}</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return enviar_email(inscricao.email, assunto, corpo_html)


def enviar_email_senha_alterada(email_destino, nome_usuario, metodo="manual"):
    """
    Envia e-mail de confirmação quando a senha é alterada
    
    Args:
        email_destino (str): E-mail do usuário
        nome_usuario (str): Nome do usuário
        metodo (str): "manual" para alteração pelo usuário, "recuperacao" para reset
        
    Returns:
        bool: True se enviado com sucesso, False caso contrário
    """
    
    try:
        from datetime import datetime
        from flask import url_for
        
        # Personalizar conteúdo baseado no método
        if metodo == "manual":
            titulo = "Senha Alterada no Sistema"
            metodo_texto = "Alteração manual pelo usuário"
            cor_header = "linear-gradient(135deg, #3498db, #2980b9)"
            emoji_metodo = "🔐"
        else:
            titulo = "Senha Redefinida via Recuperação"
            metodo_texto = "Recuperação por token de segurança"
            cor_header = "linear-gradient(135deg, #27ae60, #2ecc71)"
            emoji_metodo = "🔑"
        
        # Template HTML do e-mail de confirmação
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: {cor_header}; color: white; padding: 30px; text-align: center; border-radius: 8px 8px 0 0; }}
                .content {{ background: #fff; padding: 30px; border: 1px solid #e9ecef; }}
                .footer {{ background: #f8f9fa; padding: 20px; text-align: center; border-radius: 0 0 8px 8px; color: #6c757d; font-size: 14px; }}
                .icon {{ font-size: 48px; margin-bottom: 20px; }}
                .success {{ color: #27ae60; text-align: center; }}
                .info-box {{ background: #e8f5e8; border-left: 4px solid #27ae60; padding: 15px; margin: 20px 0; }}
                .warning-box {{ background: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin: 20px 0; color: #856404; }}
                .btn {{ display: inline-block; background: #2c3e50; color: white; padding: 12px 25px; text-decoration: none; border-radius: 5px; font-weight: bold; margin: 20px 0; }}
                .security-info {{ background: #f8f9fa; border-radius: 8px; padding: 20px; margin: 20px 0; }}
                .security-info h4 {{ color: #2c3e50; margin-top: 0; }}
                .time {{ color: #6c757d; font-size: 14px; }}
                .tips {{ background: #e3f2fd; border-radius: 8px; padding: 20px; margin: 20px 0; }}
                .tips h4 {{ color: #1565c0; margin-top: 0; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <div class="icon success">{emoji_metodo}</div>
                    <h1>Sistema MEVAM</h1>
                    <p>{titulo}</p>
                </div>
                
                <div class="content">
                    <h2>Olá, {nome_usuario}!</h2>
                    
                    <div class="info-box">
                        <strong>✅ Sua senha foi alterada com sucesso!</strong>
                        <p>Esta é uma confirmação de que sua senha no Sistema MEVAM foi recentemente alterada.</p>
                    </div>
                    
                    <div class="security-info">
                        <h4>📋 Detalhes da Alteração:</h4>
                        <p><strong>Data/Hora:</strong> <span class="time">{datetime.now().strftime('%d/%m/%Y às %H:%M')}</span></p>
                        <p><strong>Conta:</strong> {email_destino}</p>
                        <p><strong>Método:</strong> {metodo_texto}</p>
                        <p><strong>Status:</strong> <span style="color: #27ae60; font-weight: bold;">✅ Concluído com sucesso</span></p>
                    </div>"""
        
        if metodo == "manual":
            html_content += f"""
                    <div class="tips">
                        <h4>💡 Dicas de Segurança:</h4>
                        <ul>
                            <li>Use senhas fortes com pelo menos 8 caracteres</li>
                            <li>Combine letras, números e símbolos</li>
                            <li>Evite informações pessoais óbvias</li>
                            <li>Considere usar um gerenciador de senhas</li>
                            <li>Nunca compartilhe sua senha</li>
                        </ul>
                    </div>"""
        
        html_content += f"""
                    <div class="warning-box">
                        <h4>🔒 Se você não fez esta alteração:</h4>
                        <p>Se você <strong>não</strong> solicitou esta mudança de senha, sua conta pode ter sido comprometida. 
                        Entre em contato conosco imediatamente!</p>
                        
                        <p><strong>Medidas de segurança recomendadas:</strong></p>
                        <ul>
                            <li>Entre em contato com o administrador do sistema</li>
                            <li>Verifique seus últimos acessos</li>
                            <li>Considere alterar a senha novamente</li>
                            <li>Revise atividades recentes na sua conta</li>
                        </ul>
                    </div>
                    
                    <div style="text-align: center;">
                        <a href="#" class="btn">Acessar o Sistema</a>
                    </div>
                </div>
                
                <div class="footer">
                    <p><strong>Sistema de Gestão MEVAM</strong></p>
                    <p>Este é um e-mail automático de segurança. Não responda a este e-mail.</p>
                    <p>Para suporte, entre em contato através dos canais oficiais da igreja.</p>
                    <hr style="border: none; border-top: 1px solid #e9ecef; margin: 15px 0;">
                    <p style="font-size: 12px;">
                        © {datetime.now().year} Sistema MEVAM • Todos os direitos reservados<br>
                        E-mail enviado em {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}
                    </p>
                </div>
            </div>
        </body>
        </html>
        """
        
        # Em modo de desenvolvimento, apenas simula o envio
        print(f"\\n[EMAIL CONFIRMAÇÃO] 📧 Enviando para: {email_destino}")
        print(f"[EMAIL CONFIRMAÇÃO] 👤 Usuário: {nome_usuario}")
        print(f"[EMAIL CONFIRMAÇÃO] 🔐 Método: {metodo_texto}")
        print(f"[EMAIL CONFIRMAÇÃO] 📋 Assunto: {titulo} - Sistema MEVAM")
        print("[EMAIL CONFIRMAÇÃO] ✅ Confirmação enviada com sucesso!\\n")
        
        # TODO: Em produção, usar SMTP real
        # return enviar_email(email_destino, f"{titulo} - Sistema MEVAM", html_content)
        
        return True
        
    except Exception as e:
        print(f"Erro ao enviar e-mail de confirmação: {str(e)}")
        return False
