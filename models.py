from extensions import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

# Importar modelo de Endereco (relacionamento 1:1 com Membro)
try:
    from models_endereco import Endereco
except ImportError:
    # Se ainda não foi migrado, continua sem o modelo
    Endereco = None


class Usuario(UserMixin, db.Model):
    # A tabela real no dump é `users` — mapeamos mantendo os atributos em português
    __tablename__ = 'users'

    id = db.Column(db.BigInteger, primary_key=True)
    nome = db.Column('name', db.String(255), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    senha = db.Column('password', db.String(255), nullable=False)
    role_id = db.Column(db.BigInteger)
    status = db.Column(db.String(20))
    ultimo_acesso = db.Column(db.DateTime)
    ultimo_ip = db.Column(db.String(45))
    foto_perfil = db.Column(db.Text)
    nome_completo = db.Column(db.String(255))
    telefone = db.Column(db.String(20))
    cargo = db.Column(db.String(100))
    departamento = db.Column(db.String(100))
    data_admissao = db.Column(db.Date)
    remember_token = db.Column(db.String(100))
    criado_em = db.Column('created_at', db.DateTime)
    atualizado_em = db.Column('updated_at', db.DateTime)
    
    # Campos para recuperação de senha
    reset_token = db.Column(db.String(100))
    reset_token_expires = db.Column(db.DateTime)

    def set_password(self, password):
        self.senha = generate_password_hash(password)

    def check_password(self, password):
        # Senhas com hash do Werkzeug começam com prefixos como 'pbkdf2:', 'scrypt:', etc.
        # Se a senha armazenada parece um hash, tenta check_password_hash
        if self.senha and (self.senha.startswith('pbkdf2:') or 
                           self.senha.startswith('scrypt:') or
                           self.senha.startswith('bcrypt:') or
                           self.senha.startswith('argon2:')):
            return check_password_hash(self.senha, password)
        # Caso contrário, compara diretamente (senha em texto plano)
        return self.senha == password
    
    def gerar_token_recuperacao(self):
        """Gera token para recuperação de senha"""
        import secrets
        from datetime import datetime, timedelta
        
        token = secrets.token_urlsafe(32)
        self.reset_token = token
        self.reset_token_expires = datetime.utcnow() + timedelta(hours=1)  # Expira em 1 hora
        return token
    
    @staticmethod
    def verificar_token_recuperacao(token):
        """Verifica se o token é válido e não expirou"""
        from datetime import datetime
        
        usuario = Usuario.query.filter_by(reset_token=token).first()
        if usuario and usuario.reset_token_expires and usuario.reset_token_expires > datetime.utcnow():
            return usuario
        return None
    
    def limpar_token_recuperacao(self):
        """Remove o token após uso"""
        self.reset_token = None
        self.reset_token_expires = None

    def is_admin(self):
        return (self.role_id == 1) or (self.status and self.status.lower() == 'administrador')

    def is_lider(self):
        # Aproximação: roles 1 (Administrador) e 2/3 podem ser líderes dependendo do sistema
        return self.role_id in (1,)

    # Compatibilidade com código antigo que usa `perfil` e `ativo`
    @property
    def perfil(self):
        if self.role_id == 1:
            return 'Administrador'
        # mapa simples: role_id 2 -> 'Tesoureiro', 3 -> 'Secretaria'
        if self.role_id == 2:
            return 'Tesoureiro'
        if self.role_id == 3:
            return 'Secretaria'
        return 'Membro'

    @property
    def ativo(self):
        return (self.status or '').lower() == 'ativo'


class Membro(db.Model):
    __tablename__ = 'membros'
    
    id = db.Column(db.Integer, primary_key=True)
    nome_completo = db.Column(db.String(150), nullable=False)
    data_nascimento = db.Column(db.Date)
    cpf = db.Column(db.String(14))
    rg = db.Column(db.String(20))
    filiacao_pai = db.Column(db.String(150))
    filiacao_mae = db.Column(db.String(150))
    nacionalidade = db.Column(db.String(50))
    naturalidade = db.Column(db.String(50))
    telefone = db.Column(db.String(20))
    whatsapp = db.Column(db.String(20))
    email = db.Column(db.String(120))
    estado_civil = db.Column(db.Enum('Solteiro', 'Casado', 'Divorciado', 'Viúvo'), default='Solteiro')
    status_eclesiastico = db.Column(db.Enum('Ativo', 'Inativo', 'Visitante', 'Em Treinamento', 'Membro em Potencial'), default='Ativo')
    cargo_eclesiastico = db.Column(db.Enum('Membro', 'Diácono', 'Diaconisa', 'Evangelista', 'Missionário', 'Missionária', 'Presbítero', 'Pastor', 'Pastora', 'Apóstolo'), default='Membro')
    data_conversao = db.Column(db.Date)
    data_batismo = db.Column(db.Date)
    data_entrada = db.Column(db.Date, default=datetime.utcnow)
    foto_perfil = db.Column(db.Text)
    profissao = db.Column(db.String(100))
    escolaridade = db.Column(db.Enum('Fundamental', 'Médio', 'Superior', 'Pós-graduação'))
    aceita_comunicacoes = db.Column(db.Boolean, default=True)
    observacoes = db.Column(db.Text)
    criado_por = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Campos para carteirinha
    numero_membro = db.Column(db.String(20), unique=True)  # Número único do membro
    carteirinha_validade = db.Column(db.Date)  # Data de validade da carteirinha
    carteirinha_codigo = db.Column(db.String(100), unique=True)  # Código único para QR Code
    carteirinha_emitida_em = db.Column(db.DateTime)  # Data de emissão da carteirinha
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    registros_financeiros = db.relationship('RegistroFinanceiro', backref='membro', lazy=True)
    inscricoes = db.relationship('InscricaoEvento', backref='membro', lazy=True)
    # Relacionamento 1:1 com Endereco - acesse via membro.endereco_obj
    
    def get_endereco_completo(self):
        """
        Retorna o endereço completo do membro.
        Usa o relacionamento com a tabela enderecos.
        """
        if hasattr(self, 'endereco_obj') and self.endereco_obj:
            return self.endereco_obj.endereco_completo()
        return 'Sem endereço cadastrado'
    
    def gerar_numero_membro(self):
        """Gera número único do membro no formato YYYYMMDD-XXXX"""
        from datetime import datetime
        data_hoje = datetime.now().strftime('%Y%m%d')
        ultimo_numero = db.session.query(db.func.max(Membro.numero_membro)).filter(
            Membro.numero_membro.like(f'{data_hoje}-%')
        ).scalar()
        
        if ultimo_numero:
            seq = int(ultimo_numero.split('-')[1]) + 1
        else:
            seq = 1
        
        return f'{data_hoje}-{seq:04d}'
    
    def gerar_codigo_carteirinha(self):
        """Gera código único para QR Code"""
        import secrets
        return secrets.token_urlsafe(32)
    
    def carteirinha_valida(self):
        """Verifica se a carteirinha está válida"""
        from datetime import datetime
        if not self.carteirinha_validade:
            return False
        return self.carteirinha_validade >= datetime.now().date() and self.status_eclesiastico == 'Ativo'


# CLASSES COMENTADAS - TABELAS NÃO EXISTEM NO BANCO gestaomevam_db
# class Ministerio(db.Model):
#     __tablename__ = 'ministerios'
#     
#     id = db.Column(db.Integer, primary_key=True)
#     nome = db.Column(db.String(100), nullable=False)
#     descricao = db.Column(db.Text)
#     ativo = db.Column(db.Boolean, default=True)
#     
#     lideres = db.relationship('MinisterioLider', backref='ministerio', lazy=True)
#     escalas = db.relationship('EscalaServico', backref='ministerio', lazy=True)


# class MinisterioLider(db.Model):
#     __tablename__ = 'ministerio_lideres'
#     
#     id = db.Column(db.Integer, primary_key=True)
#     ministerio_id = db.Column(db.Integer, db.ForeignKey('ministerios.id'), nullable=False)
#     membro_id = db.Column(db.Integer, db.ForeignKey('membros.id'), nullable=False)


# class Celula(db.Model):
#     __tablename__ = 'celulas'
#     
#     id = db.Column(db.Integer, primary_key=True)
#     nome = db.Column(db.String(100), nullable=False)
#     lider_id = db.Column(db.Integer, db.ForeignKey('membros.id'))
#     endereco = db.Column(db.String(255))
#     cidade = db.Column(db.String(100))
#     uf = db.Column(db.String(2))
#     cep = db.Column(db.String(10))
#     latitude = db.Column(db.Numeric(10, 8))
#     longitude = db.Column(db.Numeric(11, 8))
#     dia_semana = db.Column(db.Enum('Domingo', 'Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado'))
#     horario = db.Column(db.Time)
#     ativa = db.Column(db.Boolean, default=True)
#     capacidade_maxima = db.Column(db.Integer)
#     
#     membros = db.relationship('CelulaMembro', backref='celula', lazy=True)
#     encontros = db.relationship('EncontroCelula', backref='celula', lazy=True)


# class CelulaMembro(db.Model):
#     __tablename__ = 'celula_membros'
#     
#     id = db.Column(db.Integer, primary_key=True)
#     celula_id = db.Column(db.Integer, db.ForeignKey('celulas.id'), nullable=False)
#     membro_id = db.Column(db.Integer, db.ForeignKey('membros.id'), nullable=False)


# class EncontroCelula(db.Model):
#     __tablename__ = 'encontros_celula'
#     
#     id = db.Column(db.Integer, primary_key=True)
#     celula_id = db.Column(db.Integer, db.ForeignKey('celulas.id'), nullable=False)
#     data_encontro = db.Column(db.Date, nullable=False)
#     qtd_presentes = db.Column(db.Integer, default=0)
#     relatorio = db.Column(db.Text)


class Evento(db.Model):
    __tablename__ = 'eventos'
    
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(150), nullable=False)
    descricao = db.Column(db.Text)
    categoria = db.Column(db.String(100))
    data_inicio = db.Column(db.DateTime, nullable=False)
    data_fim = db.Column(db.DateTime)
    local = db.Column(db.String(150))
    endereco_completo = db.Column(db.String(255))
    capacidade_maxima = db.Column(db.Integer)
    inscricoes_abertas = db.Column(db.Boolean, default=True)
    valor_inscricao = db.Column(db.Numeric(10, 2), default=0.00)
    requer_inscricao = db.Column(db.Boolean, default=False)
    publico_alvo = db.Column(db.Enum('Todos', 'Membros', 'Líderes', 'Ministério'), default='Todos')
    imagem_evento = db.Column(db.Text)
    link_streaming = db.Column(db.String(255))
    slug = db.Column(db.String(200), unique=True)
    token_seguranca = db.Column(db.String(32))
    requer_pagamento = db.Column(db.Boolean, default=False)
    metodo_pagamento = db.Column(db.String(50))
    chave_pix = db.Column(db.String(255))
    criado_por = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    inscricoes = db.relationship('InscricaoEvento', backref='evento', lazy=True)


