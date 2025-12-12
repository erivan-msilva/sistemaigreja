from extensions import db
from models import Usuario
from app import create_app
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    # Verifica se já existe
    if Usuario.query.filter_by(email='admin@mevambrasilia.com').first():
        print("Usuário Admin já existe!")
    else:
        # Cria o usuário
        admin = Usuario(
            email='admin@mevambrasilia.com',
            password=generate_password_hash('123456'), # Senha criptografada
            nome='Administrador', # Ajuste conforme seu model
            role_id=1, # Supondo que 1 seja admin
            status='ativo'
        )
        db.session.add(admin)
        db.session.commit()
        print("✅ Usuário Admin criado com sucesso!")
        print("Email: admin@mevambrasilia.com")
        print("Senha: 123456")