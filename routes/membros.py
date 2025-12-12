from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, make_response, jsonify
from flask_login import login_required, current_user
from models import Membro, HistoricoMembro
from models_endereco import Endereco
from models_notificacao import criar_notificacao
from extensions import db
from datetime import datetime, timedelta
from sqlalchemy import or_, and_, extract
import os
from werkzeug.utils import secure_filename
import qrcode
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

membros_bp = Blueprint('membros', __name__)

@membros_bp.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    busca = request.args.get('busca', '')
    status = request.args.get('status', '')
    estado_civil = request.args.get('estado_civil', '')
    faixa_etaria = request.args.get('faixa_etaria', '')
    tem_carteirinha = request.args.get('tem_carteirinha', '')
    data_entrada_de = request.args.get('data_entrada_de', '')
    data_entrada_ate = request.args.get('data_entrada_ate', '')
    ordenar = request.args.get('ordenar', 'nome')
    
    query = Membro.query
    
    # Filtro de busca textual
    if busca:
        query = query.filter(
            or_(
                Membro.nome_completo.ilike(f'%{busca}%'),
                Membro.email.ilike(f'%{busca}%'),
                Membro.telefone.ilike(f'%{busca}%'),
                Membro.cpf.ilike(f'%{busca}%')
            )
        )
    
    # Filtro de status
    if status:
        query = query.filter_by(status_eclesiastico=status)
    
    # Filtro de estado civil
    if estado_civil:
        query = query.filter_by(estado_civil=estado_civil)
    
    # Filtro de faixa etária (calcula idade baseado na data de nascimento)
    if faixa_etaria and faixa_etaria != '':
        hoje = datetime.now().date()
        if faixa_etaria == '0-17':
            data_min = hoje.replace(year=hoje.year - 17)
            query = query.filter(Membro.data_nascimento >= data_min)
        elif faixa_etaria == '18-30':
            data_max = hoje.replace(year=hoje.year - 18)
            data_min = hoje.replace(year=hoje.year - 30)
            query = query.filter(and_(Membro.data_nascimento <= data_max, Membro.data_nascimento >= data_min))
        elif faixa_etaria == '31-50':
            data_max = hoje.replace(year=hoje.year - 31)
            data_min = hoje.replace(year=hoje.year - 50)
            query = query.filter(and_(Membro.data_nascimento <= data_max, Membro.data_nascimento >= data_min))
        elif faixa_etaria == '51-70':
            data_max = hoje.replace(year=hoje.year - 51)
            data_min = hoje.replace(year=hoje.year - 70)
            query = query.filter(and_(Membro.data_nascimento <= data_max, Membro.data_nascimento >= data_min))
        elif faixa_etaria == '70+':
            data_max = hoje.replace(year=hoje.year - 70)
            query = query.filter(Membro.data_nascimento <= data_max)
    
    # Filtro de carteirinha
    if tem_carteirinha:
        if tem_carteirinha == 'sim':
            query = query.filter(Membro.numero_membro.isnot(None))
        elif tem_carteirinha == 'nao':
            query = query.filter(Membro.numero_membro.is_(None))
    
    # Filtro de data de entrada
    if data_entrada_de:
        data_de = datetime.strptime(data_entrada_de, '%Y-%m-%d').date()
        query = query.filter(Membro.data_entrada >= data_de)
    
    if data_entrada_ate:
        data_ate = datetime.strptime(data_entrada_ate, '%Y-%m-%d').date()
        query = query.filter(Membro.data_entrada <= data_ate)
    
    # Ordenação
    if ordenar == 'nome':
        query = query.order_by(Membro.nome_completo.asc())
    elif ordenar == 'nome_desc':
        query = query.order_by(Membro.nome_completo.desc())
    elif ordenar == 'data_entrada':
        query = query.order_by(Membro.data_entrada.asc())
    elif ordenar == 'data_entrada_desc':
        query = query.order_by(Membro.data_entrada.desc())
    else:
        query = query.order_by(Membro.nome_completo.asc())
    
    membros = query.paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('membros/index.html', membros=membros, busca=busca, status=status)