class InscricaoEvento(db.Model):
    __tablename__ = 'inscricoes_eventos'
    
    id = db.Column(db.Integer, primary_key=True)
    evento_id = db.Column(db.Integer, db.ForeignKey('eventos.id'), nullable=False)
    membro_id = db.Column(db.Integer, db.ForeignKey('membros.id'))
    nome_completo = db.Column(db.String(150))
    email = db.Column(db.String(120))
    telefone = db.Column(db.String(20))
    cpf = db.Column(db.String(14))
    data_inscricao = db.Column(db.DateTime, default=datetime.utcnow)
    checkin = db.Column(db.Boolean, default=False)
    data_checkin = db.Column(db.DateTime)
    status_inscricao = db.Column(db.Enum('Confirmada', 'Cancelada', 'Lista de espera', 'Aguardando Pagamento'), default='Confirmada')
    status_pagamento = db.Column(db.Enum('Pago', 'Pendente', 'Cancelado'), default='Pendente')
    comprovante_pagamento = db.Column(db.Text)
    valor_pago = db.Column(db.Numeric(10, 2))
    token_confirmacao = db.Column(db.String(64), unique=True)
    email_confirmacao_enviado = db.Column(db.Boolean, default=False)
    observacoes = db.Column(db.Text)
    
    # Campos de pagamento Mercado Pago
    mp_payment_id = db.Column(db.String(100))
    mp_preference_id = db.Column(db.String(100))
    mp_status = db.Column(db.String(50))
    mp_status_detail = db.Column(db.String(100))
    mp_payment_type = db.Column(db.String(50))
    data_pagamento = db.Column(db.DateTime)

