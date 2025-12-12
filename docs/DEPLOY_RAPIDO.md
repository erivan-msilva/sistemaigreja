# 🚀 DEPLOYMENT NO UBUNTU - GUIA RÁPIDO

## ⚡ Instalação em 3 Passos

### Passo 1: Preparar o servidor Ubuntu
```bash
ssh seu_usuario@seu_servidor.com
cd ~
```

### Passo 2: Baixar e executar script automático
```bash
# Clonar repositório (ou copiar os arquivos)
git clone https://seu_repo.git sistemaigreja
cd sistemaigreja

# Executar script de deploy (adapte os valores)
chmod +x ../deploy_ubuntu.sh
../deploy_ubuntu.sh seu_usuario seu_dominio.com.br sua_senha_mysql
```

### Passo 3: Configurar SSL (HTTPS)
```bash
sudo certbot --nginx -d seu_dominio.com.br -d www.seu_dominio.com.br
```

**Pronto!** 🎉 Sua aplicação está rodando em `https://seu_dominio.com.br`

---

## 📋 Checklist Pré-Deploy

Antes de executar o script:
- [ ] Ter acesso SSH ao servidor Ubuntu
- [ ] Ter domínio apontado para o servidor
- [ ] Ter arquivo `requirements.txt` pronto
- [ ] Ter arquivo SQL de backup do banco (opcional mas recomendado)
- [ ] Copiar todos os arquivos da aplicação

---

## 🔧 Configuração Manual Passo-a-Passo

Se preferir fazer manualmente:

### 1. SSH no servidor
```bash
ssh seu_usuario@seu_servidor.com
```

### 2. Instalar dependências
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv mysql-server nginx git supervisor
```

### 3. Clonar aplicação
```bash
git clone https://seu_repo.git sistemaigreja
cd sistemaigreja
```

### 4. Criar ambiente Python
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install gunicorn
```

### 5. Configurar banco de dados
```bash
sudo mysql
```

Cole no prompt MySQL:
```sql
CREATE USER 'iglesia'@'localhost' IDENTIFIED BY 'sua_senha_aqui';
CREATE DATABASE gestaomevam_db CHARACTER SET utf8mb4;
GRANT ALL ON gestaomevam_db.* TO 'iglesia'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### 6. Criar arquivo .env
```bash
nano .env
```

Cole:
```env
FLASK_ENV=production
SECRET_KEY=gerar_chave_aleatoria_aqui
DATABASE_HOST=127.0.0.1
DATABASE_USER=iglesia
DATABASE_PASSWORD=sua_senha_aqui
DATABASE_NAME=gestaomevam_db
```

### 7. Testar com Gunicorn
```bash
source venv/bin/activate
gunicorn --bind 127.0.0.1:8000 wsgi:app
```

Se funcionar, pressione Ctrl+C

### 8. Configurar Supervisor
```bash
sudo nano /etc/supervisor/conf.d/sistemaigreja.conf
```

Cole (adapte caminho):
```ini
[program:sistemaigreja]
directory=/home/seu_usuario/sistemaigreja
command=/home/seu_usuario/sistemaigreja/venv/bin/gunicorn --bind 127.0.0.1:8000 wsgi:app
user=seu_usuario
autostart=true
autorestart=true
```

Ative:
```bash
sudo systemctl restart supervisor
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start sistemaigreja
```

### 9. Configurar Nginx
```bash
sudo nano /etc/nginx/sites-available/sistemaigreja
```

Cole (adapte domínio):
```nginx
server {
    listen 80;
    server_name seu_dominio.com.br;
    client_max_body_size 20M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /static/ {
        alias /home/seu_usuario/sistemaigreja/static/;
    }
}
```

Ative:
```bash
sudo ln -s /etc/nginx/sites-available/sistemaigreja /etc/nginx/sites-enabled/
sudo rm /etc/nginx/sites-enabled/default
sudo systemctl restart nginx
```

### 10. SSL Let's Encrypt
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d seu_dominio.com.br -d www.seu_dominio.com.br
```

---

## 📊 Verificar Status

```bash
# Status da aplicação
sudo supervisorctl status sistemaigreja

# Ver logs
tail -f ~/sistemaigreja/logs/error.log

# Testar acesso
curl http://127.0.0.1:8000

# Ver status Nginx
sudo systemctl status nginx
```

---

## 🔄 Atualizar Aplicação (Deploy Frequente)

```bash
cd ~/sistemaigreja
git pull origin main
source venv/bin/activate
pip install -r requirements.txt
sudo supervisorctl restart sistemaigreja
```

---

## 🆘 Problemas Comuns

### Erro: "Connection refused"
```bash
# Reiniciar aplicação
sudo supervisorctl restart sistemaigreja

# Ver logs
tail -f ~/sistemaigreja/logs/error.log
```

### Erro: "502 Bad Gateway"
```bash
# Verificar Nginx
sudo nginx -t
sudo systemctl restart nginx

# Verificar Supervisor
sudo supervisorctl status sistemaigreja
```

### Erro: "Permissão negada"
```bash
# Corrigir permissões
sudo chown -R seu_usuario:seu_usuario ~/sistemaigreja
chmod -R 755 ~/sistemaigreja
```

### Erro: "Banco não conecta"
```bash
# Testar conexão MySQL
mysql -u iglesia -p -h 127.0.0.1 gestaomevam_db

# Verificar credenciais
cat ~/sistemaigreja/.env | grep DATABASE
```

---

## 📞 Contatos e Suporte

Para mais informações, veja arquivo `DEPLOY_UBUNTU.md` completo com:
- Configuração de backup automático
- Monitoramento do servidor
- Renovação automática de SSL
- Troubleshooting avançado

---

## ✅ Resumo Rápido

| Passo | Comando |
|-------|---------|
| **SSH** | `ssh seu_usuario@servidor` |
| **Clone** | `git clone url sistemaigreja && cd sistemaigreja` |
| **Venv** | `python3 -m venv venv && source venv/bin/activate` |
| **Deps** | `pip install -r requirements.txt gunicorn` |
| **DB** | `sudo mysql < criar_banco.sql` |
| **Env** | `nano .env` (editar credenciais) |
| **Deploy** | `sudo supervisorctl restart sistemaigreja` |
| **SSL** | `sudo certbot --nginx -d seu_dominio.com.br` |
| **Pronto** | Abrir browser em `https://seu_dominio.com.br` |

---

**Sucesso no deploy! 🚀**