@membros_bp.route('/imprimir')
@login_required
def imprimir_lista():
    """Gera lista de membros para impressão em formato A4"""
    # Captura os mesmos filtros da listagem
    busca = request.args.get('busca', '')
    status = request.args.get('status', '')
    cargo = request.args.get('cargo', '')
    estado_civil = request.args.get('estado_civil', '')
    ordenar = request.args.get('ordenar', 'nome')
    mostrar_assinatura = request.args.get('assinatura', '') == '1'
    
    query = Membro.query
    
    # Aplicar filtros
    if busca:
        query = query.filter(
            or_(
                Membro.nome_completo.ilike(f'%{busca}%'),
                Membro.email.ilike(f'%{busca}%'),
                Membro.telefone.ilike(f'%{busca}%')
            )
        )
    
    if status:
        query = query.filter_by(status_eclesiastico=status)
    
    if cargo:
        query = query.filter_by(cargo_eclesiastico=cargo)
    
    if estado_civil:
        query = query.filter_by(estado_civil=estado_civil)
    
    # Ordenação
    if ordenar == 'nome':
        query = query.order_by(Membro.nome_completo.asc())
    elif ordenar == 'nome_desc':
        query = query.order_by(Membro.nome_completo.desc())
    elif ordenar == 'data_entrada':
        query = query.order_by(Membro.data_entrada.desc())
    elif ordenar == 'cargo':
        query = query.order_by(Membro.cargo_eclesiastico.asc(), Membro.nome_completo.asc())
    else:
        query = query.order_by(Membro.nome_completo.asc())
    
    membros = query.all()
    
    # Estatísticas
    total_membros = len(membros)
    total_ativos = sum(1 for m in membros if m.status_eclesiastico == 'Ativo')
    total_batizados = sum(1 for m in membros if m.data_batismo is not None)
    total_carteirinha = sum(1 for m in membros if m.carteirinha_validade is not None)
    
    # Verificar se há filtros ativos
    filtros_ativos = any([busca, status, cargo, estado_civil])
    filtros = {
        'busca': busca,
        'status': status,
        'cargo': cargo,
        'estado_civil': estado_civil
    }
    
    # Configurações da igreja
    from models_config import Configuracao
    config = {
        'nome_igreja': Configuracao.obter('igreja_nome'),
        'razao_social': Configuracao.obter('igreja_razao_social'),
        'cnpj': Configuracao.obter('igreja_cnpj'),
        'endereco': Configuracao.obter('igreja_endereco'),
        'telefone': Configuracao.obter('igreja_telefone'),
        'email': Configuracao.obter('igreja_email'),
        'site': Configuracao.obter('igreja_site'),
        'logo': Configuracao.obter('logo_igreja')
    }
    
    return render_template('membros/lista_impressao.html',
                         membros=membros,
                         total_membros=total_membros,
                         total_ativos=total_ativos,
                         total_batizados=total_batizados,
                         total_carteirinha=total_carteirinha,
                         filtros_ativos=filtros_ativos,
                         filtros=filtros,
                         mostrar_assinatura=mostrar_assinatura,
                         config=config)


@membros_bp.route('/novo', methods=['GET', 'POST'])
@login_required
def novo():
    if request.method == 'POST':
        try:
            membro = Membro(
                nome_completo=request.form.get('nome_completo'),
                data_nascimento=datetime.strptime(request.form.get('data_nascimento'), '%Y-%m-%d').date() if request.form.get('data_nascimento') else None,
                cpf=request.form.get('cpf'),
                rg=request.form.get('rg'),
                filiacao_pai=request.form.get('filiacao_pai'),
                filiacao_mae=request.form.get('filiacao_mae'),
                nacionalidade=request.form.get('nacionalidade'),
                naturalidade=request.form.get('naturalidade'),
                telefone=request.form.get('telefone'),
                whatsapp=request.form.get('whatsapp'),
                email=request.form.get('email'),
                estado_civil=request.form.get('estado_civil', 'Solteiro'),
                status_eclesiastico=request.form.get('status_eclesiastico', 'Ativo'),
                cargo_eclesiastico=request.form.get('cargo_eclesiastico', 'Membro'),
                profissao=request.form.get('profissao'),
                escolaridade=request.form.get('escolaridade'),
                aceita_comunicacoes=bool(request.form.get('aceita_comunicacoes')),
                observacoes=request.form.get('observacoes'),
                criado_por=current_user.id
            )
            
            # Datas opcionais
            if request.form.get('data_conversao'):
                membro.data_conversao = datetime.strptime(request.form.get('data_conversao'), '%Y-%m-%d').date()
            if request.form.get('data_batismo'):
                membro.data_batismo = datetime.strptime(request.form.get('data_batismo'), '%Y-%m-%d').date()
            if request.form.get('data_entrada'):
                membro.data_entrada = datetime.strptime(request.form.get('data_entrada'), '%Y-%m-%d').date()
            
            db.session.add(membro)
            db.session.flush()  # Gera o ID do membro sem fazer commit
            
            # Criar endereço se algum campo foi preenchido
            cep = request.form.get('cep')
            logradouro = request.form.get('endereco')  # Nome do campo no formulário
            numero = request.form.get('numero')
            complemento = request.form.get('complemento')
            bairro = request.form.get('bairro')
            cidade = request.form.get('cidade')
            uf = request.form.get('uf')
            
            if any([cep, logradouro, cidade, uf]):
                endereco = Endereco(
                    membro_id=membro.id,
                    cep=cep,
                    logradouro=logradouro,
                    numero=numero,
                    complemento=complemento,
                    bairro=bairro,
                    cidade=cidade,
                    uf=uf
                )
                db.session.add(endereco)
            
            db.session.commit()
            
            # Processar foto de perfil após criar o membro (para ter o ID)
            if 'foto_perfil' in request.files:
                file = request.files['foto_perfil']
                if file and file.filename:
                    # Extensão do arquivo
                    ext = os.path.splitext(file.filename)[1].lower()
                    if ext in ['.jpg', '.jpeg', '.png', '.gif']:
                        # Nome do arquivo: membro_{id}.{extensão}
                        filename = f'membro_{membro.id}{ext}'
                        
                        # Diretório de upload
                        upload_dir = os.path.join('static', 'uploads', 'membros')
                        os.makedirs(upload_dir, exist_ok=True)
                        
                        # Caminho completo do arquivo
                        filepath = os.path.join(upload_dir, filename)
                        
                        # Salvar arquivo
                        file.save(filepath)
                        
                        # Atualizar o registro do membro
                        membro.foto_perfil = filename
                        db.session.commit()
            
            # Registrar no histórico
            historico = HistoricoMembro(
                membro_id=membro.id,
                tipo_evento='Cadastro',
                descricao=f'Membro cadastrado por {current_user.nome}'
            )
            db.session.add(historico)
            db.session.commit()
            
            # 🔔 Criar notificação para líderes sobre novo membro
            from models import Usuario
            lideres = Usuario.query.filter_by(role_id=1).all()  # Administradores
            
            for lider in lideres:
                if lider.id != current_user.id:  # Não notificar quem cadastrou
                    criar_notificacao(
                        usuario_id=lider.id,
                        titulo='Novo Membro Cadastrado',
                        mensagem=f'{membro.nome_completo} foi cadastrado no sistema por {current_user.nome}',
                        tipo='sucesso',
                        icone='bi-person-plus-fill',
                        link=f'/membros/{membro.id}'
                    )
            db.session.commit()
            
            flash('Membro cadastrado com sucesso!', 'success')
            return redirect(url_for('membros.visualizar', id=membro.id))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao cadastrar membro: {str(e)}', 'danger')
    
    return render_template('membros/formulario.html', membro=None)

