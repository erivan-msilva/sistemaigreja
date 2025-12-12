# Guia Completo: Hospedando no Ubuntu Server

## 📋 Pré-requisitos

- Ubuntu Server 20.04+ (LTS recomendado)
- Acesso SSH ao servidor
- Domínio apontado para o servidor (opcional)
- Conhecimento básico de terminal Linux

## 🔧 Passo 1: Preparar o Servidor Ubuntu

### 1.1 Atualizar o sistema
```bash
sudo apt update
sudo apt upgrade -y
```

### 1.2 Instalar dependências do sistema
```bash
sudo apt install -y \
    python3-pip \
    python3-venv \
    mysql-server \
    mysql-client \
    nginx \
    git \
    build-essential \
    libssl-dev \
    libffi-dev \
    python3-dev \
    supervisor
```

### 1.3 Instalar Node.js (opcional, para ferramentas frontend)
```bash
curl -sL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs
```

---

## 📦 Passo 2: Clonar e Configurar a Aplicação

### 2.1 Clonar o repositório
```bash
cd /home/seu_usuario
git clone https://seu-repositorio.git sistemaigreja
cd sistemaigreja
```

**OU** (se estiver movendo arquivos manualmente):
```bash
scp -r C:\sistemaigreja/* seu_usuario@seu_servidor:/home/seu_usuario/sistemaigreja/
```

### 2.2 Criar virtualenv e instalar dependências Python
```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn
```

---

## 🗄️ Passo 3: Configurar Banco de Dados MySQL

### 3.1 Criar usuário e banco de dados
```bash
sudo mysql -u root
```

Dentro do MySQL:
```sql
CREATE USER 'iglesia'@'localhost' IDENTIFIED BY 'senha_super_segura_aqui';
CREATE DATABASE gestaomevam_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
GRANT ALL PRIVILEGES ON gestaomevam_db.* TO 'iglesia'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### 3.2 Importar schema do banco (se tiver arquivo SQL)
```bash
mysql -u iglesia -p gestaomevam_db < gestaomevam_db.sql
```

---

## ⚙️ Passo 4: Configurar Variáveis de Ambiente

### 4.1 Criar arquivo .env na pasta da aplicação
```bash
cd /home/seu_usuario/sistemaigreja
nano .env
```

Copie e adapte:
```env
# Configurações Flask
FLASK_ENV=production
SECRET_KEY=gerar-chave-aleatoria-super-segura-aqui
DEBUG=False

# Banco de Dados
DATABASE_HOST=127.0.0.1
DATABASE_PORT=3306
DATABASE_USER=iglesia
DATABASE_PASSWORD=senha_super_segura_aqui
DATABASE_NAME=gestaomevam_db

# Email (opcional)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=seu_email@gmail.com
MAIL_PASSWORD=sua_senha_app

# Configurações de Upload
MAX_CONTENT_LENGTH=16777216
UPLOAD_FOLDER=static/uploads

# MercadoPago (opcional)
MERCADOPAGO_ACCESS_TOKEN=seu_token_aqui
```

**Salve:** Ctrl+O, Enter, Ctrl+X

---

## 🚀 Passo 5: Configurar Gunicorn e Supervisor

### 5.1 Criar arquivo de configuração do Gunicorn
```bash
nano /home/seu_usuario/sistemaigreja/gunicorn_config.py
```

Cole:
```python
import multiprocessing

bind = "127.0.0.1:8000"
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "sync"
timeout = 30
accesslog = "/home/seu_usuario/sistemaigreja/logs/access.log"
errorlog = "/home/seu_usuario/sistemaigreja/logs/error.log"
loglevel = "info"
```

### 5.2 Criar pasta de logs
```bash
mkdir -p /home/seu_usuario/sistemaigreja/logs
```

### 5.3 Criar arquivo de configuração do Supervisor
```bash
sudo nano /etc/supervisor/conf.d/sistemaigreja.conf
```

Cole:
```ini
[program:sistemaigreja]
directory=/home/seu_usuario/sistemaigreja
command=/home/seu_usuario/sistemaigreja/venv/bin/gunicorn \
    --config gunicorn_config.py \
    --bind 127.0.0.1:8000 \
    wsgi:app

