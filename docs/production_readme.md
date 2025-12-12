# Guia rápido de implantação em produção

1) Preparar ambiente
   - Crie um usuário/app dedicado no servidor.
   - Clone o repositório.
   - Crie um virtualenv e instale dependências: `pip install -r requirements.txt`.

2) Variáveis de ambiente
   - Crie um arquivo `.env` baseado em `.env.example`.
   - Certifique-se de `SECRET_KEY` e `DATABASE_URL` preenchidos (com ?charset=utf8mb4 para MySQL).

3) WSGI server
   - Linux: use gunicorn: `gunicorn -w 4 -b unix:/run/yourapp.sock run:app`
     (onde `run:app` importa app via create_app)
   - Windows: use waitress: `waitress-serve --listen=*:8000 run:app`

4) Reverse proxy (nginx) — Exemplo mínimo
   server {
       listen 80;
       server_name seudominio.com;
       return 301 https://$host$request_uri;
   }
   server {
       listen 443 ssl;
       server_name seudominio.com;
       ssl_certificate /etc/letsencrypt/live/seudominio.com/fullchain.pem;
       ssl_certificate_key /etc/letsencrypt/live/seudominio.com/privkey.pem;
       location / {
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
           proxy_pass http://unix:/run/yourapp.sock;
       }
   }

5) Systemd (exemplo)
   [Unit]
   Description=Gunicorn instance to serve gestaomevam
   After=network.target

   [Service]
   User=www-data
   Group=www-data
   WorkingDirectory=/home/usuario/sistemaigreja
   Environment="PATH=/home/usuario/venv/bin"
   ExecStart=/home/usuario/venv/bin/gunicorn --workers 4 --bind unix:/run/sistemaigreja.sock run:app

   [Install]
   WantedBy=multi-user.target

6) Segurança adicional
   - Use backups regulares e monitore logs (diretório logs/).
   - Restrinja permissões dos diretórios de upload.
   - Ative Fail2ban e regras de firewall.
   - Use HTTPS (Let's Encrypt).
   - Não exponha credenciais no git.

7) Testes pós-deploy
   - Acesse `/health` ou rotas públicas.
   - Teste login, upload e envio de e-mail (staging).
   - Verifique headers de segurança nas respostas (`Strict-Transport-Security`, `Content-Security-Policy`).

