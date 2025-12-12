# Sistema de Gestão de Igreja MEVAM - AI Agent Instructions

## Architecture Overview

**Stack:** Flask 3.0 + SQLAlchemy + MySQL/MariaDB + Bootstrap 5  
**Pattern:** Blueprint-based modular architecture with application factory pattern

### Core Structure
- **App Factory:** `create_app()` in `app.py` initializes extensions, registers blueprints, and sets up global template filters
- **Extensions:** Centralized in `extensions.py` (db, login_manager) - always imported from here, never redefined
- **Models:** Split across multiple files:
  - `models.py`: Core entities (Usuario, Membro, Evento, RegistroFinanceiro, etc.)
  - `models_endereco.py`: Address relationship (1:1 with Membro)
  - `models_notificacao.py`: Real-time notification system
  - `models_seguranca.py`: Security (SessaoUsuario, TentativaLogin, LogAuditoria)
  - `models_config.py`: System configuration (Configuracao key-value store)

## Critical Patterns

### Database Connection
```python
# Configuration uses DATABASE_URL or constructs from individual env vars
# Priority: DATABASE_URL > MySQL connection params > SQLite fallback
# Charset MUST be utf8mb4 for MySQL: f'mysql+pymysql://...?charset=utf8mb4'
```

**Environment Variables (.env):**
```
DATABASE_HOST=127.0.0.1
DATABASE_PORT=3308  # Note: Non-standard port 3308
DATABASE_USER=root
DATABASE_PASSWORD=
DATABASE_NAME=gestaomevam_db
SECRET_KEY=
```

### Model Naming Convention
**CRITICAL:** The `users` table uses English column names but Python attributes use Portuguese:
```python
# Usuario model maps Portuguese -> English
nome = db.Column('name', db.String(255))  # Python: nome, SQL: name
senha = db.Column('password', db.String(255))  # Python: senha, SQL: password
```

All other tables use Portuguese column names directly. **Never assume English names without checking the model.**

### Password Handling
```python
# Usuario model supports both hashed and plaintext passwords (legacy)
def check_password(self, password):
    if self.senha and self.senha.startswith(('pbkdf2:', 'scrypt:', 'bcrypt:', 'argon2:')):
        return check_password_hash(self.senha, password)
    return self.senha == password  # Fallback for legacy plaintext
```

### Financial System Architecture
**Auto-generated Receipt Numbers:** Use `gerar_numero_recibo()` in `routes/financeiro.py` (format: `REC-YYYY-NNNN`)

**Status Flow:**
- RegistroFinanceiro.status: `Pendente` → `Confirmado`/`Pago` → `Cancelado`
- Only `Confirmado`/`Pago` records count in financial totals
- Date fields: `data_registro` (entry), `data_competencia` (accrual), `data_pagamento` (actual payment)

**Budget System (Orcamento):**
- Tracks budget vs actual by year/month/department/plano_contas
- `calcular_realizado()` method auto-calculates from RegistroFinanceiro
- Alerts at `alerta_percentual` (default 80%)

### Notification System
```python
# Create notifications anywhere in the codebase
from models_notificacao import criar_notificacao

criar_notificacao(
    usuario_id=current_user.id,
    titulo="Novo Registro",
    mensagem="Dízimo registrado com sucesso",
    tipo='sucesso',  # info|sucesso|aviso|erro
    icone='bi-cash-stack',
    link=url_for('financeiro.index')
)
```

API endpoints at `/api/notificacoes/*` - see `routes/notificacoes.py`

### Security Features
- **Session Control:** `SINGLE_SESSION=1` allows only one active session per user (see `models_seguranca.py`)
- **Brute Force Protection:** `TentativaLogin.esta_bloqueado()` blocks after 5 failed attempts for 15 minutes
- **Audit Logging:** `LogAuditoria.registrar()` for tracking critical actions

