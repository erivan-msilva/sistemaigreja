# 💳 Sistema de Pagamentos - Integração Mercado Pago

Este documento descreve a arquitetura, configuração e fluxo de funcionamento do sistema de pagamentos para eventos do Sistema de Gestão MEVAM.

## 📋 Visão Geral

O sistema utiliza o **Checkout Pro** do Mercado Pago. Isso significa que o usuário é redirecionado para o ambiente seguro do Mercado Pago para finalizar a transação (Cartão, PIX, Boleto) e depois retorna ao sistema.

### Principais Funcionalidades
1. **Geração de Preferência:** Criação de link de pagamento único por inscrição.
2. **Webhooks:** Atualização automática do status da inscrição via notificação do Mercado Pago.
3. **Suporte a Localhost:** Tratamento específico para evitar erros de política de segurança (403) em ambiente de desenvolvimento.
4. **Simulação:** Rota exclusiva para testar aprovação sem realizar pagamentos reais.

---

## ⚙️ Configuração

As credenciais não ficam no código, mas sim no banco de dados para permitir alteração via painel administrativo.

**Tabela:** `configuracao_mercado_pago`
- `access_token`: Token de produção ou teste (obrigatório).
- `public_key`: Chave pública para o frontend (obrigatório).
- `ambiente`: 'sandbox' ou 'producao'.

---

## 🚀 Fluxo de Pagamento

### 1. Inscrição
O usuário preenche o formulário. Uma `InscricaoEvento` é criada com status `Pendente` e um `token_confirmacao` (16 bytes).

### 2. Redirecionamento (Checkout)
- O usuário clica em "Pagar".
- A rota `/eventos/iniciar-checkout/<token>` é chamada.
- O `MercadoPagoService` cria uma preferência de pagamento.
- O sistema redireciona o usuário para a URL do Mercado Pago (`init_point`).

### 3. Processamento
O usuário realiza o pagamento no site do Mercado Pago.

### 4. Retorno e Notificação
- **Sucesso:** O usuário é redirecionado de volta para `/eventos/pagamento/sucesso/<token>`.
- **Webhook (Background):** O Mercado Pago envia um POST para `/api/mercadopago/webhook`.
- O sistema valida o pagamento e atualiza o status da inscrição para `Confirmada` / `Pago`.

---

## 🛠️ Desenvolvimento Local (Localhost)

O Mercado Pago **bloqueia** URLs de notificação (Webhooks) que apontam para `localhost` ou `127.0.0.1`, retornando erro `403 PolicyAgent`.

### Solução Implementada
O `MercadoPagoService` detecta se a `APP_URL` é local. Se for, ele **não envia** o campo `notification_url` na criação da preferência, permitindo que o link de pagamento seja gerado sem erros, porém sem atualização automática via webhook.

### Como Testar Localmente

#### Opção A: Simulação (Recomendada para testes rápidos)
Use o botão "Simular Aprovação" na tela de pagamento.
- **Rota:** `/eventos/simular-aprovacao/<token>`
- **Ação:** Atualiza o banco de dados diretamente como "Pago" sem contatar o Mercado Pago.

#### Opção B: Ngrok (Para testar Webhooks reais)
Para receber notificações reais em sua máquina:
1. Baixe o [Ngrok](https://ngrok.com/).
2. Rode: `ngrok http 5000`
3. Copie a URL gerada (ex: `https://a1b2.ngrok.io`).
4. Atualize seu `.env`: `APP_URL=https://a1b2.ngrok.io`.
5. O sistema detectará que não é localhost e enviará o Webhook corretamente.

---

## 📂 Estrutura de Arquivos

| Arquivo | Responsabilidade |
|---------|------------------|
| `utils/mercadopago_service.py` | Lógica de comunicação com a API, criação de preferências e tratamento de erros 403. |
| `routes/eventos.py` | Rotas de interface (Checkout, Sucesso, Falha, Simulação). |
| `routes/api_eventos.py` | Endpoint do Webhook (`/api/mercadopago/webhook`). |
| `models_config.py` | Modelo `ConfiguracaoMercadoPago`. |

## ⚠️ Tratamento de Erros Comuns

**Erro:** `PA_UNAUTHORIZED_RESULT_FROM_POLICIES (403)`
- **Causa:** Tentativa de enviar `http://localhost...` como URL de notificação.
- **Correção Automática:** O serviço possui um bloco `try/catch` que remove a URL de notificação e tenta criar a preferência novamente.

**Erro:** `404 Not Found` na confirmação
- **Causa:** Token truncado no banco de dados.
- **Correção:** O tamanho do token foi ajustado para `secrets.token_urlsafe(16)` para caber nas colunas padrão.