# Alias para compatibilidade
Inscricao = InscricaoEvento


class ContaFinanceira(db.Model):
    __tablename__ = 'contas_financeiras'
    
    id = db.Column(db.Integer, primary_key=True)
    nome_conta = db.Column(db.String(100), nullable=False)
    descricao = db.Column(db.Text)
    tipo_conta = db.Column(db.Enum('Receita', 'Despesa'), default='Receita')
    ativa = db.Column(db.Boolean, default=True)
    saldo_atual = db.Column(db.Numeric(12, 2), default=0.00)
    
    registros = db.relationship('RegistroFinanceiro', backref='conta', lazy=True)


class RegistroFinanceiro(db.Model):
    __tablename__ = 'registros_financeiros'
    
    id = db.Column(db.Integer, primary_key=True)
    numero_recibo = db.Column(db.String(50), unique=True)
    tipo = db.Column(db.Enum('Entrada', 'Saida', 'Dizimo', 'Oferta', 'Doação', 'Despesa'), nullable=False)
    categoria = db.Column(db.String(100))
    status = db.Column(db.Enum('Confirmado', 'Pendente', 'Cancelado', 'Em Análise', 'Pago', 'Vencido', 'Agendado', 'Parcial'), default='Pendente')
    cancelado = db.Column(db.Boolean, default=False)
    motivo_cancelamento = db.Column(db.Text)
    data_cancelamento = db.Column(db.DateTime)
    subtipo = db.Column(db.String(50))
    categoria_dizimo = db.Column(db.Enum('Integral', 'Parcial', 'Primeira Fruta', 'Outro'))
    centro_custo = db.Column(db.String(100))
    valor = db.Column(db.Numeric(10, 2), nullable=False)
    data_registro = db.Column(db.Date, default=datetime.utcnow)
    data_competencia = db.Column(db.Date)
    data_vencimento = db.Column(db.Date)
    data_pagamento = db.Column(db.Date)  # Data efetiva do pagamento
    membro_id = db.Column(db.Integer, db.ForeignKey('membros.id'))
    fornecedor_id = db.Column(db.Integer, db.ForeignKey('fornecedores.id'))
    plano_contas_id = db.Column(db.Integer, db.ForeignKey('plano_contas.id'))
    conta_bancaria_id = db.Column(db.Integer, db.ForeignKey('contas_bancarias.id'))
    conta_financeira_id = db.Column(db.Integer, db.ForeignKey('contas_financeiras.id'))
    forma_pagamento = db.Column(db.Enum('Dinheiro', 'PIX', 'Cartão Débito', 'Cartão Crédito', 'Transferência', 'Boleto', 'Cheque'), default='Dinheiro')
    referencia_externa = db.Column(db.String(100))
    observacoes = db.Column(db.Text)
    recorrente = db.Column(db.Boolean, default=False)
    frequencia_recorrencia = db.Column(db.String(20))
    parcela_atual = db.Column(db.Integer)
    total_parcelas = db.Column(db.Integer)
    numero_documento = db.Column(db.String(100))  # Número da nota fiscal, boleto, etc
    comprovante = db.Column(db.String(255))
    comprovante_enviado = db.Column(db.Boolean, default=False)
    comprovante_enviado_em = db.Column(db.DateTime)
    agradecimento_enviado = db.Column(db.Boolean, default=False)
    agradecimento_tipo = db.Column(db.Enum('email', 'sms', 'whatsapp'))
    agradecimento_enviado_em = db.Column(db.DateTime)
    registrado_por = db.Column(db.Integer, db.ForeignKey('users.id'))
    aprovado_por = db.Column(db.Integer, db.ForeignKey('users.id'))
    data_aprovacao = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos com usuários (únicos que precisamos adicionar)
    # Os demais backrefs já estão definidos nos modelos relacionados:
    # - membro: definido em Membro.registros_financeiros (linha ~109)
    # - fornecedor: definido em Fornecedor.despesas (linha ~484)
    # - plano_conta: definido em PlanoContas.registros (linha ~503)
    # - conta_bancaria: não tem backref ainda, mas não precisamos criar duplicata
    registrado_por_usuario = db.relationship('Usuario', foreign_keys=[registrado_por], backref='registros_criados')
    aprovado_por_usuario = db.relationship('Usuario', foreign_keys=[aprovado_por], backref='registros_aprovados')


