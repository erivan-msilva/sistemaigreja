# 🚀 Guia de Deploy em Produção - Sistema MEVAM

## Visão Geral

Este guia cobre o deploy completo do sistema em ambiente de produção usando:
- **Servidor:** VPS/Cloud (DigitalOcean, AWS, Google Cloud, Azure, Hostinger, etc.)
- **SO:** Ubuntu 22.04 LTS
- **Servidor Web:** Nginx
- **WSGI:** Gunicorn
- **Banco de Dados:** MySQL/MariaDB
- **SSL:** Let's Encrypt (Certbot)
- **Domínio:** Seu domínio personalizado

---

## 📋 Pré-requisitos

### 1. Servidor VPS
- **Mínimo:** 2GB RAM, 1 CPU, 20GB SSD
- **Recomendado:** 4GB RAM, 2 CPU, 40GB SSD
- **Sistema Operacional:** Ubuntu 22.04 LTS

### 2. Domínio
- Registre um domínio (ex: mevambrasilia.com.br)
- Configure DNS apontando para o IP do servidor

### 3. Acesso SSH
- Acesso root ou sudo ao servidor
- Chave SSH configurada (recomendado)

---

## 🔧 PARTE 1: Configuração do Servidor

### 1.1 Conectar ao Servidor

```bash
# Windows PowerShell
ssh root@SEU_IP_DO_SERVIDOR

# Ou com usuário específico
ssh usuario@SEU_IP_DO_SERVIDOR
```

### 1.2 Atualizar Sistema

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y build-essential curl git wget
```

### 1.3 Criar Usuário para a Aplicação

```bash
# Criar usuário
sudo adduser mevam
sudo usermod -aG sudo mevam

# Trocar para o novo usuário
su - mevam
```

### 1.4 Instalar Python 3.10+

```bash
sudo apt install -y python3.10 python3.10-venv python3-pip
python3 --version  # Verificar versão
```

### 1.5 Instalar MySQL/MariaDB

```bash
sudo apt install -y mariadb-server mariadb-client
sudo mysql_secure_installation
```

**Configurar MySQL:**

```bash
sudo mysql -u root -p
```

```sql
-- Criar banco de dados
CREATE DATABASE gestaomevam_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Criar usuário
CREATE USER 'mevam_user'@'localhost' IDENTIFIED BY 'SUA_SENHA_FORTE_AQUI';

-- Conceder privilégios
GRANT ALL PRIVILEGES ON gestaomevam_db.* TO 'mevam_user'@'localhost';
FLUSH PRIVILEGES;

-- Verificar
SHOW DATABASES;
EXIT;
```

### 1.6 Instalar Nginx

```bash
sudo apt install -y nginx
sudo systemctl enable nginx
sudo systemctl start nginx
```

---

## 📦 PARTE 2: Deploy da Aplicação

### 2.1 Clonar/Transferir Código

**Opção A: Git (Recomendado)**

```bash
cd /home/mevam
git clone https://github.com/SEU_USUARIO/sistemaigreja.git
cd sistemaigreja
```

**Opção B: Upload Manual**

```bash
# No Windows (PowerShell)
scp -r C:\sistemaigreja mevam@SEU_IP:/home/mevam/

# No servidor
cd /home/mevam/sistemaigreja
```

### 2.2 Criar Ambiente Virtual

```bash
cd /home/mevam/sistemaigreja
python3 -m venv venv
source venv/bin/activate
```

### 2.3 Instalar Dependências

```bash
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn  # Adicionar Gunicorn
```

### 2.4 Configurar Variáveis de Ambiente

```bash
nano .env
```

```env
# Configuração de Produção
FLASK_APP=app.py
FLASK_ENV=production
SECRET_KEY=GERE_UMA_CHAVE_SECRETA_FORTE_AQUI_64_CARACTERES

# Banco de Dados
DATABASE_HOST=localhost
DATABASE_PORT=3306
DATABASE_USER=mevam_user
DATABASE_PASSWORD=SUA_SENHA_DO_MYSQL
DATABASE_NAME=gestaomevam_db

# Email (Gmail)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=seu_email@gmail.com
SMTP_PASSWORD=sua_senha_de_app_gmail
SMTP_FROM=MEVAM Brasília <seu_email@gmail.com>

# URL da Aplicação
APP_URL=https://mevambrasilia.com.br

# Segurança
SINGLE_SESSION=1
MAX_LOGIN_ATTEMPTS=5
LOGIN_BLOCK_TIME=15
```

**Gerar SECRET_KEY:**

```python
python3 -c "import secrets; print(secrets.token_hex(32))"
```

### 2.5 Importar Banco de Dados

```bash
# Importar estrutura
mysql -u mevam_user -p gestaomevam_db < scripts/gestaomevam_db.sql

# Ou se tiver dump atualizado
mysql -u mevam_user -p gestaomevam_db < gestaomevam_db.sql
```

### 2.6 Criar Diretórios de Upload

```bash
mkdir -p static/uploads/{membros,eventos,comprovantes,config}
chmod -R 755 static/uploads
```

### 2.7 Testar Aplicação

```bash
source venv/bin/activate
python run.py
```

**Se funcionar, pressione Ctrl+C e continue.**

---

## 🔐 PARTE 3: Configurar Gunicorn

### 3.1 Criar Arquivo de Configuração Gunicorn

```bash
nano gunicorn_config.py
```

```python
# filepath: /home/mevam/sistemaigreja/gunicorn_config.py
import multiprocessing

