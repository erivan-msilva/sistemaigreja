# Sistema de Eventos - Instruções de Configuração

## ✅ Sistema Completo de Eventos Implementado

### Funcionalidades Principais

1. **Gestão de Eventos**
   - Criar e editar eventos (pagos ou gratuitos)
   - Upload de imagem do evento
   - Configurar capacidade máxima
   - Link de streaming online
   - Categorias personalizadas

2. **Inscrições Públicas Seguras**
   - Página pública sem necessidade de login
   - URL única por evento (slug)
   - Validação de capacidade
   - Verificação de duplicatas por email
   - Token único de confirmação por inscrição

3. **Sistema de Pagamentos**
   - Eventos pagos ou gratuitos
   - Métodos: PIX, Transferência, Dinheiro, Cartão
   - Upload de comprovante pelos inscritos
   - Validação manual pelo administrador
   - Controle de receita total

4. **Emails Automáticos**
   - Email de confirmação após inscrição
   - Instruções de pagamento
   - Link para envio de comprovante
   - Templates HTML profissionais

5. **Relatórios e Controle**
   - Dashboard com estatísticas
   - Lista de inscritos com filtros
   - Sistema de check-in
   - Relatório para impressão
   - Controle de pagamentos

---

## 🚀 Como Usar

### 1. Criar um Evento

1. Acesse **Eventos** > **Novo Evento**
2. Preencha as informações:
   - Título e descrição
   - Data/hora e local
   - Categoria e público-alvo
   - Upload de imagem (opcional)
3. Configure as inscrições:
   - Capacidade máxima (deixe vazio para ilimitado)
   - Marque "Requer Inscrição" se necessário
   - Marque "Inscrições Abertas" para permitir inscrições
4. Configure o pagamento (se aplicável):
   - Informe o valor (R$ 0,00 = Gratuito)
   - Marque "Requer Pagamento" se for evento pago
   - Escolha o método (PIX, Transferência, etc.)
   - Informe a chave PIX se aplicável
5. Clique em **Criar Evento**

### 2. Compartilhar Link Público

1. Após criar o evento, acesse **Visualizar Evento**
2. Copie o **Link Público de Inscrição**
3. Compartilhe nas redes sociais, WhatsApp, etc.
4. Qualquer pessoa pode se inscrever sem login!

### 3. Gerenciar Inscrições

**Visualizar Inscritos:**
- Acesse o evento e veja a lista completa
- Estatísticas em tempo real (confirmadas, check-ins, pagamentos)

**Confirmar Pagamentos:**
1. Inscritos com comprovante enviado aparecem destacados
2. Clique no ícone de arquivo para ver o comprovante
3. Clique no ícone de check verde para confirmar o pagamento
4. Status muda automaticamente para "Pago"

**Fazer Check-in:**
- Na lista de inscritos, clique no ícone de check
- Check-in registra data e hora automaticamente
- Clique novamente para desfazer

### 4. Gerar Relatório

1. Acesse o evento
2. Clique em **Relatório**
3. Visualize todos os dados das inscrições
4. Clique em **Imprimir** para salvar em PDF

---

## ⚙️ Configuração de Email (IMPORTANTE!)

Para que os emails automáticos funcionem, você precisa configurar as variáveis de ambiente SMTP.

### Usando Gmail (Recomendado)

1. **Ativar Verificação em Duas Etapas**
   - Acesse: https://myaccount.google.com/security
   - Em "Como fazer login no Google", ative a "Verificação em duas etapas"

2. **Criar Senha de App**
   - Acesse: https://myaccount.google.com/apppasswords
   - Selecione "Email" como app e "Windows Computer" como dispositivo
   - Clique em "Gerar"
   - **Copie a senha de 16 caracteres gerada**

3. **Configurar no Sistema**
   - Abra o arquivo `.env` (crie se não existir, use `.env.example` como base)
   - Configure as variáveis:
   ```env
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=seu_email@gmail.com
   SMTP_PASSWORD=xxxx xxxx xxxx xxxx  # Senha de App de 16 caracteres
   SMTP_FROM=Sistema Igreja <seu_email@gmail.com>
   APP_URL=http://127.0.0.1:5000
   ```

4. **Reinicie a aplicação** para carregar as novas configurações

### Usando Outlook/Hotmail

```env
SMTP_SERVER=smtp-mail.outlook.com
SMTP_PORT=587
SMTP_USER=seu_email@outlook.com
SMTP_PASSWORD=sua_senha_normal
SMTP_FROM=Sistema Igreja <seu_email@outlook.com>
APP_URL=http://127.0.0.1:5000
```

### Testando o Envio de Email