class ContaBancaria(db.Model):
    __tablename__ = 'contas_bancarias'
    
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    tipo = db.Column(db.Enum('Conta Corrente', 'Conta Poupança', 'Caixa', 'Carteira Digital'), nullable=False)
    banco = db.Column(db.String(100))
    agencia = db.Column(db.String(20))
    conta = db.Column(db.String(30))
    saldo_inicial = db.Column(db.Numeric(12, 2), default=0.00)
    saldo_atual = db.Column(db.Numeric(12, 2), default=0.00)
    ativa = db.Column(db.Boolean, default=True)
    observacoes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class MetaFinanceira(db.Model):
    __tablename__ = 'metas_financeiras'
    
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(150), nullable=False)
    descricao = db.Column(db.Text)
    valor_meta = db.Column(db.Numeric(12, 2), nullable=False)
    valor_arrecadado = db.Column(db.Numeric(12, 2), default=0.00)
    data_inicio = db.Column(db.Date, nullable=False)
    data_fim = db.Column(db.Date, nullable=False)
    conta_id = db.Column(db.Integer, db.ForeignKey('contas_financeiras.id'))
    ativa = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# class Curso(db.Model):
#     __tablename__ = 'cursos'
#     
#     id = db.Column(db.Integer, primary_key=True)
#     titulo = db.Column(db.String(150), nullable=False)
#     descricao = db.Column(db.Text)
#     ativo = db.Column(db.Boolean, default=True)
#     
#     modulos = db.relationship('ModuloCurso', backref='curso', lazy=True)
#     alunos = db.relationship('AlunoCurso', backref='curso', lazy=True)


