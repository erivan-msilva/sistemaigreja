from extensions import db
from datetime import datetime


class Notificacao(db.Model):
    __tablename__ = 'notificacoes'
    
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    titulo = db.Column(db.String(200), nullable=False)
    mensagem = db.Column(db.Text, nullable=False)
    tipo = db.Column(db.Enum('info', 'sucesso', 'aviso', 'erro'), default='info')
    icone = db.Column(db.String(50), default='bi-bell')
    link = db.Column(db.String(255))  # URL para onde a notificação leva
    lida = db.Column(db.Boolean, default=False)
    data_leitura = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def marcar_como_lida(self):
        """Marca a notificação como lida"""
        self.lida = True
        self.data_leitura = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self):
        """Converte para dicionário para JSON"""
        return {
            'id': self.id,
            'titulo': self.titulo,
            'mensagem': self.mensagem,
            'tipo': self.tipo,
            'icone': self.icone,
            'link': self.link,
            'lida': self.lida,
            'created_at': self.created_at.strftime('%d/%m/%Y %H:%M'),
            'tempo_relativo': self.get_tempo_relativo()
        }
    
    def get_tempo_relativo(self):
        """Retorna tempo relativo (ex: '5 minutos atrás')"""
        agora = datetime.utcnow()
        diff = agora - self.created_at
        
        if diff.seconds < 60:
            return 'Agora mesmo'
        elif diff.seconds < 3600:
            minutos = diff.seconds // 60
            return f'{minutos} minuto{"s" if minutos > 1 else ""} atrás'
        elif diff.seconds < 86400:
            horas = diff.seconds // 3600
            return f'{horas} hora{"s" if horas > 1 else ""} atrás'
        elif diff.days == 1:
            return 'Ontem'
        elif diff.days < 7:
            return f'{diff.days} dias atrás'
        else:
            return self.created_at.strftime('%d/%m/%Y')


def criar_notificacao(usuario_id, titulo, mensagem, tipo='info', icone='bi-bell', link=None):
    """
    Função helper para criar notificações
    
    Args:
        usuario_id: ID do usuário que receberá a notificação
        titulo: Título da notificação
        mensagem: Mensagem detalhada
        tipo: 'info', 'sucesso', 'aviso', 'erro'
        icone: Classe do ícone Bootstrap Icons
        link: URL opcional para redirecionar
    """
    notificacao = Notificacao(
        usuario_id=usuario_id,
        titulo=titulo,
        mensagem=mensagem,
        tipo=tipo,
        icone=icone,
        link=link
    )
    db.session.add(notificacao)
    db.session.commit()
    return notificacao