1. Crie um evento de teste
2. Use a página pública para fazer uma inscrição
3. Verifique se o email de confirmação foi recebido
4. Se não receber, verifique:
   - Caixa de spam
   - Configurações SMTP no `.env`
   - Logs do terminal (erros de SMTP aparecem lá)

---

## 🔐 Segurança

### Medidas Implementadas

1. **Tokens Únicos**: Cada inscrição tem um token único de 64 caracteres
2. **Slug Imutável**: URL pública não pode ser alterada após criação
3. **Validação de Capacidade**: Sistema impede inscrições acima do limite
4. **Verificação de Duplicatas**: Email não pode se inscrever duas vezes
5. **Página Pública Isolada**: Não requer autenticação mas tem validações
6. **Comprovantes Seguros**: Armazenados em base64 no banco de dados

---

## 📊 Estrutura de Dados

### Tabela: eventos
- imagem_evento (TEXT)
- link_streaming (VARCHAR 255)
- slug (VARCHAR 200, UNIQUE)
- token_seguranca (VARCHAR 32)
- requer_pagamento (BOOLEAN)
- metodo_pagamento (VARCHAR 50)
- chave_pix (VARCHAR 255)

### Tabela: inscricoes_eventos
- cpf (VARCHAR 14)
- status_pagamento (ENUM: 'Pago', 'Pendente', 'Cancelado')
- comprovante_pagamento (TEXT - base64)
- valor_pago (DECIMAL 10,2)
- token_confirmacao (VARCHAR 64, UNIQUE)
- email_confirmacao_enviado (BOOLEAN)
- status_inscricao (ENUM: 'Pendente', 'Confirmada', 'Cancelada', 'Aguardando Pagamento')

---

## 🎯 Fluxo de Inscrição

### Evento Gratuito:
1. Usuário acessa link público
2. Preenche formulário
3. Recebe email de confirmação
4. Status: **Confirmada** ✅

### Evento Pago:
1. Usuário acessa link público
2. Preenche formulário
3. Recebe email com instruções de pagamento
4. Status: **Aguardando Pagamento** ⏳
5. Usuário realiza pagamento e envia comprovante
6. Admin visualiza e confirma pagamento
7. Status: **Pago** → Inscrição: **Confirmada** ✅

---

## 📁 Arquivos Criados/Modificados

### Rotas
- `c:\sistemaigreja\routes\eventos.py` (NOVO)

### Templates
- `templates/eventos/index.html` - Listagem de eventos
- `templates/eventos/formulario.html` - Criar/editar evento
- `templates/eventos/visualizar.html` - Detalhes e inscritos
- `templates/eventos/inscricao_publica.html` - Página pública de inscrição
- `templates/eventos/inscricao_sucesso.html` - Confirmação de inscrição
- `templates/eventos/inscricao_fechada.html` - Inscrições encerradas
- `templates/eventos/inscricao_lotada.html` - Evento lotado
- `templates/eventos/confirmacao.html` - Upload de comprovante
- `templates/eventos/relatorio.html` - Relatório para impressão

### Utilitários
- `utils/email_service.py` - Serviço de envio de emails

### Scripts
- `scripts/migrate_eventos.py` - Migração do banco de dados

### Banco de Dados
- ✅ Migração executada com sucesso
- ✅ Todas as colunas adicionadas

---

## 🐛 Troubleshooting

### Emails não estão sendo enviados
- Verifique as configurações SMTP no `.env`
- Teste com `scripts/test_email.py` (criar se necessário)
- Verifique logs no terminal para erros SMTP
- Gmail: certifique-se de usar senha de app, não senha normal

### Erro ao acessar página pública
- Verifique se o slug está correto
- Confirme que o evento existe no banco
- Verifique logs de erro no terminal

### Upload de imagem não funciona
- Verifique permissões da pasta `static/uploads/eventos/`
- Confirme que o formato é suportado (JPG, PNG, GIF)
- Tamanho máximo: verificar configuração do Flask

---

## ✨ Próximas Melhorias Sugeridas

1. **Exportação de Relatórios**
   - Excel (usando openpyxl)
   - PDF (usando ReportLab)

2. **QR Code para Check-in**
   - Gerar QR Code único por inscrição
   - App mobile para leitura

3. **Integração com Gateway de Pagamento**
   - Mercado Pago
   - PagSeguro
   - Stripe

4. **Notificações**
   - WhatsApp API
   - SMS para lembretes
   - Push notifications

5. **Analytics**
   - Gráficos de inscrições ao longo do tempo
   - Taxa de conversão (visualizações vs inscrições)
   - Receita por categoria de evento

---

**Sistema desenvolvido em 21/11/2025**
**Versão: 1.0.0**