# class ModuloCurso(db.Model):
#     __tablename__ = 'modulos_curso'
#     
#     id = db.Column(db.Integer, primary_key=True)
#     curso_id = db.Column(db.Integer, db.ForeignKey('cursos.id'), nullable=False)
#     titulo = db.Column(db.String(150))
#     descricao = db.Column(db.Text)
#     
#     aulas = db.relationship('Aula', backref='modulo', lazy=True)


# class Aula(db.Model):
#     __tablename__ = 'aulas'
#     
#     id = db.Column(db.Integer, primary_key=True)
#     modulo_id = db.Column(db.Integer, db.ForeignKey('modulos_curso.id'), nullable=False)
#     titulo = db.Column(db.String(150))
#     tipo_conteudo = db.Column(db.Enum('Texto', 'Vídeo', 'PDF', 'Quiz'), default='Texto')
#     link_conteudo = db.Column(db.String(255))
#     conteudo_texto = db.Column(db.Text)
#     duracao_estimada = db.Column(db.Integer)
#     ordem = db.Column(db.Integer, default=1)


# class AlunoCurso(db.Model):
#     __tablename__ = 'alunos_cursos'
#     
#     id = db.Column(db.Integer, primary_key=True)
#     curso_id = db.Column(db.Integer, db.ForeignKey('cursos.id'), nullable=False)
#     membro_id = db.Column(db.Integer, db.ForeignKey('membros.id'), nullable=False)
#     progresso = db.Column(db.Numeric(5, 2), default=0.00)
#     data_inscricao = db.Column(db.DateTime, default=datetime.utcnow)
#     data_conclusao = db.Column(db.DateTime)
#     status = db.Column(db.Enum('Em andamento', 'Concluído', 'Cancelado'), default='Em andamento')


# class EscalaServico(db.Model):
#     __tablename__ = 'escalas_servico'
#     
#     id = db.Column(db.Integer, primary_key=True)
#     ministerio_id = db.Column(db.Integer, db.ForeignKey('ministerios.id'), nullable=False)
#     membro_id = db.Column(db.Integer, db.ForeignKey('membros.id'), nullable=False)
#     data_servico = db.Column(db.Date, nullable=False)
#     funcao = db.Column(db.String(100))
#     observacoes = db.Column(db.Text)