user=seu_usuario
autostart=true
autorestart=true
stopasgroup=true
killasgroup=true
stdout_logfile=/home/seu_usuario/sistemaigreja/logs/supervisor.log
stderr_logfile=/home/seu_usuario/sistemaigreja/logs/supervisor_err.log
```

### 5.4 Ativar e iniciar Supervisor
```bash
sudo systemctl start supervisor
sudo systemctl enable supervisor
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start sistemaigreja
```

---

## 🌐 Passo 6: Configurar Nginx como Proxy Reverso

### 6.1 Criar arquivo de configuração Nginx
```bash
sudo nano /etc/nginx/sites-available/sistemaigreja
```

Cole (adapte o domínio):
```nginx
server {
    listen 80;
    server_name seu_dominio.com.br www.seu_dominio.com.br;
    client_max_body_size 20M;

    # Redirecionar HTTP para HTTPS (descomente após SSL)
    # return 301 https://$server_name$request_uri;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeout
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    location /static/ {
        alias /home/seu_usuario/sistemaigreja/static/;
        expires 30d;
    }
}
```

### 6.2 Ativar o site
```bash
sudo ln -s /etc/nginx/sites-available/sistemaigreja /etc/nginx/sites-enabled/
sudo rm /etc/nginx/sites-enabled/default
```

### 6.3 Testar e reiniciar Nginx
```bash
sudo nginx -t
sudo systemctl restart nginx
```

---

## 🔒 Passo 7: Configurar SSL com Let's Encrypt (HTTPS)

### 7.1 Instalar Certbot
```bash
sudo apt install -y certbot python3-certbot-nginx
```

### 7.2 Gerar certificado
```bash
sudo certbot certonly --nginx -d seu_dominio.com.br -d www.seu_dominio.com.br
```

### 7.3 Atualizar configuração Nginx para HTTPS
```bash
sudo nano /etc/nginx/sites-available/sistemaigreja
```

Atualize para:
```nginx
server {
    listen 80;
    server_name seu_dominio.com.br www.seu_dominio.com.br;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name seu_dominio.com.br www.seu_dominio.com.br;
    client_max_body_size 20M;

    ssl_certificate /etc/letsencrypt/live/seu_dominio.com.br/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/seu_dominio.com.br/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    location /static/ {
        alias /home/seu_usuario/sistemaigreja/static/;
        expires 30d;
    }
}
```

### 7.4 Renovação automática de certificado
```bash
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

---

## 🗂️ Passo 8: Estrutura de Diretórios Final

```
/home/seu_usuario/sistemaigreja/
├── venv/                      # Virtualenv
├── static/
│   ├── uploads/
│   │   ├── membros/
│   │   ├── comprovantes/
│   │   ├── config/
│   │   └── eventos/
│   ├── css/
│   ├── js/
│   └── vendor/
├── templates/
├── routes/
├── models.py
├── models_config.py
├── models_endereco.py
├── models_notificacao.py
├── models_seguranca.py
├── extensions.py
├── app.py
├── run.py
├── config.py
├── wsgi.py              # ← Criar este arquivo
├── gunicorn_config.py
├── requirements.txt
├── .env
├── logs/                # ← Criar esta pasta
└── docs/
```

---

## 📝 Passo 9: Criar arquivo wsgi.py

```bash
nano /home/seu_usuario/sistemaigreja/wsgi.py
```

Cole:
```python
import os
from app import create_app

# Detectar ambiente
env = os.environ.get('FLASK_ENV', 'production')

# Criar aplicação
app = create_app()

if __name__ == "__main__":
    app.run()
```

---

## 🧪 Passo 10: Testar a Aplicação

### 10.1 Testar Gunicorn localmente
```bash
cd /home/seu_usuario/sistemaigreja
source venv/bin/activate
gunicorn --bind 127.0.0.1:8000 wsgi:app
```

