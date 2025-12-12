# Sistema de Gestão de Igreja MEVAM

Sistema completo de gestão de igreja desenvolvido em Python com Flask.

## Funcionalidades

### 📊 Dashboard
- Visão geral com métricas importantes
- Gráficos financeiros dos últimos 6 meses
- Próximos eventos
- Aniversariantes do mês

### 👥 Gestão de Membros
- Cadastro completo de membros
- Histórico de atividades
- Status eclesiástico
- Vínculos familiares
- Upload de fotos

### 💰 Gestão Financeira
- Controle de dízimos, ofertas e doações
- Registro de despesas
- Relatórios mensais e anuais
- Metas financeiras
- Múltiplas formas de pagamento

### 🏠 Células
- Gestão de células (pequenos grupos)
- Controle de líderes e membros
- Registro de encontros
- Relatórios de frequência

### 📅 Eventos
- Criação e gerenciamento de eventos
- Sistema de inscrições
- Check-in de participantes
- Controle de capacidade

### 🎤 Ministérios
- Gestão de ministérios
- Escalas de serviço
- Controle de líderes

### 📚 Cursos
- Plataforma de cursos (EAD básico)
- Módulos e aulas
- Acompanhamento de progresso

## Instalação

### 1. Pré-requisitos
- Python 3.8 ou superior
- MySQL ou MariaDB
- pip (gerenciador de pacotes Python)

### 2. Clone o repositório ou use os arquivos fornecidos

### 3. Crie um ambiente virtual
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 4. Instale as dependências
```powershell
pip install -r requirements.txt
```

### 5. Configure o banco de dados
- Importe o arquivo `gestaomevam_db.txt.sql` no MySQL
- Copie `.env.example` para `.env` e ajuste as configurações:

```
cp .env.example .env
```

Edite o arquivo `.env` com suas configurações:
```
FLASK_APP=app.py
FLASK_ENV=development
SECRET_KEY=sua-chave-secreta-aqui
DATABASE_HOST=localhost
DATABASE_USER=root
DATABASE_PASSWORD=sua_senha
DATABASE_NAME=gestaomevam_db
```

### 6. Execute a aplicação
```powershell
python app.py
```

A aplicação estará disponível em: `http://localhost:5000`

## Primeiro Acesso

### Criar o primeiro usuário administrador

Execute o Python interativo para criar o primeiro usuário:

```powershell
python
```

Então execute:

```python
from app import create_app, db
from models import Usuario

app = create_app()
with app.app_context():
    admin = Usuario(
        nome='Administrador',
        email='admin@mevambrasilia.com',
        perfil='Administrador',
        ativo=True
    )
    admin.set_password('admin123')  # Altere esta senha!
    db.session.add(admin)
    db.session.commit()
    print('Usuário administrador criado com sucesso!')
```

Faça login com:
- **Email:** admin@mevambrasilia.com
- **Senha:** 123456

⚠️ **IMPORTANTE:** Altere a senha padrão imediatamente após o primeiro acesso!

## Estrutura do Projeto

```
sistemaigreja/
├── app.py                 # Arquivo principal da aplicação
├── config.py              # Configurações
├── models.py              # Modelos do banco de dados
├── requirements.txt       # Dependências Python
├── .env                   # Variáveis de ambiente (criar baseado no .env.example)
├── routes/               # Blueprints (rotas)
│   ├── auth.py           # Autenticação
│   ├── dashboard.py      # Dashboard
│   ├── membros.py        # Gestão de membros
│   ├── financeiro.py     # Gestão financeira
│   ├── celulas.py        # Gestão de células
│   ├── eventos.py        # Gestão de eventos
│   ├── ministerios.py    # Gestão de ministérios
│   └── cursos.py         # Gestão de cursos
├── templates/            # Templates HTML
│   ├── base.html         # Template base
│   ├── auth/            # Templates de autenticação
│   ├── dashboard/       # Templates do dashboard
│   ├── membros/         # Templates de membros
│   ├── financeiro/      # Templates financeiros
│   ├── celulas/         # Templates de células
│   ├── eventos/         # Templates de eventos
│   ├── ministerios/     # Templates de ministérios
│   └── cursos/          # Templates de cursos
└── static/              # Arquivos estáticos
    └── uploads/         # Upload de arquivos
```

## Tecnologias Utilizadas

- **Backend:** Python 3, Flask
- **Banco de Dados:** MySQL/MariaDB com SQLAlchemy
- **Frontend:** HTML5, CSS3, JavaScript
- **Framework CSS:** Bootstrap 5
- **Ícones:** Bootstrap Icons
- **Gráficos:** Chart.js
- **Autenticação:** Flask-Login

## Segurança

- Senhas criptografadas com Werkzeug
- Proteção CSRF com Flask-WTF
- Sessões seguras
- Controle de acesso baseado em perfis

## Perfis de Usuário

- **Administrador:** Acesso completo ao sistema
- **Líder:** Acesso a gestão de células, eventos e ministérios
- **Membro:** Acesso limitado a visualização

## Suporte

Para dúvidas ou problemas, consulte a documentação ou entre em contato com o administrador do sistema.

## Licença

Sistema desenvolvido para uso interno da igreja.