# class PedidoOracao(db.Model):
#     __tablename__ = 'pedidos_oracao'
#     
#     id = db.Column(db.Integer, primary_key=True)
#     membro_id = db.Column(db.Integer, db.ForeignKey('membros.id'), nullable=False)
#     titulo = db.Column(db.String(150), nullable=False)
#     descricao = db.Column(db.Text, nullable=False)
#     anonimo = db.Column(db.Boolean, default=False)
#     status = db.Column(db.Enum('Pendente', 'Em oração', 'Respondido'), default='Pendente')
#     data_pedido = db.Column(db.DateTime, default=datetime.utcnow)
#     data_resposta = db.Column(db.DateTime)


# class Comunicacao(db.Model):
#     __tablename__ = 'comunicacoes'
#     
#     id = db.Column(db.Integer, primary_key=True)
#     titulo = db.Column(db.String(150), nullable=False)
#     conteudo = db.Column(db.Text, nullable=False)
#     tipo = db.Column(db.Enum('Aviso', 'Notícia', 'Comunicado', 'Devocional'), default='Aviso')
#     destinatarios = db.Column(db.Enum('Todos', 'Líderes', 'Ministério', 'Célula', 'Específico'), default='Todos')
#     ministerio_id = db.Column(db.Integer, db.ForeignKey('ministerios.id'))
#     celula_id = db.Column(db.Integer, db.ForeignKey('celulas.id'))
#     criado_por = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
#     data_publicacao = db.Column(db.DateTime)
#     data_expiracao = db.Column(db.DateTime)
#     ativa = db.Column(db.Boolean, default=True)
#     created_at = db.Column(db.DateTime, default=datetime.utcnow)


class VinculoFamiliar(db.Model):
    __tablename__ = 'vinculos_familiares'
    
    id = db.Column(db.Integer, primary_key=True)
    membro_principal_id = db.Column(db.Integer, db.ForeignKey('membros.id'), nullable=False)
    membro_relacionado_id = db.Column(db.Integer, db.ForeignKey('membros.id'), nullable=False)
    tipo_vinculo = db.Column(db.Enum('Cônjuge', 'Filho', 'Filha', 'Pai', 'Mãe', 'Irmão', 'Irmã', 'Avô', 'Avó', 'Neto', 'Neta'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class HistoricoMembro(db.Model):
    __tablename__ = 'historico_membros'

    id = db.Column(db.Integer, primary_key=True)
    membro_id = db.Column(db.Integer, db.ForeignKey('membros.id'), nullable=False)
    tipo_evento = db.Column(db.String(100), nullable=False)
    descricao = db.Column(db.Text)
    data_registro = db.Column(db.DateTime, default=datetime.utcnow)


class Fornecedor(db.Model):
    __tablename__ = 'fornecedores'
    
    id = db.Column(db.Integer, primary_key=True)
    tipo_pessoa = db.Column(db.Enum('Física', 'Jurídica'), nullable=False, default='Física')
    nome = db.Column(db.String(150), nullable=False)
    razao_social = db.Column(db.String(150))
    cpf = db.Column(db.String(14))
    cnpj = db.Column(db.String(18))
    telefone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    endereco = db.Column(db.String(255))
    cidade = db.Column(db.String(100))
    uf = db.Column(db.String(2))
    cep = db.Column(db.String(10))
    categoria = db.Column(db.String(100))  # Ex: Serviços, Material de Construção, Equipamentos
    chave_pix = db.Column(db.String(255))
    banco = db.Column(db.String(100))
    agencia = db.Column(db.String(20))
    conta = db.Column(db.String(30))
    observacoes = db.Column(db.Text)
    ativo = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    despesas = db.relationship('RegistroFinanceiro', backref='fornecedor', lazy=True)


class PlanoContas(db.Model):
    __tablename__ = 'plano_contas'
    
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(20), unique=True, nullable=False)  # Ex: 1.1.01, 2.1.05
    nome = db.Column(db.String(150), nullable=False)
    tipo = db.Column(db.Enum('Receita', 'Despesa'), nullable=False)
    categoria_pai_id = db.Column(db.Integer, db.ForeignKey('plano_contas.id'))
    nivel = db.Column(db.Integer, default=1)  # 1=Grupo, 2=Subgrupo, 3=Conta
    descricao = db.Column(db.Text)
    ativo = db.Column(db.Boolean, default=True)
    aceita_lancamento = db.Column(db.Boolean, default=True)  # Só contas finais aceitam lançamento
    ordem = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    subcategorias = db.relationship('PlanoContas', backref=db.backref('categoria_pai', remote_side=[id]), lazy=True)
    registros = db.relationship('RegistroFinanceiro', backref='plano_conta', lazy=True)
    orcamentos = db.relationship('Orcamento', backref='plano_conta', lazy=True)


class Orcamento(db.Model):
    __tablename__ = 'orcamentos'
    
    id = db.Column(db.Integer, primary_key=True)
    ano = db.Column(db.Integer, nullable=False)
    mes = db.Column(db.Integer)  # NULL = anual, 1-12 = mensal
    plano_contas_id = db.Column(db.Integer, db.ForeignKey('plano_contas.id'))
    departamento = db.Column(db.String(100))  # Ex: Jovens, Louvor, Missões, EBD
    valor_previsto = db.Column(db.Numeric(12, 2), nullable=False)
    valor_realizado = db.Column(db.Numeric(12, 2), default=0.00)
    percentual_utilizado = db.Column(db.Numeric(5, 2), default=0.00)
    alerta_percentual = db.Column(db.Integer, default=80)
    observacoes = db.Column(db.Text)
    ativo = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def calcular_realizado(self):
        """Calcula o valor realizado baseado nos lançamentos"""
        from sqlalchemy import func, extract
        
        query = db.session.query(func.sum(RegistroFinanceiro.valor))
        
        if self.plano_contas_id:
            query = query.filter(RegistroFinanceiro.plano_contas_id == self.plano_contas_id)
        
        if self.departamento:
            query = query.filter(RegistroFinanceiro.centro_custo.contains(self.departamento))
        
        query = query.filter(extract('year', RegistroFinanceiro.data_registro) == self.ano)
        
        if self.mes:
            query = query.filter(extract('month', RegistroFinanceiro.data_registro) == self.mes)
        
        query = query.filter(
            RegistroFinanceiro.tipo == 'Despesa',
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
        )
        
        realizado = query.scalar() or 0
        self.valor_realizado = float(realizado)
        
        valor_prev = float(self.valor_previsto) if self.valor_previsto else 0.0
        realizado_float = float(realizado)
        
        if valor_prev > 0:
            self.percentual_utilizado = (realizado_float / valor_prev) * 100
        else:
            self.percentual_utilizado = 0
        
        return realizado_float
    
    def esta_em_alerta(self):
        """Verifica se está acima do percentual de alerta"""
        return float(self.percentual_utilizado) >= float(self.alerta_percentual)
    
    def esta_estourado(self):
        """Verifica se estourou o orçamento (>100%)"""
        return float(self.percentual_utilizado) > 100
    
    def saldo_disponivel(self):
        """Retorna o saldo disponível"""
        return float(self.valor_previsto) - float(self.valor_realizado)


class PrevisaoGasto(db.Model):
    """Modelo para previsão de gastos mensais - controle manual"""
    __tablename__ = 'previsao_gastos'
    
    id = db.Column(db.Integer, primary_key=True)
    descricao = db.Column(db.String(200), nullable=False)
    categoria = db.Column(db.String(100))
    valor_previsto = db.Column(db.Numeric(12, 2), nullable=False)
    valor_realizado = db.Column(db.Numeric(12, 2), default=0.00)
    mes = db.Column(db.Integer, nullable=False)
    ano = db.Column(db.Integer, nullable=False)
    data_vencimento = db.Column(db.Date)
    recorrente = db.Column(db.Boolean, default=True)
    status = db.Column(db.Enum('Previsto', 'Pago', 'Atrasado', 'Cancelado'), default='Previsto')
    observacoes = db.Column(db.Text)
    created_by = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# Alias para compatibilidade - código que usa Inscricao importará InscricaoEvento
Inscricao = InscricaoEvento