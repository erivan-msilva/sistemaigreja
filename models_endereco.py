from extensions import db
from datetime import datetime
from sqlalchemy.dialects.mysql import BIGINT

class Endereco(db.Model):
    __tablename__ = 'enderecos'
    
    id = db.Column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    membro_id = db.Column(BIGINT(unsigned=True), 
                         db.ForeignKey('membros.id', ondelete='CASCADE'), 
                         unique=True, 
                         nullable=False)
    
    # Campos de endereço
    cep = db.Column(db.String(9))  # 00000-000
    logradouro = db.Column(db.String(255))  # Rua, Avenida, etc
    numero = db.Column(db.String(10))  # Número
    complemento = db.Column(db.String(100))  # Apto, Bloco, etc
    bairro = db.Column(db.String(100))  # Bairro
    cidade = db.Column(db.String(100))  # Cidade
    uf = db.Column(db.String(2))  # Estado (sigla)
    
    # Metadados
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamento
    membro = db.relationship('Membro', backref=db.backref('endereco_obj', uselist=False, lazy=True))
    
    def __repr__(self):
        return f'<Endereco {self.logradouro}, {self.numero} - {self.cidade}/{self.uf}>'
    
    def endereco_completo(self):
        """Retorna o endereço formatado completo"""
        partes = []
        
        if self.logradouro:
            partes.append(self.logradouro)
        
        if self.numero:
            partes.append(f"nº {self.numero}")
        
        if self.complemento:
            partes.append(self.complemento)
        
        if self.bairro:
            partes.append(f"- {self.bairro}")
        
        if self.cidade and self.uf:
            partes.append(f"- {self.cidade}/{self.uf}")
        elif self.cidade:
            partes.append(f"- {self.cidade}")
        
        if self.cep:
            partes.append(f"- CEP: {self.cep}")
        
        return ', '.join(partes)