# Binding
bind = "127.0.0.1:8000"

# Workers
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "sync"
worker_connections = 1000
timeout = 120
keepalive = 5

# Logging
accesslog = "/home/mevam/sistemaigreja/logs/gunicorn-access.log"
errorlog = "/home/mevam/sistemaigreja/logs/gunicorn-error.log"
loglevel = "info"

# Process naming
proc_name = "mevam_sistema"

# Server mechanics
daemon = False
pidfile = "/home/mevam/sistemaigreja/gunicorn.pid"
umask = 0
user = None
group = None
tmp_upload_dir = None

# SSL
keyfile = None
certfile = None
```

### 3.2 Criar Diretório de Logs

```bash
mkdir -p /home/mevam/sistemaigreja/logs
```

### 3.3 Criar Serviço Systemd

```bash
sudo nano /etc/systemd/system/mevam.service
```

```ini
# filepath: /etc/systemd/system/mevam.service
[Unit]
Description=Sistema de Gestão MEVAM
After=network.target mysql.service

[Service]
Type=notify
User=mevam
Group=www-data
WorkingDirectory=/home/mevam/sistemaigreja
Environment="PATH=/home/mevam/sistemaigreja/venv/bin"
ExecStart=/home/mevam/sistemaigreja/venv/bin/gunicorn \
    --config /home/mevam/sistemaigreja/gunicorn_config.py \
    --bind 127.0.0.1:8000 \
    "app:create_app()"
ExecReload=/bin/kill -s HUP $MAINPID
KillMode=mixed
TimeoutStopSec=5
PrivateTmp=true
Restart=always

[Install]
WantedBy=multi-user.target
```

### 3.4 Ativar e Iniciar Serviço

```bash
sudo systemctl daemon-reload
sudo systemctl enable mevam
sudo systemctl start mevam
sudo systemctl status mevam
```

**Verificar logs se houver erro:**

```bash
sudo journalctl -u mevam -n 50 --no-pager
```

---

## 🌐 PARTE 4: Configurar Nginx

### 4.1 Criar Configuração do Site

```bash
sudo nano /etc/nginx/sites-available/mevam
```

```nginx
# filepath: /etc/nginx/sites-available/mevam
server {
    listen 80;
    server_name mevambrasilia.com.br www.mevambrasilia.com.br;

    # Logs
    access_log /var/log/nginx/mevam-access.log;
    error_log /var/log/nginx/mevam-error.log;

    # Tamanho máximo de upload (16MB)
    client_max_body_size 16M;

    # Arquivos estáticos
    location /static {
        alias /home/mevam/sistemaigreja/static;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # Proxy para Gunicorn
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
}
```

### 4.2 Ativar Site

```bash
sudo ln -s /etc/nginx/sites-available/mevam /etc/nginx/sites-enabled/
sudo nginx -t  # Testar configuração
sudo systemctl restart nginx
```

### 4.3 Configurar Firewall

```bash
sudo ufw allow 'Nginx Full'
sudo ufw allow OpenSSH
sudo ufw enable
sudo ufw status
```

**Neste ponto, você já pode acessar:** `http://SEU_IP` ou `http://mevambrasilia.com.br`

---

## 🔒 PARTE 5: Configurar SSL (HTTPS)

### 5.1 Instalar Certbot

```bash
sudo apt install -y certbot python3-certbot-nginx
```

### 5.2 Obter Certificado SSL

```bash
sudo certbot --nginx -d mevambrasilia.com.br -d www.mevambrasilia.com.br
```

**Siga as instruções:**
- Digite seu email
- Aceite os termos
- Escolha redirecionamento automático para HTTPS

### 5.3 Renovação Automática

```bash
# Testar renovação
sudo certbot renew --dry-run

# Certbot já configura cron automático
# Verificar:
sudo systemctl status certbot.timer
```

**Agora acesse:** `https://mevambrasilia.com.br` 🎉

---

## 🛡️ PARTE 6: Segurança Adicional

### 6.1 Configurar Fail2Ban (Proteção contra Brute Force)

```bash
sudo apt install -y fail2ban
sudo systemctl enable fail2ban
sudo systemctl start fail2ban
```

```bash
sudo nano /etc/fail2ban/jail.local
```

```ini
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5

[sshd]
enabled = true
port = ssh
logpath = /var/log/auth.log

[nginx-http-auth]
enabled = true
port = http,https
logpath = /var/log/nginx/mevam-error.log
```

```bash
sudo systemctl restart fail2ban
```

### 6.2 Permissões de Arquivo

```bash
cd /home/mevam/sistemaigreja
chmod -R 755 static/
chmod 600 .env
chmod 755 run.py
```

### 6.3 Backup Automático do Banco

```bash
nano ~/backup_db.sh
```

```bash
#!/bin/bash
# filepath: /home/mevam/backup_db.sh
BACKUP_DIR="/home/mevam/backups"
DATE=$(date +%Y%m%d_%H%M%S)
mkdir -p $BACKUP_DIR

mysqldump -u mevam_user -pSUA_SENHA gestaomevam_db | gzip > $BACKUP_DIR/mevam_$DATE.sql.gz

# Manter apenas últimos 7 dias
find $BACKUP_DIR -name "mevam_*.sql.gz" -mtime +7 -delete
```

```bash
chmod +x ~/backup_db.sh

# Adicionar ao cron (diário às 2h)
crontab -e
```

Adicione:
