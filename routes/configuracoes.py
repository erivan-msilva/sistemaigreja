from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models_config import Configuracao, DepartamentoFinanceiro, CategoriaFinanceira, MetodosPagamento
from extensions import db
from datetime import datetime
from werkzeug.utils import secure_filename
import os

configuracoes_bp = Blueprint('configuracoes', __name__, url_prefix='/configuracoes')

@configuracoes_bp.route('/')
@login_required
def index():
    """Página principal de configurações"""
    if not current_user.is_admin():
        flash('Acesso negado. Apenas administradores podem acessar as configurações.', 'danger')
        return redirect(url_for('dashboard.index'))
    
    # Buscar configurações por categoria
    configs_geral = Configuracao.query.filter_by(categoria='geral').all()
    configs_financeiro = Configuracao.query.filter_by(categoria='financeiro').all()
    configs_notificacoes = Configuracao.query.filter_by(categoria='notificacoes').all()
    configs_aparencia = Configuracao.query.filter_by(categoria='aparencia').all()
    
    # Buscar departamentos
    departamentos = DepartamentoFinanceiro.query.order_by(DepartamentoFinanceiro.ordem).all()
    
    # Buscar categorias financeiras
    categorias_entrada = CategoriaFinanceira.query.filter_by(tipo='Entrada').order_by(CategoriaFinanceira.ordem).all()
    categorias_saida = CategoriaFinanceira.query.filter_by(tipo='Saida').order_by(CategoriaFinanceira.ordem).all()
    
    # Buscar métodos de pagamento
    metodos_pagamento = MetodosPagamento.query.order_by(MetodosPagamento.ordem).all()
    
    # Buscar logo atual
    logo_atual = Configuracao.obter('logo_igreja', None)
    
    return render_template('configuracoes/index.html',
                         configs_geral=configs_geral,
                         configs_financeiro=configs_financeiro,
                         configs_notificacoes=configs_notificacoes,
                         configs_aparencia=configs_aparencia,
                         departamentos=departamentos,
                         categorias_entrada=categorias_entrada,
                         categorias_saida=categorias_saida,
                         metodos_pagamento=metodos_pagamento,
                         logo_atual=logo_atual)


@configuracoes_bp.route('/salvar', methods=['POST'])
@login_required
def salvar():
    """Salva as configurações gerais"""
    if not current_user.is_admin():
        return jsonify({'erro': 'Acesso negado'}), 403
    
    try:
        # DEBUG: Verificar o que está chegando
        print("=== DEBUG UPLOAD LOGO ===")
        print(f"Files recebidos: {list(request.files.keys())}")
        
        # Processar upload de logo
        if 'logo_igreja' in request.files:
            file = request.files['logo_igreja']
            print(f"Arquivo: {file}")
            print(f"Filename: {file.filename}")
            print(f"Content-Type: {file.content_type}")
            
            if file and file.filename:
                filename = secure_filename(file.filename)
                print(f"Filename seguro: {filename}")
                
                # Garantir extensão de imagem
                if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
                    upload_folder = os.path.join('static', 'uploads', 'config')
                    os.makedirs(upload_folder, exist_ok=True)
                    
                    # Salvar com nome padronizado + timestamp para evitar cache
                    ext = filename.rsplit('.', 1)[1].lower()
                    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
                    logo_filename = f'logo_igreja_{timestamp}.{ext}'
                    filepath = os.path.join(upload_folder, logo_filename)
                    
                    print(f"Salvando em: {filepath}")
                    file.save(filepath)
                    print(f"Arquivo salvo com sucesso!")
                    
                    # Salvar caminho relativo no banco
                    logo_path = f'uploads/config/{logo_filename}'
                    Configuracao.definir(
                        chave='logo_igreja', 
                        valor=logo_path, 
                        tipo='texto', 
                        categoria='geral', 
                        descricao='Logo da Igreja'
                    )
                    print(f"Configuração salva: {logo_path}")
                    
                    flash('Logo atualizada com sucesso!', 'success')
                else:
                    print(f"Extensão não permitida: {filename}")
                    flash('Formato de arquivo não permitido. Use PNG, JPG, JPEG, GIF ou WEBP.', 'warning')
            else:
                print("Arquivo vazio ou sem filename")
        else:
            print("Campo 'logo_igreja' não encontrado nos files")
        
        # Processar cada configuração enviada
        for chave in request.form:
            if chave.startswith('config_'):
                chave_config = chave.replace('config_', '')
                valor = request.form[chave]
                
                config = Configuracao.query.filter_by(chave=chave_config).first()
                if config and config.editavel:
                    config.valor = valor
                    config.updated_at = datetime.utcnow()
        
        db.session.commit()
        flash('Configurações salvas com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao salvar configurações: {str(e)}', 'danger')
    
    return redirect(url_for('configuracoes.index'))


# ========== DEPARTAMENTOS ==========

@configuracoes_bp.route('/departamento/novo', methods=['POST'])
@login_required
def novo_departamento():
    """Adiciona um novo departamento"""
    if not current_user.is_admin():
        return jsonify({'erro': 'Acesso negado'}), 403
    
    try:
        # Obter próxima ordem
        max_ordem = db.session.query(db.func.max(DepartamentoFinanceiro.ordem)).scalar() or 0
        
        departamento = DepartamentoFinanceiro(
            nome=request.form['nome'],
            descricao=request.form.get('descricao', ''),
            responsavel_nome=request.form.get('responsavel_nome', ''),
            responsavel_telefone=request.form.get('responsavel_telefone', ''),
            responsavel_email=request.form.get('responsavel_email', ''),
            cor_identificacao=request.form.get('cor_identificacao', '#007bff'),
            ativo=True,
            ordem=max_ordem + 1
        )
        
        db.session.add(departamento)
        db.session.commit()
        
        flash(f'Departamento "{departamento.nome}" criado com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao criar departamento: {str(e)}', 'danger')
    
    return redirect(url_for('configuracoes.index'))


@configuracoes_bp.route('/departamento/<int:id>/editar', methods=['POST'])
@login_required
def editar_departamento(id):
    """Edita um departamento"""
    if not current_user.is_admin():
        return jsonify({'erro': 'Acesso negado'}), 403
    
    departamento = DepartamentoFinanceiro.query.get_or_404(id)
    
    try:
        departamento.nome = request.form['nome']
        departamento.descricao = request.form.get('descricao', '')
        departamento.responsavel_nome = request.form.get('responsavel_nome', '')
        departamento.responsavel_telefone = request.form.get('responsavel_telefone', '')
        departamento.responsavel_email = request.form.get('responsavel_email', '')
        departamento.cor_identificacao = request.form.get('cor_identificacao', '#007bff')
        departamento.ativo = request.form.get('ativo') == 'on'
        departamento.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        flash(f'Departamento "{departamento.nome}" atualizado com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao atualizar departamento: {str(e)}', 'danger')
    
    return redirect(url_for('configuracoes.index'))


@configuracoes_bp.route('/departamento/<int:id>/excluir', methods=['POST'])
@login_required
def excluir_departamento(id):
    """Exclui um departamento"""
    if not current_user.is_admin():
        return jsonify({'erro': 'Acesso negado'}), 403
    
    departamento = DepartamentoFinanceiro.query.get_or_404(id)
    
    try:
        # Verificar se há orçamentos vinculados
        if departamento.orcamentos.count() > 0:
            flash('Não é possível excluir este departamento pois há orçamentos vinculados.', 'warning')
        else:
            nome = departamento.nome
            db.session.delete(departamento)
            db.session.commit()
            flash(f'Departamento "{nome}" excluído com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir departamento: {str(e)}', 'danger')
    
    return redirect(url_for('configuracoes.index'))


# ========== CATEGORIAS FINANCEIRAS ==========

@configuracoes_bp.route('/categoria/nova', methods=['POST'])
@login_required
def nova_categoria():
    """Adiciona uma nova categoria financeira"""
    if not current_user.is_admin():
        return jsonify({'erro': 'Acesso negado'}), 403
    
    try:
        tipo = request.form['tipo']
        max_ordem = db.session.query(db.func.max(CategoriaFinanceira.ordem)).filter_by(tipo=tipo).scalar() or 0
        
        categoria = CategoriaFinanceira(
            nome=request.form['nome'],
            tipo=tipo,
            descricao=request.form.get('descricao', ''),
            icone=request.form.get('icone', 'bi-circle'),
            cor=request.form.get('cor', '#6c757d'),
            ativo=True,
            ordem=max_ordem + 1
        )
        
        db.session.add(categoria)
        db.session.commit()
        
        flash(f'Categoria "{categoria.nome}" criada com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao criar categoria: {str(e)}', 'danger')
    
    return redirect(url_for('configuracoes.index'))


@configuracoes_bp.route('/categoria/<int:id>/excluir', methods=['POST'])
@login_required
def excluir_categoria(id):
    """Exclui uma categoria financeira"""
    if not current_user.is_admin():
        return jsonify({'erro': 'Acesso negado'}), 403
    
    categoria = CategoriaFinanceira.query.get_or_404(id)
    
    try:
        nome = categoria.nome
        db.session.delete(categoria)
        db.session.commit()
        flash(f'Categoria "{nome}" excluída com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir categoria: {str(e)}', 'danger')
    
    return redirect(url_for('configuracoes.index'))


# ========== MÉTODOS DE PAGAMENTO ==========

@configuracoes_bp.route('/metodo-pagamento/novo', methods=['POST'])
@login_required
def novo_metodo_pagamento():
    """Adiciona um novo método de pagamento"""
    if not current_user.is_admin():
        return jsonify({'erro': 'Acesso negado'}), 403
    
    try:
        max_ordem = db.session.query(db.func.max(MetodosPagamento.ordem)).scalar() or 0
        
        metodo = MetodosPagamento(
            nome=request.form['nome'],
            descricao=request.form.get('descricao', ''),
            icone=request.form.get('icone', 'bi-credit-card'),
            ativo=True,
            taxa_percentual=float(request.form.get('taxa_percentual', 0)),
            taxa_fixa=float(request.form.get('taxa_fixa', 0)),
            ordem=max_ordem + 1
        )
        
        db.session.add(metodo)
        db.session.commit()
        
        flash(f'Método de pagamento "{metodo.nome}" criado com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao criar método de pagamento: {str(e)}', 'danger')
    
    return redirect(url_for('configuracoes.index'))


@configuracoes_bp.route('/metodo-pagamento/<int:id>/excluir', methods=['POST'])
@login_required
def excluir_metodo_pagamento(id):
    """Exclui um método de pagamento"""
    if not current_user.is_admin():
        return jsonify({'erro': 'Acesso negado'}), 403
    
    metodo = MetodosPagamento.query.get_or_404(id)
    
    try:
        nome = metodo.nome
        db.session.delete(metodo)
        db.session.commit()
        flash(f'Método de pagamento "{nome}" excluído com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir método de pagamento: {str(e)}', 'danger')
    
    return redirect(url_for('configuracoes.index'))


# ========== INICIALIZAÇÃO DE CONFIGURAÇÕES PADRÃO ==========

@configuracoes_bp.route('/inicializar', methods=['POST'])
@login_required
def inicializar_configuracoes():
    """Restaura todas as configurações para os valores padrão do sistema"""
    if not current_user.is_admin():
        return jsonify({'erro': 'Acesso negado'}), 403
    
    try:
        # Configurações Gerais
        configuracoes_padrao = [
            # Geral
            ('igreja_nome', 'MEVAM - Ministério Evangélico Visão e Ação Mundial', 'texto', 'geral', 'Nome da igreja'),
            ('igreja_cnpj', '', 'texto', 'geral', 'CNPJ da igreja'),
            ('igreja_endereco', '', 'texto', 'geral', 'Endereço completo'),
            ('igreja_telefone', '', 'texto', 'geral', 'Telefone principal'),
            ('igreja_email', '', 'email', 'geral', 'E-mail principal'),
            ('igreja_site', '', 'url', 'geral', 'Website'),
            
            # Financeiro
            ('moeda_simbolo', 'R$', 'texto', 'financeiro', 'Símbolo da moeda'),
            ('moeda_codigo', 'BRL', 'texto', 'financeiro', 'Código ISO da moeda'),
            ('exercicio_fiscal_inicio', '01', 'numero', 'financeiro', 'Mês de início do exercício fiscal'),
            ('orcamento_alertar_em', '80', 'numero', 'financeiro', 'Percentual de alerta de orçamento (%)'),
            ('permitir_saldo_negativo', 'false', 'booleano', 'financeiro', 'Permitir saldo negativo'),
            ('dias_vencimento_padrao', '30', 'numero', 'financeiro', 'Dias para vencimento padrão'),
            
            # Notificações
            ('notificar_vencimento', 'true', 'booleano', 'notificacoes', 'Notificar sobre vencimentos'),
            ('notificar_dias_antecedencia', '3', 'numero', 'notificacoes', 'Dias de antecedência para notificar'),
            ('notificar_orcamento_estourado', 'true', 'booleano', 'notificacoes', 'Notificar quando orçamento estourar'),
            
            # Aparência
            ('tema_cor_primaria', '#007bff', 'cor', 'aparencia', 'Cor primária do tema'),
            ('tema_cor_secundaria', '#6c757d', 'cor', 'aparencia', 'Cor secundária do tema'),
            ('logo_url', '', 'url', 'aparencia', 'URL do logo'),
        ]
        
        # Restaurar todas as configurações (sobrescrevendo valores existentes)
        for chave, valor, tipo, categoria, descricao in configuracoes_padrao:
            Configuracao.definir(chave, valor, tipo, categoria, descricao)
        
        flash('Configurações restauradas para os valores padrão com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao restaurar configurações: {str(e)}', 'danger')
    
    return redirect(url_for('configuracoes.index'))