### 10.2 Verificar status do Supervisor
```bash
sudo supervisorctl status sistemaigreja
```

### 10.3 Ver logs
```bash
tail -f /home/seu_usuario/sistemaigreja/logs/error.log
tail -f /home/seu_usuario/sistemaigreja/logs/supervisor_err.log
```

---

## 🔄 Passo 11: Atualizar Aplicação (Deploy)

### Script de atualização (criar `deploy.sh`):
```bash
#!/bin/bash

cd /home/seu_usuario/sistemaigreja
git pull origin main
source venv/bin/activate
pip install -r requirements.txt
sudo supervisorctl restart sistemaigreja
echo "Deploy concluído!"
```

Permissão de execução:
```bash
chmod +x deploy.sh
```

Executar:
```bash
./deploy.sh
```

---

## ⚠️ Passo 12: Manutenção e Segurança

### 12.1 Backup automático do banco
```bash
crontab -e
```

Adicione:
```cron
0 2 * * * mysqldump -u iglesia -psenha_aqui gestaomevam_db > /home/seu_usuario/backups/backup_$(date +\%Y\%m\%d).sql
```

### 12.2 Permissões corretas
```bash
sudo chown -R seu_usuario:seu_usuario /home/seu_usuario/sistemaigreja
chmod 755 /home/seu_usuario/sistemaigreja
chmod -R 755 /home/seu_usuario/sistemaigreja/static
```

### 12.3 Firewall
```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

### 12.4 Monitoramento
```bash
# Ver uso de CPU e memória
htop

# Ver logs em tempo real
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

---

## 🆘 Troubleshooting

### Erro: "Permission denied"
```bash
sudo chown seu_usuario:seu_usuario /home/seu_usuario/sistemaigreja -R
```

### Erro: "Connection refused"
```bash
# Verificar se Gunicorn está rodando
sudo supervisorctl status sistemaigreja

# Reiniciar
sudo supervisorctl restart sistemaigreja
```

### Erro: "Bad Gateway"
```bash
# Verificar logs
tail -f /home/seu_usuario/sistemaigreja/logs/error.log

# Reiniciar Nginx
sudo systemctl restart nginx
```

### Banco de dados não conecta
```bash
# Testar conexão
mysql -u iglesia -p -h 127.0.0.1 gestaomevam_db

# Verificar credenciais em .env
cat /home/seu_usuario/sistemaigreja/.env | grep DATABASE
```

---

## 📞 Resumo de Comandos Úteis

```bash
# Status da aplicação
sudo supervisorctl status sistemaigreja

# Reiniciar aplicação
sudo supervisorctl restart sistemaigreja

# Ver logs
tail -f /home/seu_usuario/sistemaigreja/logs/error.log
tail -f /home/seu_usuario/sistemaigreja/logs/access.log

# Reiniciar Nginx
sudo systemctl restart nginx

# Verificar certificado SSL
sudo certbot certificates

# Renovar certificado manualmente
sudo certbot renew

# Status do sistema
sudo systemctl status supervisor
sudo systemctl status nginx
sudo systemctl status mysql

# Atualizar aplicação
cd /home/seu_usuario/sistemaigreja && git pull && sudo supervisorctl restart sistemaigreja
```

---

## 🎯 Checklist Final

- [ ] Ubuntu atualizado
- [ ] Dependências instaladas
- [ ] Python venv criado
- [ ] Banco de dados configurado
- [ ] Arquivo .env criado com credenciais
- [ ] Gunicorn instalado
- [ ] Supervisor configurado
- [ ] Nginx configurado
- [ ] SSL Let's Encrypt ativo
- [ ] Aplicação acessível via https://seu_dominio.com.br
- [ ] Logs funcionando corretamente
- [ ] Backup automático configurado

---

## 📞 Precisa de ajuda?

Se encontrar problemas:
1. Verifique os logs (Passo 10.3)
2. Teste a conexão com banco (Troubleshooting)
3. Reinicie os serviços (Resumo de Comandos)
4. Verifique permissões de arquivo (Passo 12.2)

Sucesso no deploy! 🚀