@membros_bp.route('/<int:id>')
@login_required
def visualizar(id):
    membro = Membro.query.get_or_404(id)
    historico = HistoricoMembro.query.filter_by(membro_id=id).order_by(HistoricoMembro.data_registro.desc()).all()
    return render_template('membros/visualizar.html', membro=membro, historico=historico)

@membros_bp.route('/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def editar(id):
    membro = Membro.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            # Processar foto de perfil
            if 'foto_perfil' in request.files:
                file = request.files['foto_perfil']
                if file and file.filename:
                    # Extensão do arquivo
                    ext = os.path.splitext(file.filename)[1].lower()
                    if ext in ['.jpg', '.jpeg', '.png', '.gif']:
                        # Nome do arquivo: membro_{id}.{extensão}
                        filename = f'membro_{membro.id}{ext}'
                        
                        # Diretório de upload
                        upload_dir = os.path.join('static', 'uploads', 'membros')
                        os.makedirs(upload_dir, exist_ok=True)
                        
                        # Remover foto antiga se existir
                        if membro.foto_perfil:
                            old_filepath = os.path.join(upload_dir, membro.foto_perfil)
                            if os.path.exists(old_filepath):
                                os.remove(old_filepath)
                        
                        # Caminho completo do novo arquivo
                        filepath = os.path.join(upload_dir, filename)
                        
                        # Salvar arquivo
                        file.save(filepath)
                        
                        # Atualizar o nome do arquivo
                        membro.foto_perfil = filename
            
            membro.nome_completo = request.form.get('nome_completo')
            membro.cpf = request.form.get('cpf')
            membro.rg = request.form.get('rg')
            membro.filiacao_pai = request.form.get('filiacao_pai')
            membro.filiacao_mae = request.form.get('filiacao_mae')
            membro.nacionalidade = request.form.get('nacionalidade')
            membro.naturalidade = request.form.get('naturalidade')
            membro.telefone = request.form.get('telefone')
            membro.whatsapp = request.form.get('whatsapp')
            membro.email = request.form.get('email')
            
            # Atualizar ou criar endereço
            cep = request.form.get('cep')
            logradouro = request.form.get('endereco')  # Nome do campo no formulário
            numero = request.form.get('numero')
            complemento = request.form.get('complemento')
            bairro = request.form.get('bairro')
            cidade = request.form.get('cidade')
            uf = request.form.get('uf')
            
            # Se algum campo de endereço foi preenchido
            if any([cep, logradouro, cidade, uf]):
                if membro.endereco_obj:
                    # Atualizar endereço existente
                    membro.endereco_obj.cep = cep
                    membro.endereco_obj.logradouro = logradouro
                    membro.endereco_obj.numero = numero
                    membro.endereco_obj.complemento = complemento
                    membro.endereco_obj.bairro = bairro
                    membro.endereco_obj.cidade = cidade
                    membro.endereco_obj.uf = uf
                else:
                    # Criar novo endereço
                    novo_endereco = Endereco(
                        membro_id=membro.id,
                        cep=cep,
                        logradouro=logradouro,
                        numero=numero,
                        complemento=complemento,
                        bairro=bairro,
                        cidade=cidade,
                        uf=uf
                    )
                    db.session.add(novo_endereco)
            
            membro.estado_civil = request.form.get('estado_civil')
            membro.status_eclesiastico = request.form.get('status_eclesiastico')
            membro.cargo_eclesiastico = request.form.get('cargo_eclesiastico')
            membro.profissao = request.form.get('profissao')
            membro.escolaridade = request.form.get('escolaridade')
            membro.aceita_comunicacoes = bool(request.form.get('aceita_comunicacoes'))
            membro.observacoes = request.form.get('observacoes')
            
            if request.form.get('data_nascimento'):
                membro.data_nascimento = datetime.strptime(request.form.get('data_nascimento'), '%Y-%m-%d').date()
            if request.form.get('data_conversao'):
                membro.data_conversao = datetime.strptime(request.form.get('data_conversao'), '%Y-%m-%d').date()
            if request.form.get('data_batismo'):
                membro.data_batismo = datetime.strptime(request.form.get('data_batismo'), '%Y-%m-%d').date()
            if request.form.get('data_entrada'):
                membro.data_entrada = datetime.strptime(request.form.get('data_entrada'), '%Y-%m-%d').date()
            
            db.session.commit()
            
            # Registrar no histórico
            historico = HistoricoMembro(
                membro_id=membro.id,
                tipo_evento='Atualização',
                descricao=f'Dados atualizados por {current_user.nome}'
            )
            db.session.add(historico)
            db.session.commit()
            
            flash('Membro atualizado com sucesso!', 'success')
            return redirect(url_for('membros.editar', id=membro.id))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao atualizar membro: {str(e)}', 'danger')
    
    return render_template('membros/formulario.html', membro=membro)

@membros_bp.route('/<int:id>/excluir', methods=['POST'])
@login_required
def excluir(id):
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('membros.index'))
    
    membro = Membro.query.get_or_404(id)
    
    try:
        # Atualizar status ao invés de excluir
        membro.status_eclesiastico = 'Inativo'
        db.session.commit()
        
        flash('Membro inativado com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao inativar membro: {str(e)}', 'danger')
    
    return redirect(url_for('membros.index'))


# ========== SISTEMA DE CARTEIRINHA ==========

@membros_bp.route('/<int:id>/gerar-carteirinha', methods=['POST'])
@login_required
def gerar_carteirinha(id):
    """Gera carteirinha do membro"""
    membro = Membro.query.get_or_404(id)
    
    try:
        # Gerar número do membro se não existir
        if not membro.numero_membro:
            membro.numero_membro = membro.gerar_numero_membro()
        
        # Gerar código para QR Code se não existir
        if not membro.carteirinha_codigo:
            membro.carteirinha_codigo = membro.gerar_codigo_carteirinha()
        
        # Definir validade (1 ano a partir de hoje)
        membro.carteirinha_validade = datetime.now().date() + timedelta(days=365)
        membro.carteirinha_emitida_em = datetime.now()
        
        db.session.commit()
        
        # Registrar no histórico
        historico = HistoricoMembro(
            membro_id=membro.id,
            tipo_evento='Carteirinha Emitida',
            descricao=f'Carteirinha gerada por {current_user.nome}. Validade: {membro.carteirinha_validade.strftime("%d/%m/%Y")}'
        )
        db.session.add(historico)
        db.session.commit()
        
        flash(f'Carteirinha gerada com sucesso! Válida até {membro.carteirinha_validade.strftime("%d/%m/%Y")}', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao gerar carteirinha: {str(e)}', 'danger')
    
    return redirect(url_for('membros.visualizar', id=membro.id))


@membros_bp.route('/<int:id>/carteirinha/download')
@login_required
def download_carteirinha(id):
    """Gera PDF da carteirinha para download"""
    return _gerar_pdf_carteirinha(id, inline=False)


@membros_bp.route('/<int:id>/carteirinha/preview')
@login_required
def preview_carteirinha(id):
    """Gera PDF da carteirinha para visualização (inline)"""
    return _gerar_pdf_carteirinha(id, inline=True)


def _gerar_pdf_carteirinha(id, inline=False):
    """Função auxiliar para gerar PDF da carteirinha PROFISSIONAL"""
    membro = Membro.query.get_or_404(id)
    
    if not membro.carteirinha_codigo:
        flash('Carteirinha não foi gerada ainda. Clique em "Gerar Carteirinha" primeiro.', 'warning')
        return redirect(url_for('membros.visualizar', id=membro.id))
    
    # Criar PDF em memória
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=(85.6*mm, 53.98*mm))
    
    # Configurações
    from models_config import Configuracao
    igreja_nome = Configuracao.obter('igreja_nome', 'MEVAM')
    logo_path = Configuracao.obter('logo_igreja', None)
    
    # ============================================
    # FRENTE DA CARTEIRINHA - DESIGN PROFISSIONAL
    # ============================================
    
    # FUNDO COM TEXTURA DE SEGURANÇA (Guilloche Pattern)
    c.setFillColorRGB(0.97, 0.97, 0.98)  # Cinza muito claro azulado
    c.rect(0, 0, 85.6*mm, 53.98*mm, fill=True)
    
    # Padrão Guilloche - Linhas diagonais de segurança
    c.setStrokeColorRGB(0.85, 0.88, 0.92)
    c.setLineWidth(0.2)
    for i in range(0, 90, 2):
        c.line(i*mm, 0, i*mm, 54*mm)
    for i in range(0, 60, 2):
        c.line(0, i*mm, 86*mm, i*mm)
    
    # Padrão diagonal de segurança
    c.setStrokeColorRGB(0.88, 0.90, 0.94)
    c.setLineWidth(0.15)
    for i in range(-60, 100, 3):
        c.line(i*mm, 0, (i+60)*mm, 60*mm)
    
    # BORDA DUPLA ORNAMENTAL (Efeito de Moldura)
    c.setStrokeColorRGB(0.1, 0.1, 0.1)
    c.setLineWidth(1.5)
    c.rect(1*mm, 1*mm, 83.6*mm, 51.98*mm, fill=False, stroke=True)
    
    c.setStrokeColorRGB(0.7, 0.7, 0.7)
    c.setLineWidth(0.5)
    c.rect(2*mm, 2*mm, 81.6*mm, 49.98*mm, fill=False, stroke=True)
    
    # MARCA D'ÁGUA - Logo MEVAM com baixa opacidade
    if logo_path and os.path.exists(os.path.join('static', logo_path)):
        try:
            c.saveState()
            c.setFillAlpha(0.12)  # 12% de opacidade
            logo_marca = ImageReader(os.path.join('static', logo_path))
            c.drawImage(logo_marca, 25*mm, 15*mm, width=35*mm, height=25*mm, 
                       preserveAspectRatio=True, mask='auto')
            c.restoreState()
        except:
            pass
    
    # CABEÇALHO PREMIUM - Gradiente azul escuro
    c.setFillColorRGB(0.05, 0.25, 0.45)  # Azul naval profundo
    c.rect(3*mm, 43*mm, 79.6*mm, 9*mm, fill=True)
    
    # Borda dourada no cabeçalho
    c.setStrokeColorRGB(0.72, 0.65, 0.35)  # Tom dourado
    c.setLineWidth(0.8)
    c.rect(3*mm, 43*mm, 79.6*mm, 9*mm, fill=False, stroke=True)
    
    # Logo da igreja (posição premium)
    if logo_path and os.path.exists(os.path.join('static', logo_path)):
        try:
            logo_img = ImageReader(os.path.join('static', logo_path))
            # Borda branca ao redor da logo
            c.setFillColorRGB(1, 1, 1)
            c.circle(8*mm, 47.5*mm, 3.5*mm, fill=True)
            c.drawImage(logo_img, 5*mm, 45*mm, width=6*mm, height=5*mm, 
                       preserveAspectRatio=True, mask='auto')
        except:
            pass
    
    # Nome da igreja - TIPOGRAFIA PREMIUM (Serifa simulada)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Times-Bold", 11)
    c.drawCentredString(42.8*mm, 47.5*mm, igreja_nome.upper())
    c.setFont("Times-Roman", 6)
    c.drawCentredString(42.8*mm, 44.5*mm, "Missões Evangelisticas Vinde Amados Meus")
    
    # FOTO DO MEMBRO - Reposicionada abaixo do cabeçalho com espaço claro
    foto_x = 6*mm
    foto_y = 16*mm  # Distância segura do cabeçalho
    foto_width = 18*mm
    foto_height = 22*mm
    
    # Fundo branco atrás da foto
    c.setFillColorRGB(1, 1, 1)
    c.rect(foto_x-1*mm, foto_y-1*mm, foto_width+2*mm, foto_height+2*mm, fill=True)
    
    # Moldura dupla na foto
    c.setStrokeColorRGB(0.1, 0.1, 0.1)
    c.setLineWidth(1.5)
    c.rect(foto_x-1*mm, foto_y-1*mm, foto_width+2*mm, foto_height+2*mm, fill=False)
    
    c.setStrokeColorRGB(0.85, 0.85, 0.85)
    c.setLineWidth(0.4)
    c.rect(foto_x-0.5*mm, foto_y-0.5*mm, foto_width+1*mm, foto_height+1*mm, fill=False)
    
    # Desenhar foto ou placeholder
    if membro.foto_perfil:
        # Construir caminho completo da foto
        foto_path = os.path.join('static', 'uploads', 'membros', membro.foto_perfil)
        if os.path.exists(foto_path):
            try:
                img = ImageReader(foto_path)
                c.drawImage(img, foto_x, foto_y, width=foto_width, height=foto_height, 
                           preserveAspectRatio=True, mask='auto')
            except Exception as e:
                # Placeholder cinza se houver erro ao carregar
                c.setFillColorRGB(0.85, 0.85, 0.87)
                c.rect(foto_x, foto_y, foto_width, foto_height, fill=True)
                c.setFillColorRGB(0.5, 0.5, 0.5)
                c.setFont("Helvetica", 6)
                c.drawCentredString(foto_x + foto_width/2, foto_y + foto_height/2, "Erro")
        else:
            # Placeholder - arquivo não encontrado
            c.setFillColorRGB(0.85, 0.85, 0.87)
            c.rect(foto_x, foto_y, foto_width, foto_height, fill=True)
            c.setFillColorRGB(0.5, 0.5, 0.5)
            c.setFont("Helvetica", 6)
            c.drawCentredString(foto_x + foto_width/2, foto_y + foto_height/2, "Sem Foto")
    else:
        # Placeholder - sem foto cadastrada
        c.setFillColorRGB(0.85, 0.85, 0.87)
        c.rect(foto_x, foto_y, foto_width, foto_height, fill=True)
        c.setFillColorRGB(0.5, 0.5, 0.5)
        c.setFont("Helvetica", 6)
        c.drawCentredString(foto_x + foto_width/2, foto_y + foto_height/2, "Sem Foto")
    
    # DADOS PRINCIPAIS - À DIREITA DA FOTO (SEM SOBREPOSIÇÃO)
    c.setFillColorRGB(0, 0, 0)
    dados_x = 26*mm  # Posição à direita da foto com margem segura
    
    # Nome Completo - DESTAQUE MÁXIMO
    c.setFont("Helvetica-Bold", 11)
    nome_linha1 = membro.nome_completo.upper()[:26]
    c.drawString(dados_x, 36*mm, nome_linha1)
    
    # Cargo Eclesiástico - EM CAIXA ALTA
    c.setFillColorRGB(0.05, 0.25, 0.45)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(dados_x, 32.5*mm, (membro.cargo_eclesiastico or "MEMBRO").upper())
    
    # Box de Validade - DESTACADO EM VERMELHO
    c.setFillColorRGB(0.8, 0.1, 0.1)
    c.rect(dados_x, 27*mm, 52*mm, 4.5*mm, fill=True)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 7.5)
    validade_str = membro.carteirinha_validade.strftime('%d/%m/%Y')
    c.drawString(dados_x + 2*mm, 28.3*mm, f"VÁLIDA ATÉ: {validade_str}")
    
    # RG / Número do Membro
    c.setFillColorRGB(0.2, 0.2, 0.2)
    c.setFont("Helvetica", 7)
    c.drawString(dados_x, 23*mm, f"RG/Nº MEMBRO: {membro.numero_membro or 'N/A'}")
    
    # CPF
    c.drawString(dados_x, 20*mm, f"CPF: {membro.cpf or 'Não informado'}")
    
    # RODAPÉ - Texto legal pequeno
    c.setFillColorRGB(0.3, 0.3, 0.3)
    c.setFont("Helvetica", 5.5)
    texto_rodape = "Esta carteira comprova que o titular é membro ativo em comunhão"
    c.drawCentredString(42.8*mm, 7*mm, texto_rodape)
    
    # Linha de assinatura - estilo premium
    c.setStrokeColorRGB(0.4, 0.4, 0.4)
    c.setLineWidth(0.5)
    c.line(15*mm, 3.5*mm, 70*mm, 3.5*mm)
    c.setFillColorRGB(0.4, 0.4, 0.4)
    c.setFont("Helvetica-Oblique", 5)
    c.drawCentredString(42.8*mm, 1.5*mm, "Assinatura do Identificado")
    
    # ============================================
    # VERSO DA CARTEIRINHA - DESIGN PROFISSIONAL
    # ============================================
    c.showPage()
    
    # FUNDO COM TEXTURA DE SEGURANÇA (igual à frente)
    c.setFillColorRGB(0.97, 0.97, 0.98)
    c.rect(0, 0, 85.6*mm, 53.98*mm, fill=True)
    
    # Padrão Guilloche - Linhas de segurança
    c.setStrokeColorRGB(0.85, 0.88, 0.92)
    c.setLineWidth(0.2)
    for i in range(0, 90, 2):
        c.line(i*mm, 0, i*mm, 54*mm)
    for i in range(0, 60, 2):
        c.line(0, i*mm, 86*mm, i*mm)
    
    c.setStrokeColorRGB(0.88, 0.90, 0.94)
    c.setLineWidth(0.15)
    for i in range(-60, 100, 3):
        c.line(i*mm, 0, (i+60)*mm, 60*mm)
    
    # BORDA DUPLA ORNAMENTAL
    c.setStrokeColorRGB(0.1, 0.1, 0.1)
    c.setLineWidth(1.5)
    c.rect(1*mm, 1*mm, 83.6*mm, 51.98*mm, fill=False, stroke=True)
    
    c.setStrokeColorRGB(0.7, 0.7, 0.7)
    c.setLineWidth(0.5)
    c.rect(2*mm, 2*mm, 81.6*mm, 49.98*mm, fill=False, stroke=True)
    
    # MARCA D'ÁGUA - Logo MEVAM
    if logo_path and os.path.exists(os.path.join('static', logo_path)):
        try:
            c.saveState()
            c.setFillAlpha(0.12)
            logo_marca = ImageReader(os.path.join('static', logo_path))
            c.drawImage(logo_marca, 25*mm, 15*mm, width=35*mm, height=25*mm, 
                       preserveAspectRatio=True, mask='auto')
            c.restoreState()
        except:
            pass
    
    # CABEÇALHO PREMIUM
    c.setFillColorRGB(0.05, 0.25, 0.45)
    c.rect(3*mm, 43*mm, 79.6*mm, 9*mm, fill=True)
    
    c.setStrokeColorRGB(0.72, 0.65, 0.35)
    c.setLineWidth(0.8)
    c.rect(3*mm, 43*mm, 79.6*mm, 9*mm, fill=False, stroke=True)
    
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Times-Bold", 10)
    c.drawCentredString(42.8*mm, 47.5*mm, "MEVAM BRASÍLIA")
    c.setFont("Times-Roman", 6)
    c.drawCentredString(42.8*mm, 44.5*mm, "Carteira de Identificação Religiosa")
    
    # DADOS PESSOAIS - Layout em 2 colunas SEM SOBREPOSIÇÃO COM QR CODE
    c.setFillColorRGB(0, 0, 0)
    
    # Coluna 1 - Esquerda (compacta e organizada)
    y_pos = 39*mm
    c.setFont("Helvetica-Bold", 6)
    c.drawString(5*mm, y_pos, "FILIAÇÃO")
    
    c.setFont("Helvetica", 5)
    y_pos -= 2.3*mm
    pai_txt = (membro.filiacao_pai or 'Não informado')[:28]
    c.drawString(6*mm, y_pos, f"Pai: {pai_txt}")
    y_pos -= 2*mm
    mae_txt = (membro.filiacao_mae or 'Não informado')[:28]
    c.drawString(6*mm, y_pos, f"Mãe: {mae_txt}")
    
    y_pos -= 3.2*mm
    c.setFont("Helvetica-Bold", 6)
    c.drawString(5*mm, y_pos, "DATA DE NASCIMENTO")
    c.setFont("Helvetica", 5)
    y_pos -= 2*mm
    nasc_str = membro.data_nascimento.strftime('%d/%m/%Y') if membro.data_nascimento else 'Não informado'
    c.drawString(6*mm, y_pos, nasc_str)
    
    y_pos -= 3.2*mm
    c.setFont("Helvetica-Bold", 6)
    c.drawString(5*mm, y_pos, "NACIONALIDADE")
    c.setFont("Helvetica", 5)
    y_pos -= 2*mm
    c.drawString(6*mm, y_pos, membro.nacionalidade or "Brasileira")
    
    # Coluna 2 - Direita (LONGE DO QR CODE)
    col2_x = 35*mm  # Posição segura à esquerda do QR
    y_pos = 39*mm
    c.setFont("Helvetica-Bold", 6)
    c.drawString(col2_x, y_pos, "ESTADO CIVIL")
    c.setFont("Helvetica", 5)
    y_pos -= 2.2*mm
    c.drawString(col2_x, y_pos, membro.estado_civil or 'Casado')
    
    y_pos -= 3.5*mm
    c.setFont("Helvetica-Bold", 6)
    c.drawString(col2_x, y_pos, "NATURALIDADE")
    c.setFont("Helvetica", 5)
    y_pos -= 2.2*mm
    nat_txt = (membro.naturalidade or 'Bom Jesus-PI')[:20]
    c.drawString(col2_x, y_pos, nat_txt)
    
    # TEXTOS LEGAIS - Justificados e formatados profissionalmente
    c.setFillColorRGB(0.15, 0.15, 0.15)
    
    # Lei 6.696/1979 - Box destacado
    c.setFillColorRGB(0.95, 0.95, 0.97)
    c.rect(4*mm, 14*mm, 52*mm, 9*mm, fill=True)
    
    c.setFillColorRGB(0.05, 0.05, 0.5)
    c.setFont("Helvetica-Bold", 5.5)
    c.drawString(5*mm, 21.5*mm, "Lei nº 6.696 de 08/10/1979 - Art. 1º § 1º Inciso II")
    
    c.setFillColorRGB(0, 0, 0)
    c.setFont("Helvetica", 5)
    texto1 = "'São equiparadas aos trabalhadores autônomos: os"
    texto2 = "Ministros de Confissão Religiosa e Membros de Instituto"
    texto3 = "de Vida Consagrada'."
    c.drawString(5.5*mm, 19*mm, texto1)
    c.drawString(5.5*mm, 17*mm, texto2)
    c.drawString(5.5*mm, 15*mm, texto3)
    
    # Portaria 1.984 - Box destacado
    c.setFillColorRGB(0.95, 0.95, 0.97)
    c.rect(4*mm, 3*mm, 52*mm, 10*mm, fill=True)
    
    c.setFillColorRGB(0.05, 0.05, 0.5)
    c.setFont("Helvetica-Bold", 5.5)
    c.drawString(5*mm, 11.5*mm, "Portaria 1.984 - Previdência Social - 01/01/1980")
    
    c.setFillColorRGB(0, 0, 0)
    c.setFont("Helvetica", 5)
    texto4 = "'Considera-se Ministros de Confissão Religiosa, aqueles"
    texto5 = "que consagram sua vida ao serviço de Deus e do próximo"
    texto6 = "com ou sem ordenação (...) desde que aprovados para o"
    texto7 = "exercício de suas funções pela autoridade competente'."
    c.drawString(5.5*mm, 9*mm, texto4)
    c.drawString(5.5*mm, 7*mm, texto5)
    c.drawString(5.5*mm, 5*mm, texto6)
    c.drawString(5.5*mm, 3.5*mm, texto7)
    
    # QR CODE - MOVIDO PARA CANTO INFERIOR DIREITO
    url_validacao = f"{request.host_url}membros/validar/{membro.carteirinha_codigo}"
    qr = qrcode.QRCode(version=1, box_size=10, border=1)
    qr.add_data(url_validacao)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")
    
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format='PNG')
    qr_buffer.seek(0)
    
    # Posição no canto inferior direito
    qr_x = 60*mm
    qr_y = 3*mm  # Parte inferior
    qr_size = 20*mm
    
    # Moldura no QR Code
    c.setStrokeColorRGB(0.05, 0.25, 0.45)
    c.setLineWidth(1)
    c.rect(qr_x - 1*mm, qr_y - 1*mm, qr_size + 2*mm, qr_size + 2*mm, fill=False, stroke=True)
    
    # Fundo branco
    c.setFillColorRGB(1, 1, 1)
    c.rect(qr_x - 0.5*mm, qr_y - 0.5*mm, qr_size + 1*mm, qr_size + 1*mm, fill=True)
    
    # QR Code
    c.drawImage(ImageReader(qr_buffer), qr_x, qr_y, width=qr_size, height=qr_size)
    
    # Texto acima do QR Code - 3 linhas, espaçamento maior e destaque
    label_top = qr_y + qr_size + 4.2*mm
    c.setFillColorRGB(0.05, 0.25, 0.45)
    c.setFont("Helvetica-Bold", 6.2)
    c.drawCentredString(qr_x + qr_size/2, label_top, "VALIDAÇÃO DIGITAL")

    c.setFont("Helvetica", 4.3)
    c.setFillColorRGB(0.2, 0.2, 0.2)
    c.drawCentredString(qr_x + qr_size/2, label_top - 1.6*mm, "Escaneie para verificar")
    c.drawCentredString(qr_x + qr_size/2, label_top - 3.0*mm, "autenticidade")
    
    # Salvar PDF (uma única vez!)
    c.save()
    buffer.seek(0)
    
    response = make_response(buffer.read())
    response.headers['Content-Type'] = 'application/pdf'
    
    if inline:
        response.headers['Content-Disposition'] = f'inline; filename=carteirinha_{membro.numero_membro}.pdf'
    else:
        response.headers['Content-Disposition'] = f'attachment; filename=carteirinha_{membro.numero_membro}.pdf'
    
    return response


# ========== VALIDAÇÃO PÚBLICA DA CARTEIRINHA ==========

@membros_bp.route('/<int:id>/imprimir-ficha')
@login_required
def imprimir_ficha(id):
    """Renderiza ficha de membro para impressão"""
    from models_config import Configuracao
    
    membro = Membro.query.get_or_404(id)
    historico = HistoricoMembro.query.filter_by(membro_id=id).order_by(HistoricoMembro.data_registro.desc()).limit(5).all()
    
    # Configurações da igreja
    config = {
        'nome_igreja': Configuracao.obter('igreja_nome'),
        'razao_social': Configuracao.obter('igreja_razao_social'),
        'cnpj': Configuracao.obter('igreja_cnpj'),
        'endereco': Configuracao.obter('igreja_endereco'),
        'telefone': Configuracao.obter('igreja_telefone'),
        'email': Configuracao.obter('igreja_email'),
        'site': Configuracao.obter('igreja_site'),
        'logo': Configuracao.obter('logo_igreja')
    }
    
    return render_template('membros/ficha_impressao.html', membro=membro, historico=historico, config=config)


@membros_bp.route('/validar/<codigo>')
def validar_carteirinha(codigo):
    """Página pública para validar carteirinha via QR Code"""
    membro = Membro.query.filter_by(carteirinha_codigo=codigo).first()
    
    if not membro:
        return render_template('membros/validacao_carteirinha.html', 
                             valida=False, 
                             mensagem='Código inválido. Carteirinha não encontrada.')
    
    # Verificar se está válida
    valida = membro.carteirinha_valida()
    
    if not valida:
        if membro.status_eclesiastico != 'Ativo':
            mensagem = 'Membro não está mais ativo na igreja.'
        elif not membro.carteirinha_validade or membro.carteirinha_validade < datetime.now().date():
            mensagem = f'Carteirinha vencida. Validade expirou em {membro.carteirinha_validade.strftime("%d/%m/%Y") if membro.carteirinha_validade else "data não informada"}.'
        else:
            mensagem = 'Carteirinha inválida.'
    else:
        mensagem = 'Carteirinha válida!'
    
    return render_template('membros/validacao_carteirinha.html',
                         valida=valida,
                         mensagem=mensagem,
                         membro=membro if valida else None)