### Event System (Eventos)
- **Public Registration:** Events have unique `slug` and `token_seguranca` for public access
- **Subscription Flow:** Inscricao → Confirmacao (via token) → Checkin
- **Payment Integration:** Supports PIX with `chave_pix` field
- URL pattern: `/eventos/inscricao/<slug>` for public registration

### Template Context
Global variables injected in all templates (see `app.py`):
```python
{{ config_igreja.nome }}      # From Configuracao table
{{ config_igreja.logo }}      # Church logo path
{{ now() }}                   # Current datetime
{{ value|format_currency }}   # R$ 1.234,56
{{ date|format_date }}        # dd/mm/yyyy
```

## Development Workflow

### Running the Application
```powershell
# Activate virtual environment (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Run via factory
python run.py  # Loads .env, prints DATABASE_URI for debugging

# Default: http://localhost:5000
```

### Database Migrations
**No Alembic/Flask-Migrate** - Schema changes via SQL scripts in `scripts/`:
- Example: `scripts/criar_notificacoes.sql`, `scripts/adicionar_orcamento.sql`
- Run manually against MySQL database

### Creating New Features

1. **Blueprint Pattern:**
   ```python
   # routes/nova_funcionalidade.py
   from flask import Blueprint
   nova_bp = Blueprint('nova', __name__)
   
   # Register in app.py:
   from routes.nova_funcionalidade import nova_bp
   app.register_blueprint(nova_bp, url_prefix='/nova')
   ```

2. **Model Pattern:**
   ```python
   # In models.py or separate file
   class NovoModelo(db.Model):
       __tablename__ = 'novo_modelo'
       id = db.Column(db.Integer, primary_key=True)
       created_at = db.Column(db.DateTime, default=datetime.utcnow)
       updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
   ```

3. **Always use `login_required` decorator** on protected routes
4. **Check permissions:** `current_user.is_admin()` for admin-only actions

### File Upload Handling
```python
# Upload folders auto-created in app.py:
# static/uploads/membros/
# static/uploads/comprovantes/
# static/uploads/eventos/

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf'}
MAX_CONTENT_LENGTH = 16MB

# Use secure_filename from werkzeug.utils
```

## Key Files Reference

- **Entry Point:** `run.py` (loads .env before create_app)
- **Main Config:** `config.py` (handles DATABASE_URL priority, session settings)
- **Core Models:** `models.py` (700+ lines - reference for relationship patterns)
- **Member Management:** `routes/membros.py` (advanced filtering, carteirinha generation)
- **Financial Hub:** `routes/financeiro.py` (1600+ lines - complex reports, budget tracking)
- **Template Base:** `templates/base.html` (navigation, notification bell, Bootstrap 5)

## Commented-Out Features
**DO NOT implement these - tables don't exist:**
- Células (small groups)
- Ministérios (ministries)
- Cursos (courses/EAD platform)
- Escalas de Serviço (service schedules)

See commented models in `models.py` lines 240-435

## Common Gotchas

1. **RegistroFinanceiro fields:** Use `observacoes` not `descricao`, `tipo` not `tipo_registro`
2. **MySQL port:** Default 3308 in this project, not 3306
3. **Date handling:** Use `datetime.utcnow()` for database, convert to Brazilian format in templates
4. **Enum values:** Must match exactly (e.g., `status_eclesiastico='Ativo'` not `'ativo'`)
5. **Relationship access:** Membro.endereco_obj (not .endereco) for 1:1 Endereco relationship
6. **Usuario.perfil:** Property derived from role_id, not a database column

## Testing Credentials
Default admin (if created via scripts):
- Email: admin@mevambrasilia.com
- Password: Check `criar_admin.py` or README

---

**Documentation:** See `IMPLEMENTACAO_COMPLETA.md`, `EVENTOS_README.md`, `FINANCEIRO_README.md`, `NOTIFICACOES_README.md` for feature-specific deep dives.
