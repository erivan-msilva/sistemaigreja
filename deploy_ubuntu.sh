#!/bin/bash

# Script de Deploy Automático - Sistema de Gestão de Igreja
# Uso: ./deploy_ubuntu.sh seu_usuario seu_dominio sua_senha_db

if [ $# -ne 3 ]; then
    echo "Uso: ./deploy_ubuntu.sh seu_usuario seu_dominio sua_senha_db"
    echo "Exemplo: ./deploy_ubuntu.sh ubuntu meusite.com.br senha123"
    exit 1
fi

USUARIO=$1
DOMINIO=$2
SENHA_DB=$3
HOME_DIR="/home/$USUARIO"
APP_DIR="$HOME_DIR/sistemaigreja"

echo "=========================================="
echo "Deploy Automático - Sistema de Igreja"
echo "=========================================="
echo "Usuário: $USUARIO"
echo "Domínio: $DOMINIO"
echo "Pasta App: $APP_DIR"
echo ""

# Cores para output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

echo_error() {
    echo -e "${RED}✗ $1${NC}"
}

echo_info() {
    echo -e "${YELLOW}→ $1${NC}"
}

# Função para executar comandos com verificação
run_cmd() {
    echo_info "$1"
    eval "$2"
    if [ $? -eq 0 ]; then
        echo_success "Concluído"
    else
        echo_error "Falha em: $1"
        exit 1
    fi
}

# ========== PASSO 1: ATUALIZAR SISTEMA ==========
echo ""
echo "PASSO 1: Atualizando sistema..."
run_cmd "Atualizando pacotes" "sudo apt update && sudo apt upgrade -y"

# ========== PASSO 2: INSTALAR DEPENDÊNCIAS ==========
echo ""
echo "PASSO 2: Instalando dependências..."
run_cmd "Instalando pacotes do sistema" "sudo apt install -y python3-pip python3-venv mysql-server mysql-client nginx git build-essential libssl-dev libffi-dev python3-dev supervisor curl"

# ========== PASSO 3: CLONAR/PREPARAR APP ==========
echo ""
echo "PASSO 3: Preparando aplicação..."

if [ ! -d "$APP_DIR" ]; then
    echo_info "Criando diretório de aplicação"
    mkdir -p "$APP_DIR"
    echo_success "Diretório criado"
else
    echo_success "Diretório já existe"
fi

# ========== PASSO 4: CRIAR VIRTUALENV ==========
echo ""
echo "PASSO 4: Criando virtualenv Python..."
run_cmd "Criando venv" "cd $APP_DIR && python3 -m venv venv"
run_cmd "Atualizando pip" "cd $APP_DIR && source venv/bin/activate && pip install --upgrade pip"

# ========== PASSO 5: INSTALAR DEPENDÊNCIAS PYTHON ==========
echo ""
echo "PASSO 5: Instalando dependências Python..."

if [ ! -f "$APP_DIR/requirements.txt" ]; then
    echo_error "Arquivo requirements.txt não encontrado em $APP_DIR"
    echo_info "Por favor, coloque o arquivo requirements.txt na pasta antes de executar este script"
    exit 1
fi

run_cmd "Instalando requirements" "cd $APP_DIR && source venv/bin/activate && pip install -r requirements.txt && pip install gunicorn"

# ========== PASSO 6: CONFIGURAR BANCO DE DADOS ==========
echo ""
echo "PASSO 6: Configurando banco de dados MySQL..."

echo_info "Criando usuário e banco de dados MySQL"
sudo mysql << EOF
CREATE USER IF NOT EXISTS 'iglesia'@'localhost' IDENTIFIED BY '$SENHA_DB';
CREATE DATABASE IF NOT EXISTS gestaomevam_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
GRANT ALL PRIVILEGES ON gestaomevam_db.* TO 'iglesia'@'localhost';
FLUSH PRIVILEGES;
EOF

if [ $? -eq 0 ]; then
    echo_success "Banco de dados criado/verificado"
else
    echo_error "Falha ao criar banco de dados"
    exit 1
fi

# ========== PASSO 7: CRIAR ARQUIVO .env ==========
echo ""
echo "PASSO 7: Criando arquivo .env..."

ENV_FILE="$APP_DIR/.env"
SECRET_KEY=$(openssl rand -base64 32)

cat > "$ENV_FILE" << EOF
# Configurações Flask
FLASK_ENV=production
SECRET_KEY=$SECRET_KEY
DEBUG=False

# Banco de Dados
DATABASE_HOST=127.0.0.1
DATABASE_PORT=3306
DATABASE_USER=iglesia
DATABASE_PASSWORD=$SENHA_DB
DATABASE_NAME=gestaomevam_db

# Configurações de Upload
MAX_CONTENT_LENGTH=16777216
UPLOAD_FOLDER=static/uploads
EOF

echo_success "Arquivo .env criado com SECRET_KEY aleatória"

# ========== PASSO 8: CRIAR PASTA DE LOGS ==========
echo ""
echo "PASSO 8: Criando pastas necessárias..."
run_cmd "Criando pasta de logs" "mkdir -p $APP_DIR/logs"
run_cmd "Criando pasta de uploads" "mkdir -p $APP_DIR/static/uploads"
run_cmd "Criando pasta de uploads/config" "mkdir -p $APP_DIR/static/uploads/config"

# ========== PASSO 9: CRIAR ARQUIVO WSGI ==========
echo ""
echo "PASSO 9: Criando arquivo wsgi.py..."

cat > "$APP_DIR/wsgi.py" << 'EOF'
import os
from app import create_app

env = os.environ.get('FLASK_ENV', 'production')
app = create_app()

if __name__ == "__main__":
    app.run()
EOF

echo_success "Arquivo wsgi.py criado"

# ========== PASSO 10: CRIAR CONFIG GUNICORN ==========
echo ""
echo "PASSO 10: Criando configuração Gunicorn..."

cat > "$APP_DIR/gunicorn_config.py" << 'EOF'
import multiprocessing

bind = "127.0.0.1:8000"
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "sync"
timeout = 30
accesslog = "/home/seu_usuario/sistemaigreja/logs/access.log"
errorlog = "/home/seu_usuario/sistemaigreja/logs/error.log"
loglevel = "info"
EOF

# Atualizar caminho do usuário
sed -i "s|seu_usuario|$USUARIO|g" "$APP_DIR/gunicorn_config.py"
echo_success "Arquivo gunicorn_config.py criado"

# ========== PASSO 11: CONFIGURAR SUPERVISOR ==========
echo ""
echo "PASSO 11: Configurando Supervisor..."

SUPERVISOR_CONF="/etc/supervisor/conf.d/sistemaigreja.conf"

sudo tee "$SUPERVISOR_CONF" > /dev/null << EOF
[program:sistemaigreja]
directory=$APP_DIR
command=$APP_DIR/venv/bin/gunicorn \
    --config gunicorn_config.py \
    --bind 127.0.0.1:8000 \
    wsgi:app

user=$USUARIO
autostart=true
autorestart=true
stopasgroup=true
killasgroup=true
stdout_logfile=$APP_DIR/logs/supervisor.log
stderr_logfile=$APP_DIR/logs/supervisor_err.log
EOF

run_cmd "Iniciando Supervisor" "sudo systemctl start supervisor"
run_cmd "Ativando Supervisor na inicialização" "sudo systemctl enable supervisor"
run_cmd "Recarregando configuração Supervisor" "sudo supervisorctl reread && sudo supervisorctl update"
run_cmd "Iniciando sistemaigreja" "sudo supervisorctl start sistemaigreja"

# ========== PASSO 12: CONFIGURAR NGINX ==========
echo ""
echo "PASSO 12: Configurando Nginx..."

NGINX_CONF="/etc/nginx/sites-available/sistemaigreja"

sudo tee "$NGINX_CONF" > /dev/null << EOF
server {
    listen 80;
    server_name $DOMINIO www.$DOMINIO;
    client_max_body_size 20M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    location /static/ {
        alias $APP_DIR/static/;
        expires 30d;
    }
}
EOF

run_cmd "Criando symlink Nginx" "sudo ln -sf $NGINX_CONF /etc/nginx/sites-enabled/"
run_cmd "Removendo configuração padrão" "sudo rm -f /etc/nginx/sites-enabled/default"
run_cmd "Testando configuração Nginx" "sudo nginx -t"
run_cmd "Reiniciando Nginx" "sudo systemctl restart nginx"

# ========== PASSO 13: CONFIGURAR PERMISSÕES ==========
echo ""
echo "PASSO 13: Configurando permissões..."
run_cmd "Ajustando proprietário" "sudo chown -R $USUARIO:$USUARIO $APP_DIR"
run_cmd "Ajustando permissões" "sudo chmod -R 755 $APP_DIR"

# ========== PASSO 14: CONFIGURAR FIREWALL ==========
echo ""
echo "PASSO 14: Configurando firewall..."
run_cmd "Liberando SSH" "sudo ufw allow 22/tcp"
run_cmd "Liberando HTTP" "sudo ufw allow 80/tcp"
run_cmd "Liberando HTTPS" "sudo ufw allow 443/tcp"
run_cmd "Ativando firewall" "sudo ufw enable"

# ========== PASSO 15: INSTALAR CERTBOT (SSL) ==========
echo ""
echo "PASSO 15: Instalando Certbot para SSL..."
run_cmd "Instalando Certbot" "sudo apt install -y certbot python3-certbot-nginx"

# ========== RESUMO FINAL ==========
echo ""
echo "=========================================="
echo -e "${GREEN}DEPLOY COMPLETADO COM SUCESSO!${NC}"
echo "=========================================="
echo ""
echo "Informações da Instalação:"
echo "  Usuário: $USUARIO"
echo "  Domínio: $DOMINIO"
echo "  Pasta da App: $APP_DIR"
echo "  Banco de Dados: gestaomevam_db"
echo "  Usuário DB: iglesia"
echo ""
echo "Próximos Passos:"
echo "1. Importe o banco de dados SQL (se tiver arquivo):"
echo "   mysql -u iglesia -p gestaomevam_db < seu_arquivo.sql"
echo ""
echo "2. Configure SSL Let's Encrypt:"
echo "   sudo certbot --nginx -d $DOMINIO -d www.$DOMINIO"
echo ""
echo "3. Acesse sua aplicação:"
echo "   http://$DOMINIO"
echo ""
echo "Comandos Úteis:"
echo "  Ver status: sudo supervisorctl status sistemaigreja"
echo "  Ver logs: tail -f $APP_DIR/logs/error.log"
echo "  Reiniciar: sudo supervisorctl restart sistemaigreja"
echo "  Nginx logs: sudo tail -f /var/log/nginx/error.log"
echo ""
