# Guia de Deploy em Produção

## Pré-requisitos

- Python 3.9+
- MySQL/MariaDB com charset utf8mb4
- NGINX ou Apache (reverse proxy)
- Certificado SSL (Let's Encrypt recomendado)

## Passos para Deploy

### 1. Preparar Ambiente

```bash
# Criar usuário dedicado
sudo useradd -m -s /bin/bash sistemaigreja
sudo su - sistemaigreja

# Clonar repositório
git clone <seu-repo> /home/sistemaigreja/app
cd /home/sistemaigreja/app

# Criar virtualenv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configurar Variáveis de Ambiente

```bash
cp .env.example .env
nano .env  # Editar com valores reais
```

**IMPORTANTE:** Gere SECRET_KEY seguro:
```python
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 3. Configurar Database

```sql
CREATE DATABASE gestaomevam_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
GRANT ALL ON gestaomevam_db.* TO 'user'@'localhost' IDENTIFIED BY 'password';
FLUSH PRIVILEGES;
```

No `.env`:
```
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/gestaomevam_db?charset=utf8mb4
```

### 4. Gunicorn (WSGI Server)

```bash
# Instalar
pip install gunicorn

# Testar
gunicorn -w 4 -b 127.0.0.1:8000 run:app

# Criar systemd service
sudo nano /etc/systemd/system/sistemaigreja.service
```

**Conteúdo do service:**
```ini
[Unit]
Description=Sistema Igreja MEVAM
After=network.target

[Service]
User=sistemaigreja
Group=sistemaigreja
WorkingDirectory=/home/sistemaigreja/app
Environment="PATH=/home/sistemaigreja/app/venv/bin"
ExecStart=/home/sistemaigreja/app/venv/bin/gunicorn --workers 4 --bind unix:/run/sistemaigreja.sock run:app

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable sistemaigreja
sudo systemctl start sistemaigreja
```

### 5. NGINX (Reverse Proxy)

```nginx
# /etc/nginx/sites-available/sistemaigreja
server {
    listen 80;
    server_name seudominio.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name seudominio.com;

    ssl_certificate /etc/letsencrypt/live/seudominio.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/seudominio.com/privkey.pem;

    client_max_body_size 16M;

    location / {
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_pass http://unix:/run/sistemaigreja.sock;
    }

    location /static {
        alias /home/sistemaigreja/app/static;
        expires 30d;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/sistemaigreja /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 6. Let's Encrypt (SSL)

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d seudominio.com
```

## Checklist de Segurança

- [ ] SECRET_KEY aleatório e seguro
- [ ] DATABASE_URL com credenciais fortes
- [ ] SESSION_COOKIE_SECURE=1
- [ ] Firewall configurado (UFW/iptables)
- [ ] Backups automáticos do banco
- [ ] Logs monitorados
- [ ] HTTPS obrigatório
- [ ] Headers de segurança ativos

## Manutenção

```bash
# Ver logs
sudo journalctl -u sistemaigreja -f

# Reiniciar aplicação
sudo systemctl restart sistemaigreja

# Atualizar código
cd /home/sistemaigreja/app
git pull
source venv/bin/activate
pip install -r requirements.txt --upgrade
sudo systemctl restart sistemaigreja
```

## Troubleshooting

### BuildError: 'dashboard' vs 'dashboard.index'

Execute o script de correção:
```bash
python scripts/fix_dashboard_urls.py
```

### Erro de charset MySQL

Garanta `?charset=utf8mb4` na DATABASE_URL.

### Static files não carregam

Verifique permissões:
```bash
sudo chown -R sistemaigreja:www-data /home/sistemaigreja/app/static
chmod -R 755 /home/sistemaigreja/app/static
```
