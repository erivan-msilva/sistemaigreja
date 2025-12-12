from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import RegistroFinanceiro, ContaFinanceira, MetaFinanceira, Membro, ContaBancaria, Fornecedor, PlanoContas, Orcamento
from models_config import Configuracao
from extensions import db
from datetime import datetime
from sqlalchemy import func, extract
import os
from werkzeug.utils import secure_filename

financeiro_bp = Blueprint('financeiro', __name__)

def gerar_numero_recibo():
    """Gera número de recibo sequencial no formato REC-YYYY-NNNN"""
    ano_atual = datetime.now().year
    
    # Buscar último recibo do ano
    ultimo_recibo = RegistroFinanceiro.query.filter(
        RegistroFinanceiro.numero_recibo.like(f'REC-{ano_atual}-%')
    ).order_by(RegistroFinanceiro.numero_recibo.desc()).first()
    
    if ultimo_recibo and ultimo_recibo.numero_recibo:
        # Extrair número sequencial do último recibo
        try:
            ultimo_numero = int(ultimo_recibo.numero_recibo.split('-')[2])
            proximo_numero = ultimo_numero + 1
        except (IndexError, ValueError):
            proximo_numero = 1
    else:
        proximo_numero = 1
    
    return f'REC-{ano_atual}-{proximo_numero:04d}'

@financeiro_bp.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    tipo = request.args.get('tipo', '')
    mes = request.args.get('mes', datetime.now().month, type=int)
    ano = request.args.get('ano', datetime.now().year, type=int)
    
    query = RegistroFinanceiro.query
    
    if tipo:
        query = query.filter_by(tipo=tipo)
    
    query = query.filter(
        extract('month', RegistroFinanceiro.data_registro) == mes,
        extract('year', RegistroFinanceiro.data_registro) == ano
    )
    
    registros = query.order_by(RegistroFinanceiro.data_registro.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    # Resumo do período
    total_dizimos = db.session.query(func.sum(RegistroFinanceiro.valor)).\
        filter(RegistroFinanceiro.tipo == 'Dízimo',
               RegistroFinanceiro.status.in_(['Confirmado', 'Pago']),
               extract('month', RegistroFinanceiro.data_registro) == mes,
               extract('year', RegistroFinanceiro.data_registro) == ano).scalar() or 0
    
    total_ofertas = db.session.query(func.sum(RegistroFinanceiro.valor)).\
        filter(RegistroFinanceiro.tipo.in_(['Oferta', 'Doação']),
               RegistroFinanceiro.status.in_(['Confirmado', 'Pago']),
               extract('month', RegistroFinanceiro.data_registro) == mes,
               extract('year', RegistroFinanceiro.data_registro) == ano).scalar() or 0
    
    total_despesas = db.session.query(func.sum(RegistroFinanceiro.valor)).\
        filter(RegistroFinanceiro.tipo == 'Despesa',
               RegistroFinanceiro.status.in_(['Confirmado', 'Pago']),
               extract('month', RegistroFinanceiro.data_registro) == mes,
               extract('year', RegistroFinanceiro.data_registro) == ano).scalar() or 0
    
    saldo = (float(total_dizimos) + float(total_ofertas)) - float(total_despesas)
    
    # Buscar dados para os formulários modais
    membros = Membro.query.filter_by(status_eclesiastico='Ativo').order_by(Membro.nome_completo).all()
    contas_bancarias = ContaBancaria.query.filter_by(ativa=True).all()
    fornecedores = Fornecedor.query.filter_by(ativo=True).order_by(Fornecedor.nome).all()
    
    return render_template('financeiro/index.html',
                         registros=registros,
                         total_dizimos=total_dizimos,
                         total_ofertas=total_ofertas,
                         total_despesas=total_despesas,
                         saldo=saldo,
                         mes_selecionado=mes,
                         ano_selecionado=ano,
                         tipo_selecionado=tipo,
                         membros=membros,
                         contas_bancarias=contas_bancarias,
                         fornecedores=fornecedores)

@financeiro_bp.route('/novo', methods=['GET', 'POST'])
@login_required
def novo():
    if request.method == 'POST':
        try:
            # Gerar número de recibo automaticamente
            numero_recibo = gerar_numero_recibo()
            
            # Processar upload de comprovante
            comprovante_filename = None
            if 'comprovante' in request.files:
                file = request.files['comprovante']
                if file and file.filename:
                    filename = secure_filename(file.filename)
                    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
                    comprovante_filename = f'{timestamp}_{filename}'
                    file.save(os.path.join('static/uploads/comprovantes', comprovante_filename))
            
            # Processar datas
            data_registro = datetime.strptime(request.form.get('data_registro'), '%Y-%m-%d').date()
            data_competencia = None
            if request.form.get('data_competencia'):
                data_competencia = datetime.strptime(request.form.get('data_competencia'), '%Y-%m-%d').date()
            
            data_vencimento = None
            if request.form.get('data_vencimento'):
                data_vencimento = datetime.strptime(request.form.get('data_vencimento'), '%Y-%m-%d').date()
            
            registro = RegistroFinanceiro(
                numero_recibo=numero_recibo,
                tipo=request.form.get('tipo'),
                subtipo=request.form.get('subtipo'),
                centro_custo=request.form.get('centro_custo'),
                valor=float(request.form.get('valor')),
                data_registro=data_registro,
                data_competencia=data_competencia or data_registro,
                data_vencimento=data_vencimento,
                membro_id=request.form.get('membro_id') if request.form.get('membro_id') else None,
                conta_bancaria_id=request.form.get('conta_bancaria_id') if request.form.get('conta_bancaria_id') else None,
                forma_pagamento=request.form.get('forma_pagamento', 'Dinheiro'),
                status=request.form.get('status', 'Confirmado'),
                referencia_externa=request.form.get('referencia_externa'),
                observacoes=request.form.get('observacoes'),
                recorrente=bool(request.form.get('recorrente')),
                frequencia_recorrencia=request.form.get('frequencia_recorrencia') if request.form.get('recorrente') else None,
                comprovante=comprovante_filename,
                registrado_por=current_user.id
            )
            
            db.session.add(registro)
            db.session.commit()
            
            flash(f'Registro financeiro criado com sucesso! Nº Recibo: {numero_recibo}', 'success')
            
            # Se for uma despesa, redireciona para contas-pagar
            if request.form.get('tipo') == 'Despesa':
                return redirect(url_for('financeiro.contas_pagar'))
            
            return redirect(url_for('financeiro.index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao criar registro: {str(e)}', 'danger')
            # Se for uma despesa, redireciona de volta para contas-pagar mesmo com erro
            if request.form.get('tipo') == 'Despesa':
                return redirect(url_for('financeiro.contas_pagar'))
    
    membros = Membro.query.filter_by(status_eclesiastico='Ativo').order_by(Membro.nome_completo).all()
    contas_bancarias = ContaBancaria.query.filter_by(ativa=True).all()
    fornecedores = Fornecedor.query.filter_by(ativo=True).order_by(Fornecedor.nome).all()
    
    return render_template('financeiro/formulario.html', registro=None, membros=membros, contas_bancarias=contas_bancarias, fornecedores=fornecedores)

# ========== NOVAS ROTAS: RECEITAS E DESPESAS SEPARADAS ==========

@financeiro_bp.route('/nova-receita', methods=['POST'])
@login_required
def nova_receita():
    """Rota específica para cadastrar RECEITAS (Dízimo, Oferta, Doação)
    Suporta múltiplos dizimistas (casal/família) - cria um registro para cada membro
    """
    try:
        # Processar upload de comprovante
        comprovante_filename = None
        if 'comprovante' in request.files:
            file = request.files['comprovante']
            if file and file.filename:
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
                comprovante_filename = f'{timestamp}_{filename}'
                file.save(os.path.join('static/uploads/comprovantes', comprovante_filename))
        
        # Processar data
        data_registro = datetime.strptime(request.form.get('data_registro'), '%Y-%m-%d').date()
        
        # Obter tipo de receita
        tipo = request.form.get('tipo')
        if tipo not in ['Dízimo', 'Oferta', 'Doação']:
            flash('Tipo de receita inválido!', 'danger')
            return redirect(url_for('financeiro.index'))
        
        # Obter status (Confirmado ou Pendente)
        status = request.form.get('status', 'Confirmado')
        if status not in ['Confirmado', 'Pendente']:
            status = 'Confirmado'
        
        # Verificar se foi marcado como já confirmado
        ja_confirmado = request.form.get('ja_confirmado')
        if ja_confirmado:
            status = 'Confirmado'
        
        # Obter dados comuns
        valor_total = float(request.form.get('valor'))
        conta_bancaria_id = request.form.get('conta_bancaria_id') if request.form.get('conta_bancaria_id') else None
        forma_pagamento = request.form.get('forma_pagamento', 'Dinheiro')
        observacoes = request.form.get('observacoes', '')
        
        # Processar múltiplos membros (casal/família)
        membro_ids_str = request.form.get('membro_ids', '')
        membro_id_unico = request.form.get('membro_id')  # Compatibilidade com campo antigo
        
        membro_ids = []
        if membro_ids_str:
            membro_ids = [int(id.strip()) for id in membro_ids_str.split(',') if id.strip()]
        elif membro_id_unico:
            membro_ids = [int(membro_id_unico)]
        
        registros_criados = []
        
        if len(membro_ids) == 0:
            # Registro anônimo
            numero_recibo = gerar_numero_recibo()
            registro = RegistroFinanceiro(
                numero_recibo=numero_recibo,
                tipo=tipo,
                subtipo=tipo,
                valor=valor_total,
                data_registro=data_registro,
                data_competencia=data_registro,
                membro_id=None,
                conta_bancaria_id=conta_bancaria_id,
                forma_pagamento=forma_pagamento,
                status=status,
                observacoes=observacoes,
                comprovante=comprovante_filename,
                registrado_por=current_user.id
            )
            db.session.add(registro)
            registros_criados.append(registro)
            
        elif len(membro_ids) == 1:
            # Único membro
            numero_recibo = gerar_numero_recibo()
            registro = RegistroFinanceiro(
                numero_recibo=numero_recibo,
                tipo=tipo,
                subtipo=tipo,
                valor=valor_total,
                data_registro=data_registro,
                data_competencia=data_registro,
                membro_id=membro_ids[0],
                conta_bancaria_id=conta_bancaria_id,
                forma_pagamento=forma_pagamento,
                status=status,
                observacoes=observacoes,
                comprovante=comprovante_filename,
                registrado_por=current_user.id
            )
            db.session.add(registro)
            registros_criados.append(registro)
            
        else:
            # Múltiplos membros (casal/família) - dividir o valor ou criar registro para cada um
            # Opção: Criar um registro para cada membro com o valor total
            # Isso permite contabilizar a entrega do dízimo para cada pessoa do casal
            
            # Buscar nomes dos membros para a observação
            from models import Membro
            membros = Membro.query.filter(Membro.id.in_(membro_ids)).all()
            nomes_membros = [m.nome_completo for m in membros]
            obs_casal = f"Dízimo em conjunto com: {', '.join(nomes_membros)}"
            if observacoes:
                obs_casal = f"{observacoes} | {obs_casal}"
            
            for membro_id in membro_ids:
                numero_recibo = gerar_numero_recibo()
                registro = RegistroFinanceiro(
                    numero_recibo=numero_recibo,
                    tipo=tipo,
                    subtipo=tipo,
                    valor=valor_total,  # Cada membro recebe crédito pelo valor total
                    data_registro=data_registro,
                    data_competencia=data_registro,
                    membro_id=membro_id,
                    conta_bancaria_id=conta_bancaria_id,
                    forma_pagamento=forma_pagamento,
                    status=status,
                    observacoes=obs_casal,
                    comprovante=comprovante_filename,
                    registrado_por=current_user.id
                )
                db.session.add(registro)
                registros_criados.append(registro)
        
        db.session.commit()
        
        # Mensagem de sucesso
        if len(membro_ids) > 1:
            flash(f'{tipo} de R$ {valor_total:,.2f} registrado para {len(membro_ids)} dizimistas! Status: {status}', 'success')
        else:
            primeiro_recibo = registros_criados[0].numero_recibo if registros_criados else ''
            flash(f'{tipo} de R$ {valor_total:,.2f} registrado com sucesso! Recibo: {primeiro_recibo} | Status: {status}', 'success')
        
        return redirect(url_for('financeiro.index'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao registrar receita: {str(e)}', 'danger')
        return redirect(url_for('financeiro.index'))


@financeiro_bp.route('/receita/<int:id>/confirmar', methods=['POST'])
@login_required
def confirmar_receita(id):
    """Confirma uma receita pendente (muda status de Pendente para Confirmado)"""
    try:
        registro = RegistroFinanceiro.query.get_or_404(id)
        
        # Verificar se é uma receita (tipos: Entrada, Dizimo, Oferta, Doação)
        tipos_receita = ['Entrada', 'Dizimo', 'Oferta', 'Doação']
        if registro.tipo not in tipos_receita:
            return jsonify({'success': False, 'error': 'Este registro não é uma receita'}), 400
        
        # Verificar se está pendente
        if registro.status != 'Pendente':
            return jsonify({'success': False, 'error': f'Registro já está com status: {registro.status}'}), 400
        
        # Atualizar status
        registro.status = 'Confirmado'
        registro.data_pagamento = datetime.now()
        db.session.commit()
        
        return jsonify({
            'success': True, 
            'message': 'Receita confirmada com sucesso!',
            'novo_status': 'Confirmado'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@financeiro_bp.route('/registro/<int:id>/excluir', methods=['POST'])
@login_required
def excluir_registro(id):
    """Exclui um registro financeiro"""
    registro = RegistroFinanceiro.query.get_or_404(id)
    
    try:
        # Verificar se o usuário tem permissão (admin ou quem criou)
        if not current_user.is_admin() and registro.registrado_por != current_user.id:
            return jsonify({'success': False, 'error': 'Sem permissão para excluir este registro'}), 403
        
        # Remover arquivo de comprovante se existir
        if registro.comprovante:
            try:
                caminho_comprovante = os.path.join('static/uploads/comprovantes', registro.comprovante)
                if os.path.exists(caminho_comprovante):
                    os.remove(caminho_comprovante)
            except Exception:
                pass  # Não bloquear exclusão por causa do arquivo
        
        db.session.delete(registro)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Registro excluído com sucesso'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@financeiro_bp.route('/registro/<int:id>/detalhes')
@login_required
def detalhes_registro(id):
    """Retorna detalhes de um registro financeiro em JSON"""
    registro = RegistroFinanceiro.query.get_or_404(id)
    
    return jsonify({
        'success': True,
        'registro': {
            'id': registro.id,
            'tipo': registro.tipo,
            'descricao': registro.observacoes or registro.tipo,
            'valor': float(registro.valor or 0),
            'data_registro': registro.data_registro.strftime('%Y-%m-%d') if registro.data_registro else '',
            'status': registro.status,
            'membro_id': registro.membro_id,
            'membro_nome': registro.membro.nome_completo if registro.membro else None,
            'numero_recibo': registro.numero_recibo,
            'conta_bancaria_id': registro.conta_bancaria_id,
            'fornecedor_id': registro.fornecedor_id,
            'plano_contas_id': registro.plano_contas_id,
            'forma_pagamento': registro.forma_pagamento
        }
    })


@financeiro_bp.route('/registro/<int:id>/duplicar', methods=['POST'])
@login_required
def duplicar_registro(id):
    """Duplica um registro financeiro com novo número de recibo"""
    registro = RegistroFinanceiro.query.get_or_404(id)
    
    try:
        # Processar valor (pode vir formatado como 1.234,56)
        valor_str = request.form.get('valor', '0')
        valor_str = valor_str.replace('.', '').replace(',', '.')
        novo_valor = float(valor_str) if valor_str else float(registro.valor)
        
        # Data do novo registro
        data_str = request.form.get('data_registro')
        nova_data = datetime.strptime(data_str, '%Y-%m-%d').date() if data_str else datetime.now().date()
        
        # Observações
        obs_adicional = request.form.get('observacoes', '')
        obs_original = registro.observacoes or ''
        novas_obs = f"{obs_original}\n{obs_adicional}".strip() if obs_adicional else obs_original
        
        # Gerar novo número de recibo se for receita
        novo_recibo = None
        if registro.tipo in ['Dízimo', 'Oferta', 'Doação']:
            novo_recibo = gerar_numero_recibo()
        
        # Criar cópia do registro
        novo_registro = RegistroFinanceiro(
            tipo=registro.tipo,
            valor=novo_valor,
            data_registro=nova_data,
            data_competencia=nova_data,
            membro_id=registro.membro_id,
            observacoes=novas_obs,
            numero_recibo=novo_recibo,
            forma_pagamento=registro.forma_pagamento,
            conta_bancaria_id=registro.conta_bancaria_id,
            fornecedor_id=registro.fornecedor_id,
            plano_contas_id=registro.plano_contas_id,
            status='Pendente',  # Novo registro começa como pendente
            registrado_por=current_user.id
        )
        
        db.session.add(novo_registro)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Lançamento duplicado com sucesso! Recibo: {novo_recibo or "N/A"}',
            'novo_id': novo_registro.id
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@financeiro_bp.route('/nova-despesa', methods=['POST'])
@login_required
def nova_despesa():
    """Rota específica para cadastrar DESPESAS (Contas a pagar) - LEGADO"""
    # Redireciona para a nova rota unificada
    return salvar_despesa()


@financeiro_bp.route('/salvar-despesa', methods=['POST'])
@login_required
def salvar_despesa():
    """
    Rota UNIFICADA para cadastrar DESPESAS.
    
    Lógica:
    - Se ja_pago=True (checkbox marcado): Registra como 'Pago', exige conta_bancaria_id e data_pagamento
    - Se ja_pago=False (checkbox desmarcado): Registra como 'Pendente' (Conta a Pagar), exige data_vencimento
    """
    try:
        # Gerar número de recibo automaticamente
        numero_recibo = gerar_numero_recibo()
        
        # Processar upload de comprovante
        comprovante_filename = None
        if 'comprovante' in request.files:
            file = request.files['comprovante']
            if file and file.filename:
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
                comprovante_filename = f'{timestamp}_{filename}'
                file.save(os.path.join('static/uploads/comprovantes', comprovante_filename))
        
        # Verificar se já foi pago (checkbox do switch)
        ja_pago = request.form.get('ja_pago') == 'on' or request.form.get('status') == 'Pago'
        
        # Processar datas
        data_registro = datetime.strptime(request.form.get('data_registro'), '%Y-%m-%d').date()
        
        # Lógica condicional baseada no checkbox
        data_vencimento = None
        data_pagamento = None
        conta_bancaria_id = None
        status = 'Pendente'
        
        if ja_pago:
            # DESPESA JÁ PAGA
            status = 'Pago'
            
            # Data de pagamento é obrigatória quando já foi pago
            if request.form.get('data_pagamento'):
                data_pagamento = datetime.strptime(request.form.get('data_pagamento'), '%Y-%m-%d').date()
            else:
                data_pagamento = datetime.now().date()
            
            # Conta bancária é obrigatória quando já foi pago
            conta_bancaria_id = request.form.get('conta_bancaria_id')
            if not conta_bancaria_id:
                flash('Para despesas pagas, é obrigatório informar a conta bancária de saída.', 'danger')
                return redirect(url_for('financeiro.index'))
            conta_bancaria_id = int(conta_bancaria_id)
            
            # Data de vencimento pode ser a mesma do pagamento
            data_vencimento = data_pagamento
            
        else:
            # CONTA A PAGAR (Pendente)
            status = 'Pendente'
            
            # Data de vencimento é obrigatória para contas a pagar
            if request.form.get('data_vencimento'):
                data_vencimento = datetime.strptime(request.form.get('data_vencimento'), '%Y-%m-%d').date()
            else:
                flash('Para contas a pagar, é obrigatório informar a data de vencimento.', 'danger')
                return redirect(url_for('financeiro.index'))
            
            # Conta bancária é opcional para pendentes
            if request.form.get('conta_bancaria_id'):
                conta_bancaria_id = int(request.form.get('conta_bancaria_id'))
        
        # Obter fornecedor (opcional)
        fornecedor_id = request.form.get('fornecedor_id')
        if fornecedor_id:
            fornecedor_id = int(fornecedor_id)
        else:
            fornecedor_id = None
        
        # Criar registro de despesa
        registro = RegistroFinanceiro(
            numero_recibo=numero_recibo,
            tipo='Despesa',
            subtipo=request.form.get('subtipo'),  # Categoria da despesa
            centro_custo=request.form.get('centro_custo'),  # Descrição da despesa
            valor=float(request.form.get('valor')),
            data_registro=data_registro,
            data_competencia=data_registro,
            data_vencimento=data_vencimento,
            data_pagamento=data_pagamento,
            fornecedor_id=fornecedor_id,
            conta_bancaria_id=conta_bancaria_id,
            forma_pagamento=request.form.get('forma_pagamento', 'PIX'),
            status=status,
            observacoes=request.form.get('observacoes'),
            comprovante=comprovante_filename,
            registrado_por=current_user.id
        )
        
        # Se já foi pago, registrar aprovação
        if ja_pago:
            registro.data_aprovacao = datetime.now()
            registro.aprovado_por = current_user.id
        
        db.session.add(registro)
        db.session.commit()
        
        # Mensagem de sucesso personalizada
        if ja_pago:
            flash(f'✅ Despesa de R$ {registro.valor:,.2f} registrada como PAGA! Recibo: {numero_recibo}', 'success')
        else:
            flash(f'⏳ Conta a pagar de R$ {registro.valor:,.2f} criada! Vencimento: {data_vencimento.strftime("%d/%m/%Y")}. Recibo: {numero_recibo}', 'warning')
        
        return redirect(url_for('financeiro.index'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao registrar despesa: {str(e)}', 'danger')
        return redirect(url_for('financeiro.index'))


@financeiro_bp.route('/contas-bancarias')
@login_required
def contas_bancarias():
    """Lista todas as contas bancárias"""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('financeiro.index'))
    
    contas = ContaBancaria.query.order_by(ContaBancaria.ativa.desc(), ContaBancaria.nome).all()
    
    # Calcular saldos reais baseado nos registros
    for conta in contas:
        # Somar entradas (Dízimo, Oferta, Doação)
        entradas = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
            RegistroFinanceiro.conta_bancaria_id == conta.id,
            RegistroFinanceiro.tipo.in_(['Dízimo', 'Oferta', 'Doação']),
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
        ).scalar() or 0
        
        # Somar saídas (Despesa)
        saidas = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
            RegistroFinanceiro.conta_bancaria_id == conta.id,
            RegistroFinanceiro.tipo == 'Despesa',
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
        ).scalar() or 0
        
        conta.saldo_calculado = float(conta.saldo_inicial) + float(entradas) - float(saidas)
    
    return render_template('financeiro/contas_bancarias.html', contas=contas)

@financeiro_bp.route('/contas-bancarias/nova', methods=['GET', 'POST'])
@login_required
def nova_conta_bancaria():
    """Cadastra nova conta bancária"""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('financeiro.index'))
    
    if request.method == 'POST':
        try:
            conta = ContaBancaria(
                nome=request.form.get('nome'),
                tipo=request.form.get('tipo'),
                banco=request.form.get('banco'),
                agencia=request.form.get('agencia'),
                conta=request.form.get('conta'),
                saldo_inicial=float(request.form.get('saldo_inicial', 0)),
                saldo_atual=float(request.form.get('saldo_inicial', 0)),
                ativa=bool(request.form.get('ativa', True)),
                observacoes=request.form.get('observacoes')
            )
            
            db.session.add(conta)
            db.session.commit()
            
            flash(f'Conta "{conta.nome}" cadastrada com sucesso!', 'success')
            return redirect(url_for('financeiro.contas_bancarias'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao cadastrar conta: {str(e)}', 'danger')
    
    return render_template('financeiro/conta_bancaria_form.html', conta=None)

@financeiro_bp.route('/contas-bancarias/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def editar_conta_bancaria(id):
    """Edita conta bancária existente"""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('financeiro.index'))
    
    conta = ContaBancaria.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            conta.nome = request.form.get('nome')
            conta.tipo = request.form.get('tipo')
            conta.banco = request.form.get('banco')
            conta.agencia = request.form.get('agencia')
            conta.conta = request.form.get('conta')
            conta.ativa = bool(request.form.get('ativa'))
            conta.observacoes = request.form.get('observacoes')
            
            db.session.commit()
            
            flash(f'Conta "{conta.nome}" atualizada com sucesso!', 'success')
            return redirect(url_for('financeiro.contas_bancarias'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao atualizar conta: {str(e)}', 'danger')
    
    return render_template('financeiro/conta_bancaria_form.html', conta=conta)

@financeiro_bp.route('/contas-bancarias/<int:id>/conciliar', methods=['GET', 'POST'])
@login_required
def conciliar_conta(id):
    """Conciliação bancária - ajustar saldo do sistema com extrato do banco"""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('financeiro.index'))
    
    conta = ContaBancaria.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            saldo_extrato = float(request.form.get('saldo_extrato'))
            data_conciliacao = datetime.strptime(request.form.get('data_conciliacao'), '%Y-%m-%d').date()
            
            # Calcular saldo do sistema
            # Somar entradas
            entradas = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
                RegistroFinanceiro.conta_bancaria_id == conta.id,
                RegistroFinanceiro.tipo.in_(['Dízimo', 'Oferta', 'Doação']),
                RegistroFinanceiro.status.in_(['Confirmado', 'Pago']),
                RegistroFinanceiro.data_registro <= data_conciliacao
            ).scalar() or 0
            
            # Somar saídas
            saidas = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
                RegistroFinanceiro.conta_bancaria_id == conta.id,
                RegistroFinanceiro.tipo == 'Despesa',
                RegistroFinanceiro.status.in_(['Confirmado', 'Pago']),
                RegistroFinanceiro.data_registro <= data_conciliacao
            ).scalar() or 0
            
            saldo_sistema = float(entradas) - float(saidas)
            
            saldo_sistema_total = float(conta.saldo_inicial) + float(saldo_sistema)
            diferenca = saldo_extrato - saldo_sistema_total
            
            if abs(diferenca) > 0.01:  # Diferença maior que 1 centavo
                # Criar lançamento de ajuste
                motivo = request.form.get('motivo_ajuste', 'Ajuste de conciliação bancária')
                
                ajuste = RegistroFinanceiro(
                    numero_recibo=f'AJUSTE-{datetime.now().strftime("%Y%m%d%H%M%S")}',
                    tipo='Oferta' if diferenca > 0 else 'Despesa',
                    subtipo='Ajuste de Conciliação',
                    centro_custo=f'Conciliação {data_conciliacao.strftime("%d/%m/%Y")}',
                    valor=abs(diferenca),
                    data_registro=data_conciliacao,
                    data_competencia=data_conciliacao,
                    conta_bancaria_id=conta.id,
                    forma_pagamento='Transferência',
                    status='Confirmado',
                    observacoes=f'{motivo}\nDiferença encontrada: R$ {diferenca:.2f}\nSaldo Sistema: R$ {saldo_sistema_total:.2f}\nSaldo Extrato: R$ {saldo_extrato:.2f}',
                    registrado_por=current_user.id
                )
                
                db.session.add(ajuste)
            
            # Atualizar saldo atual da conta
            conta.saldo_atual = saldo_extrato
            conta.updated_at = datetime.now()
            
            db.session.commit()
            
            if abs(diferenca) > 0.01:
                flash(f'Conciliação realizada! Ajuste de R$ {abs(diferenca):.2f} lançado.', 'success')
            else:
                flash('Conciliação realizada! Saldos conferem.', 'success')
            
            return redirect(url_for('financeiro.contas_bancarias'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro na conciliação: {str(e)}', 'danger')
    
    # Calcular saldo do sistema
    # Somar entradas
    entradas = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
        RegistroFinanceiro.conta_bancaria_id == conta.id,
        RegistroFinanceiro.tipo.in_(['Dízimo', 'Oferta', 'Doação']),
        RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
    ).scalar() or 0
    
    # Somar saídas
    saidas = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
        RegistroFinanceiro.conta_bancaria_id == conta.id,
        RegistroFinanceiro.tipo == 'Despesa',
        RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
    ).scalar() or 0
    
    saldo_sistema = float(entradas) - float(saidas)
    
    saldo_sistema_total = float(conta.saldo_inicial) + float(saldo_sistema)
    
    return render_template('financeiro/conciliacao.html', conta=conta, saldo_sistema=saldo_sistema_total)

@financeiro_bp.route('/transferencia', methods=['GET', 'POST'])
@login_required
def transferencia():
    """Registra transferência entre contas"""
    if request.method == 'POST':
        try:
            conta_origem_id = request.form.get('conta_origem_id')
            conta_destino_id = request.form.get('conta_destino_id')
            valor = float(request.form.get('valor'))
            data_transferencia = datetime.strptime(request.form.get('data_transferencia'), '%Y-%m-%d').date()
            observacoes = request.form.get('observacoes', '')
            
            if conta_origem_id == conta_destino_id:
                flash('Conta de origem e destino não podem ser iguais!', 'danger')
                return redirect(url_for('financeiro.transferencia'))
            
            conta_origem = ContaBancaria.query.get(conta_origem_id)
            conta_destino = ContaBancaria.query.get(conta_destino_id)
            
            # Gerar número de transferência
            numero_transferencia = f'TRANSF-{datetime.now().strftime("%Y%m%d%H%M%S")}'
            
            # Lançamento de saída na conta origem
            saida = RegistroFinanceiro(
                numero_recibo=f'{numero_transferencia}-SAIDA',
                tipo='Despesa',
                subtipo='Transferência entre contas',
                centro_custo=f'Transferência para {conta_destino.nome}',
                valor=valor,
                data_registro=data_transferencia,
                data_competencia=data_transferencia,
                conta_bancaria_id=conta_origem.id,
                forma_pagamento='Transferência',
                status='Confirmado',
                referencia_externa=numero_transferencia,
                observacoes=f'{observacoes}\nTransferência de {conta_origem.nome} para {conta_destino.nome}',
                registrado_por=current_user.id
            )
            
            # Lançamento de entrada na conta destino
            entrada = RegistroFinanceiro(
                numero_recibo=f'{numero_transferencia}-ENTRADA',
                tipo='Oferta',
                subtipo='Transferência entre contas',
                centro_custo=f'Transferência de {conta_origem.nome}',
                valor=valor,
                data_registro=data_transferencia,
                data_competencia=data_transferencia,
                conta_bancaria_id=conta_destino.id,
                forma_pagamento='Transferência',
                status='Confirmado',
                referencia_externa=numero_transferencia,
                observacoes=f'{observacoes}\nTransferência de {conta_origem.nome} para {conta_destino.nome}',
                registrado_por=current_user.id
            )
            
            db.session.add(saida)
            db.session.add(entrada)
            db.session.commit()
            
            flash(f'Transferência de R$ {valor:.2f} realizada com sucesso!', 'success')
            return redirect(url_for('financeiro.contas_bancarias'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao realizar transferência: {str(e)}', 'danger')
    
    contas = ContaBancaria.query.filter_by(ativa=True).all()
    return render_template('financeiro/transferencia.html', contas=contas)

@financeiro_bp.route('/contas')
@login_required
def contas():
    if not current_user.is_lider():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('financeiro.index'))
    
    contas = ContaFinanceira.query.all()
    return render_template('financeiro/contas.html', contas=contas)

@financeiro_bp.route('/metas')
@login_required
def metas():
    metas_ativas = MetaFinanceira.query.filter_by(ativa=True).all()
    metas_concluidas = MetaFinanceira.query.filter_by(ativa=False).all()
    
    return render_template('financeiro/metas.html',
                         metas_ativas=metas_ativas,
                         metas_concluidas=metas_concluidas)

@financeiro_bp.route('/relatorio')
@login_required
def relatorio():
    if not current_user.is_lider():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('financeiro.index'))
    
    ano = request.args.get('ano', datetime.now().year, type=int)
    mes = request.args.get('mes', type=int)
    data_inicio = request.args.get('data_inicio')
    data_fim = request.args.get('data_fim')
    conta_id = request.args.get('conta_id', type=int)
    
    # Se há período customizado
    if data_inicio and data_fim:
        data_inicio_obj = datetime.strptime(data_inicio, '%Y-%m-%d').date()
        data_fim_obj = datetime.strptime(data_fim, '%Y-%m-%d').date()
        
        base_query = RegistroFinanceiro.query.filter(
            RegistroFinanceiro.data_registro >= data_inicio_obj,
            RegistroFinanceiro.data_registro <= data_fim_obj,
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
        )
        
        if conta_id:
            base_query = base_query.filter_by(conta_bancaria_id=conta_id)
        
        dizimos = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
            RegistroFinanceiro.tipo == 'Dízimo',
            RegistroFinanceiro.data_registro >= data_inicio_obj,
            RegistroFinanceiro.data_registro <= data_fim_obj,
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
        )
        if conta_id:
            dizimos = dizimos.filter_by(conta_bancaria_id=conta_id)
        dizimos = dizimos.scalar() or 0
        
        ofertas = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
            RegistroFinanceiro.tipo.in_(['Oferta', 'Doação']),
            RegistroFinanceiro.data_registro >= data_inicio_obj,
            RegistroFinanceiro.data_registro <= data_fim_obj,
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
        )
        if conta_id:
            ofertas = ofertas.filter_by(conta_bancaria_id=conta_id)
        ofertas = ofertas.scalar() or 0
        
        despesas = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
            RegistroFinanceiro.tipo == 'Despesa',
            RegistroFinanceiro.data_registro >= data_inicio_obj,
            RegistroFinanceiro.data_registro <= data_fim_obj,
            RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
        )
        if conta_id:
            despesas = despesas.filter_by(conta_bancaria_id=conta_id)
        despesas = despesas.scalar() or 0
        
        registros = base_query.order_by(RegistroFinanceiro.data_registro.desc()).all()
        
        contas_bancarias = ContaBancaria.query.filter_by(ativa=True).all()
        
        # Buscar configurações reais da igreja
        config = {
            'nome_igreja': Configuracao.obter('igreja_nome', 'MEVAM BRASÍLIA'),
            'razao_social': Configuracao.obter('igreja_razao_social', 'MISSÃO EVANGÉLICA VINDE A MIM - MEVAM'),
            'cnpj': Configuracao.obter('igreja_cnpj', '37.705.916/0001-57'),
            'logo': Configuracao.obter('logo_igreja', 'uploads/config/logo_igreja.png'),
            'endereco': Configuracao.obter('igreja_endereco', 'Qnn 2 Loja 07,Ceilândia,Brasília-DF'),
            'cidade': Configuracao.obter('igreja_cidade', 'Brasília'),
            'uf': Configuracao.obter('igreja_uf', 'DF'),
            'cep': Configuracao.obter('igreja_cep', ''),
            'telefone': Configuracao.obter('igreja_telefone', '61 99818-7484'),
            'email': Configuracao.obter('igreja_email', 'contatomevam@gmail.com'),
            'site': Configuracao.obter('igreja_site', 'https://mevambrasilia.netlify.app/')
        }
        
        # Buscar conta selecionada
        conta_selecionada_obj = None
        if conta_id:
            conta_selecionada_obj = ContaBancaria.query.get(conta_id)
        
        return render_template('financeiro/relatorio_novo.html',
                             periodo_customizado=True,
                             data_inicio=data_inicio_obj,
                             data_fim=data_fim_obj,
                             data_inicio_str=data_inicio,
                             data_fim_str=data_fim,
                             total_dizimos=float(dizimos),
                             total_ofertas=float(ofertas),
                             total_despesas=float(despesas),
                             registros=registros,
                             contas_bancarias=contas_bancarias,
                             conta_selecionada=conta_selecionada_obj,
                             conta_id=conta_id,
                             config=config,
                             ano=ano)
    
    # Dados mensais do ano
    dados_mensais = []
    for mes_num in range(1, 13):
        dizimos = db.session.query(func.sum(RegistroFinanceiro.valor)).\
            filter(RegistroFinanceiro.tipo == 'Dízimo',
                   RegistroFinanceiro.status.in_(['Confirmado', 'Pago']),
                   extract('month', RegistroFinanceiro.data_registro) == mes_num,
                   extract('year', RegistroFinanceiro.data_registro) == ano).scalar() or 0
        
        ofertas = db.session.query(func.sum(RegistroFinanceiro.valor)).\
            filter(RegistroFinanceiro.tipo.in_(['Oferta', 'Doação']),
                   RegistroFinanceiro.status.in_(['Confirmado', 'Pago']),
                   extract('month', RegistroFinanceiro.data_registro) == mes_num,
                   extract('year', RegistroFinanceiro.data_registro) == ano).scalar() or 0
        
        despesas = db.session.query(func.sum(RegistroFinanceiro.valor)).\
            filter(RegistroFinanceiro.tipo == 'Despesa',
                   RegistroFinanceiro.status.in_(['Confirmado', 'Pago']),
                   extract('month', RegistroFinanceiro.data_registro) == mes_num,
                   extract('year', RegistroFinanceiro.data_registro) == ano).scalar() or 0
        
        dados_mensais.append({
            'mes': mes_num,
            'dizimos': float(dizimos),
            'ofertas': float(ofertas),
            'despesas': float(despesas),
            'saldo': float(dizimos + ofertas - despesas)
        })
    
    contas_bancarias = ContaBancaria.query.filter_by(ativa=True).all()
    
    # Buscar configurações reais da igreja
    config = {
        'nome_igreja': Configuracao.obter('igreja_nome', 'MEVAM BRASÍLIA'),
        'razao_social': Configuracao.obter('igreja_razao_social', 'MISSÃO EVANGÉLICA VINDE A MIM - MEVAM'),
        'cnpj': Configuracao.obter('igreja_cnpj', '37.705.916/0001-57'),
        'logo': Configuracao.obter('logo_igreja', 'uploads/config/logo_igreja.png'),
        'endereco': Configuracao.obter('igreja_endereco', 'Qnn 2 Loja 07,Ceilândia,Brasília-DF'),
        'cidade': Configuracao.obter('igreja_cidade', 'Brasília'),
        'uf': Configuracao.obter('igreja_uf', 'DF'),
        'cep': Configuracao.obter('igreja_cep', ''),
        'telefone': Configuracao.obter('igreja_telefone', '61 99818-7484'),
        'email': Configuracao.obter('igreja_email', 'contatomevam@gmail.com'),
        'site': Configuracao.obter('igreja_site', 'https://mevambrasilia.netlify.app/')
    }
    
    return render_template('financeiro/relatorio.html',
                         dados_mensais=dados_mensais,
                         ano=ano,
                         contas_bancarias=contas_bancarias,
                         config=config,
                         periodo_customizado=False)


# ========== GESTÃO DE FORNECEDORES ==========

@financeiro_bp.route('/fornecedores')
@login_required
def fornecedores():
    """Lista todos os fornecedores"""
    page = request.args.get('page', 1, type=int)
    busca = request.args.get('busca', '')
    categoria = request.args.get('categoria', '')
    
    query = Fornecedor.query
    
    if busca:
        query = query.filter(
            (Fornecedor.nome.contains(busca)) |
            (Fornecedor.cpf.contains(busca)) |
            (Fornecedor.cnpj.contains(busca))
        )
    
    if categoria:
        query = query.filter_by(categoria=categoria)
    
    fornecedores = query.order_by(Fornecedor.nome).paginate(
        page=page, per_page=20, error_out=False
    )
    
    # Buscar categorias únicas
    categorias = db.session.query(Fornecedor.categoria).distinct().filter(
        Fornecedor.categoria.isnot(None)
    ).all()
    categorias = [c[0] for c in categorias]
    
    return render_template('financeiro/fornecedores.html',
                         fornecedores=fornecedores,
                         categorias=categorias,
                         busca=busca,
                         categoria_selecionada=categoria)


@financeiro_bp.route('/fornecedores/novo', methods=['GET', 'POST'])
@login_required
def novo_fornecedor():
    """Cadastra novo fornecedor"""
    if request.method == 'POST':
        try:
            fornecedor = Fornecedor(
                tipo_pessoa=request.form.get('tipo_pessoa'),
                nome=request.form.get('nome'),
                razao_social=request.form.get('razao_social'),
                cpf=request.form.get('cpf'),
                cnpj=request.form.get('cnpj'),
                telefone=request.form.get('telefone'),
                email=request.form.get('email'),
                endereco=request.form.get('endereco'),
                cidade=request.form.get('cidade'),
                uf=request.form.get('uf'),
                cep=request.form.get('cep'),
                categoria=request.form.get('categoria'),
                chave_pix=request.form.get('chave_pix'),
                banco=request.form.get('banco'),
                agencia=request.form.get('agencia'),
                conta=request.form.get('conta'),
                observacoes=request.form.get('observacoes'),
                ativo=request.form.get('ativo') == 'on'
            )
            
            db.session.add(fornecedor)
            db.session.commit()
            
            flash('Fornecedor cadastrado com sucesso!', 'success')
            return redirect(url_for('financeiro.fornecedores'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao cadastrar fornecedor: {str(e)}', 'danger')
    
    return render_template('financeiro/fornecedor_form.html', fornecedor=None)


@financeiro_bp.route('/fornecedores/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def editar_fornecedor(id):
    """Edita fornecedor existente"""
    fornecedor = Fornecedor.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            fornecedor.tipo_pessoa = request.form.get('tipo_pessoa')
            fornecedor.nome = request.form.get('nome')
            fornecedor.razao_social = request.form.get('razao_social')
            fornecedor.cpf = request.form.get('cpf')
            fornecedor.cnpj = request.form.get('cnpj')
            fornecedor.telefone = request.form.get('telefone')
            fornecedor.email = request.form.get('email')
            fornecedor.endereco = request.form.get('endereco')
            fornecedor.cidade = request.form.get('cidade')
            fornecedor.uf = request.form.get('uf')
            fornecedor.cep = request.form.get('cep')
            fornecedor.categoria = request.form.get('categoria')
            fornecedor.chave_pix = request.form.get('chave_pix')
            fornecedor.banco = request.form.get('banco')
            fornecedor.agencia = request.form.get('agencia')
            fornecedor.conta = request.form.get('conta')
            fornecedor.observacoes = request.form.get('observacoes')
            fornecedor.ativo = request.form.get('ativo') == 'on'
            fornecedor.updated_at = datetime.now()
            
            db.session.commit()
            
            flash('Fornecedor atualizado com sucesso!', 'success')
            return redirect(url_for('financeiro.fornecedores'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao atualizar fornecedor: {str(e)}', 'danger')
    
    # Se for requisição GET, retornar JSON para modal
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({
            'id': fornecedor.id,
            'tipo_pessoa': fornecedor.tipo_pessoa,
            'nome': fornecedor.nome,
            'razao_social': fornecedor.razao_social or '',
            'cpf': fornecedor.cpf or '',
            'cnpj': fornecedor.cnpj or '',
            'telefone': fornecedor.telefone or '',
            'email': fornecedor.email or '',
            'endereco': fornecedor.endereco or '',
            'cidade': fornecedor.cidade or '',
            'uf': fornecedor.uf or '',
            'cep': fornecedor.cep or '',
            'categoria': fornecedor.categoria or '',
            'chave_pix': fornecedor.chave_pix or '',
            'banco': fornecedor.banco or '',
            'agencia': fornecedor.agencia or '',
            'conta': fornecedor.conta or '',
            'observacoes': fornecedor.observacoes or '',
            'ativo': fornecedor.ativo
        })
    
    return render_template('financeiro/fornecedor_form.html', fornecedor=fornecedor)


@financeiro_bp.route('/fornecedores/<int:id>/visualizar')
@login_required
def visualizar_fornecedor(id):
    """Visualiza detalhes do fornecedor e despesas associadas"""
    fornecedor = Fornecedor.query.get_or_404(id)
    
    # Buscar despesas do fornecedor
    despesas = RegistroFinanceiro.query.filter_by(
        fornecedor_id=id
    ).order_by(RegistroFinanceiro.data_registro.desc()).limit(50).all()
    
    # Total gasto com o fornecedor
    total_gasto = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
        RegistroFinanceiro.fornecedor_id == id,
        RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
    ).scalar() or 0
    
    # Despesas pendentes
    total_pendente = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
        RegistroFinanceiro.fornecedor_id == id,
        RegistroFinanceiro.status.in_(['Pendente', 'Agendado'])
    ).scalar() or 0
    
    # Se for requisição AJAX, retornar JSON
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({
            'fornecedor': {
                'id': fornecedor.id,
                'tipo_pessoa': fornecedor.tipo_pessoa,
                'nome': fornecedor.nome,
                'razao_social': fornecedor.razao_social or '',
                'cpf': fornecedor.cpf or '',
                'cnpj': fornecedor.cnpj or '',
                'telefone': fornecedor.telefone or '',
                'email': fornecedor.email or '',
                'endereco': fornecedor.endereco or '',
                'cidade': fornecedor.cidade or '',
                'uf': fornecedor.uf or '',
                'cep': fornecedor.cep or '',
                'categoria': fornecedor.categoria or '',
                'chave_pix': fornecedor.chave_pix or '',
                'banco': fornecedor.banco or '',
                'agencia': fornecedor.agencia or '',
                'conta': fornecedor.conta or '',
                'observacoes': fornecedor.observacoes or '',
                'ativo': fornecedor.ativo
            },
            'total_gasto': float(total_gasto),
            'total_pendente': float(total_pendente),
            'despesas': [{
                'id': d.id,
                'numero_recibo': d.numero_recibo,
                'subtipo': d.subtipo,
                'valor': float(d.valor),
                'data_registro': d.data_registro.strftime('%d/%m/%Y'),
                'status': d.status
            } for d in despesas[:10]]  # Limitar a 10 mais recentes
        })
    
    return render_template('financeiro/fornecedor_visualizar.html',
                         fornecedor=fornecedor,
                         despesas=despesas,
                         total_gasto=total_gasto,
                         total_pendente=total_pendente)


# ========== PLANO DE CONTAS ==========

@financeiro_bp.route('/plano-contas')
@login_required
def plano_contas():
    """Lista o plano de contas hierárquico"""
    # Buscar contas organizadas por nível e tipo
    receitas = PlanoContas.query.filter_by(tipo='Receita').order_by(
        PlanoContas.codigo
    ).all()
    
    despesas = PlanoContas.query.filter_by(tipo='Despesa').order_by(
        PlanoContas.codigo
    ).all()
    
    return render_template('financeiro/plano_contas.html',
                         receitas=receitas,
                         despesas=despesas)


@financeiro_bp.route('/plano-contas/novo', methods=['GET', 'POST'])
@login_required
def novo_plano_conta():
    """Cadastra nova conta no plano de contas"""
    if not current_user.is_admin():
        flash('Apenas administradores podem gerenciar o plano de contas.', 'danger')
        return redirect(url_for('financeiro.plano_contas'))
    
    if request.method == 'POST':
        try:
            conta = PlanoContas(
                codigo=request.form.get('codigo'),
                nome=request.form.get('nome'),
                tipo=request.form.get('tipo'),
                nivel=int(request.form.get('nivel', 1)),
                descricao=request.form.get('descricao'),
                aceita_lancamento=request.form.get('aceita_lancamento') == 'on',
                ordem=int(request.form.get('ordem', 0))
            )
            
            # Associar categoria pai se informado
            categoria_pai_id = request.form.get('categoria_pai_id')
            if categoria_pai_id:
                conta.categoria_pai_id = int(categoria_pai_id)
            
            db.session.add(conta)
            db.session.commit()
            
            flash('Conta adicionada ao plano de contas com sucesso!', 'success')
            return redirect(url_for('financeiro.plano_contas'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao adicionar conta: {str(e)}', 'danger')
    
    # Buscar contas para selecionar como pai
    contas_pai = PlanoContas.query.filter(
        PlanoContas.aceita_lancamento == False
    ).order_by(PlanoContas.codigo).all()
    
    return render_template('financeiro/plano_conta_form.html',
                         conta=None,
                         contas_pai=contas_pai)


# ========== CONTAS A PAGAR ==========

@financeiro_bp.route('/contas-pagar')
@login_required
def contas_pagar():
    """Lista contas a pagar (despesas pendentes e agendadas)"""
    # Obter filtros
    mes = request.args.get('mes', datetime.now().month, type=int)
    ano = request.args.get('ano', datetime.now().year, type=int)
    fornecedor_id = request.args.get('fornecedor', type=int)
    situacao = request.args.get('situacao', '')
    
    hoje = datetime.now().date()
    from datetime import timedelta
    
    # Query base para o período selecionado
    base_query = RegistroFinanceiro.query.filter(
        RegistroFinanceiro.tipo == 'Despesa',
        extract('month', RegistroFinanceiro.data_vencimento) == mes,
        extract('year', RegistroFinanceiro.data_vencimento) == ano
    )
    
    # Aplicar filtro de fornecedor
    if fornecedor_id:
        base_query = base_query.filter_by(fornecedor_id=fornecedor_id)
    
    # Vencidas
    vencidas_query = base_query.filter(
        RegistroFinanceiro.status.in_(['Pendente', 'Agendado']),
        RegistroFinanceiro.data_vencimento < hoje
    )
    if situacao == 'vencidas':
        vencidas = vencidas_query.order_by(RegistroFinanceiro.data_vencimento).all()
    else:
        vencidas = vencidas_query.order_by(RegistroFinanceiro.data_vencimento).limit(10).all()
    
    # Vencendo hoje
    vencendo_hoje_query = base_query.filter(
        RegistroFinanceiro.status.in_(['Pendente', 'Agendado']),
        RegistroFinanceiro.data_vencimento == hoje
    )
    if situacao == 'hoje':
        vencendo_hoje = vencendo_hoje_query.all()
    else:
        vencendo_hoje = vencendo_hoje_query.limit(10).all()
    
    # A vencer
    a_vencer_query = base_query.filter(
        RegistroFinanceiro.status.in_(['Pendente', 'Agendado']),
        RegistroFinanceiro.data_vencimento > hoje
    )
    if situacao == 'a_vencer':
        a_vencer = a_vencer_query.order_by(RegistroFinanceiro.data_vencimento).all()
    else:
        a_vencer = a_vencer_query.order_by(RegistroFinanceiro.data_vencimento).limit(10).all()
    
    # Pagas
    pagas_query = base_query.filter(RegistroFinanceiro.status == 'Pago')
    if situacao == 'pagas':
        pagas = pagas_query.order_by(RegistroFinanceiro.data_pagamento.desc()).all()
    else:
        pagas = pagas_query.order_by(RegistroFinanceiro.data_pagamento.desc()).limit(10).all()
    
    # Totais (considerar todas as contas do período, não apenas as limitadas)
    total_vencidas = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
        RegistroFinanceiro.tipo == 'Despesa',
        RegistroFinanceiro.status.in_(['Pendente', 'Agendado']),
        RegistroFinanceiro.data_vencimento < hoje,
        extract('month', RegistroFinanceiro.data_vencimento) == mes,
        extract('year', RegistroFinanceiro.data_vencimento) == ano
    ).scalar() or 0
    
    total_vencendo_hoje = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
        RegistroFinanceiro.tipo == 'Despesa',
        RegistroFinanceiro.status.in_(['Pendente', 'Agendado']),
        RegistroFinanceiro.data_vencimento == hoje,
        extract('month', RegistroFinanceiro.data_vencimento) == mes,
        extract('year', RegistroFinanceiro.data_vencimento) == ano
    ).scalar() or 0
    
    total_a_vencer = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
        RegistroFinanceiro.tipo == 'Despesa',
        RegistroFinanceiro.status.in_(['Pendente', 'Agendado']),
        RegistroFinanceiro.data_vencimento > hoje,
        extract('month', RegistroFinanceiro.data_vencimento) == mes,
        extract('year', RegistroFinanceiro.data_vencimento) == ano
    ).scalar() or 0
    
    total_pagas = db.session.query(func.sum(RegistroFinanceiro.valor)).filter(
        RegistroFinanceiro.tipo == 'Despesa',
        RegistroFinanceiro.status == 'Pago',
        extract('month', RegistroFinanceiro.data_vencimento) == mes,
        extract('year', RegistroFinanceiro.data_vencimento) == ano
    ).scalar() or 0
    
    # Total geral do período
    total_periodo = total_vencidas + total_vencendo_hoje + total_a_vencer + total_pagas
    
    # Contagem de contas
    count_vencidas = vencidas_query.count()
    count_hoje = vencendo_hoje_query.count()
    count_a_vencer = a_vencer_query.count()
    count_pagas = pagas_query.count()
    
    # Buscar fornecedores para filtro
    fornecedores = Fornecedor.query.filter_by(ativo=True).order_by(Fornecedor.nome).all()
    
    return render_template('financeiro/contas_pagar.html',
                         vencidas=vencidas,
                         vencendo_hoje=vencendo_hoje,
                         a_vencer=a_vencer,
                         pagas=pagas,
                         total_vencidas=total_vencidas,
                         total_vencendo_hoje=total_vencendo_hoje,
                         total_a_vencer=total_a_vencer,
                         total_pagas=total_pagas,
                         total_periodo=total_periodo,
                         count_vencidas=count_vencidas,
                         count_hoje=count_hoje,
                         count_a_vencer=count_a_vencer,
                         count_pagas=count_pagas,
                         fornecedores=fornecedores,
                         mes_selecionado=mes,
                         ano_selecionado=ano,
                         fornecedor_selecionado=fornecedor_id,
                         situacao_selecionada=situacao,
                         hoje=hoje)


@financeiro_bp.route('/contas-pagar/<int:id>/pagar', methods=['POST'])
@login_required
def pagar_conta(id):
    """Marca uma despesa como paga"""
    despesa = RegistroFinanceiro.query.get_or_404(id)
    
    try:
        despesa.status = 'Pago'
        despesa.data_pagamento = datetime.now().date()  # Data efetiva do pagamento
        despesa.data_aprovacao = datetime.now()
        despesa.aprovado_por = current_user.id
        despesa.updated_at = datetime.now()
        
        # Se informou comprovante
        if 'comprovante' in request.files:
            file = request.files['comprovante']
            if file and file.filename:
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
                comprovante_filename = f'{timestamp}_{filename}'
                file.save(os.path.join('static/uploads/comprovantes', comprovante_filename))
                despesa.comprovante = comprovante_filename
        
        db.session.commit()
        
        flash(f'Despesa {despesa.numero_recibo} marcada como paga!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao marcar despesa como paga: {str(e)}', 'danger')
    
    return redirect(url_for('financeiro.contas_pagar'))


# ========== ORÇAMENTO (BUDGET) ==========

@financeiro_bp.route('/orcamento')
@login_required
def orcamento():
    """Dashboard de orçamento anual e mensal"""
    ano = request.args.get('ano', datetime.now().year, type=int)
    
    # Atualizar valores realizados de todos os orçamentos do ano
    orcamentos = Orcamento.query.filter_by(ano=ano, ativo=True).all()
    for orc in orcamentos:
        orc.calcular_realizado()
    db.session.commit()
    
    # Orçamentos anuais (sem mês definido)
    orcamentos_anuais = Orcamento.query.filter_by(
        ano=ano, mes=None, ativo=True
    ).order_by(Orcamento.departamento).all()
    
    # Orçamentos mensais (agrupados por mês)
    orcamentos_mensais = {}
    for mes in range(1, 13):
        orcamentos_mes = Orcamento.query.filter_by(
            ano=ano, mes=mes, ativo=True
        ).all()
        if orcamentos_mes:
            orcamentos_mensais[mes] = orcamentos_mes
    
    # Totais gerais
    total_previsto = sum(float(o.valor_previsto or 0) for o in orcamentos_anuais)
    total_realizado = sum(float(o.valor_realizado or 0) for o in orcamentos_anuais)
    total_saldo = total_previsto - total_realizado
    
    # Orçamentos em alerta
    em_alerta = [o for o in orcamentos if o.esta_em_alerta() and not o.esta_estourado()]
    estourados = [o for o in orcamentos if o.esta_estourado()]
    
    return render_template('financeiro/orcamento.html',
                         ano=ano,
                         orcamentos_anuais=orcamentos_anuais,
                         orcamentos_mensais=orcamentos_mensais,
                         total_previsto=total_previsto,
                         total_realizado=total_realizado,
                         total_saldo=total_saldo,
                         em_alerta=em_alerta,
                         estourados=estourados)


@financeiro_bp.route('/orcamento/novo', methods=['GET', 'POST'])
@login_required
def novo_orcamento():
    """Cadastra novo orçamento"""
    if not current_user.is_admin():
        flash('Apenas administradores podem gerenciar orçamentos.', 'danger')
        return redirect(url_for('financeiro.orcamento'))
    
    if request.method == 'POST':
        try:
            # Verificar se já existe orçamento com mesmos parâmetros
            ano = int(request.form.get('ano'))
            mes = request.form.get('mes')
            mes = int(mes) if mes else None
            plano_contas_id = request.form.get('plano_contas_id')
            plano_contas_id = int(plano_contas_id) if plano_contas_id else None
            departamento = request.form.get('departamento')
            
            existe = Orcamento.query.filter_by(
                ano=ano,
                mes=mes,
                plano_contas_id=plano_contas_id,
                departamento=departamento
            ).first()
            
            if existe:
                flash('Já existe um orçamento com estes parâmetros!', 'warning')
                return redirect(url_for('financeiro.novo_orcamento'))
            
            orcamento = Orcamento(
                ano=ano,
                mes=mes,
                plano_contas_id=plano_contas_id,
                departamento=departamento,
                valor_previsto=float(request.form.get('valor_previsto')),
                alerta_percentual=int(request.form.get('alerta_percentual', 80)),
                observacoes=request.form.get('observacoes'),
                created_by=current_user.id
            )
            
            db.session.add(orcamento)
            db.session.commit()
            
            # Calcular realizado imediatamente
            orcamento.calcular_realizado()
            db.session.commit()
            
            flash('Orçamento cadastrado com sucesso!', 'success')
            return redirect(url_for('financeiro.orcamento', ano=ano))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao cadastrar orçamento: {str(e)}', 'danger')
    
    # Buscar planos de contas de despesa
    planos_despesa = PlanoContas.query.filter_by(
        tipo='Despesa', aceita_lancamento=True
    ).order_by(PlanoContas.codigo).all()
    
    # Departamentos comuns
    departamentos = [
        'Departamento Infantil',
        'Departamento de Jovens',
        'Departamento de Música',
        'Escola Bíblica Dominical',
        'Departamento de Missões',
        'Assistência Social',
        'Eventos',
        'Manutenção'
    ]
    
    return render_template('financeiro/orcamento_form.html',
                         orcamento=None,
                         planos_despesa=planos_despesa,
                         departamentos=departamentos)


@financeiro_bp.route('/orcamento/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def editar_orcamento(id):
    """Edita orçamento existente"""
    if not current_user.is_admin():
        flash('Apenas administradores podem gerenciar orçamentos.', 'danger')
        return redirect(url_for('financeiro.orcamento'))
    
    orcamento = Orcamento.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            orcamento.valor_previsto = float(request.form.get('valor_previsto'))
            orcamento.alerta_percentual = int(request.form.get('alerta_percentual', 80))
            orcamento.observacoes = request.form.get('observacoes')
            orcamento.ativo = request.form.get('ativo') == 'on'
            orcamento.updated_at = datetime.now()
            
            db.session.commit()
            
            # Recalcular realizado
            orcamento.calcular_realizado()
            db.session.commit()
            
            flash('Orçamento atualizado com sucesso!', 'success')
            return redirect(url_for('financeiro.orcamento', ano=orcamento.ano))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao atualizar orçamento: {str(e)}', 'danger')
    
    # Buscar planos de contas de despesa
    planos_despesa = PlanoContas.query.filter_by(
        tipo='Despesa', aceita_lancamento=True
    ).order_by(PlanoContas.codigo).all()
    
    departamentos = [
        'Departamento Infantil',
        'Departamento de Jovens',
        'Departamento de Música',
        'Escola Bíblica Dominical',
        'Departamento de Missões',
        'Assistência Social',
        'Eventos',
        'Manutenção'
    ]
    
    return render_template('financeiro/orcamento_form.html',
                         orcamento=orcamento,
                         planos_despesa=planos_despesa,
                         departamentos=departamentos)


@financeiro_bp.route('/orcamento/<int:id>/detalhes')
@login_required
def detalhes_orcamento(id):
    """Visualiza detalhes e lançamentos de um orçamento"""
    orcamento = Orcamento.query.get_or_404(id)
    
    # Recalcular realizado
    orcamento.calcular_realizado()
    db.session.commit()
    
    # Buscar lançamentos que compõem o realizado
    query = RegistroFinanceiro.query.filter(
        RegistroFinanceiro.tipo == 'Despesa',
        RegistroFinanceiro.status.in_(['Confirmado', 'Pago']),
        extract('year', RegistroFinanceiro.data_registro) == orcamento.ano
    )
    
    if orcamento.mes:
        query = query.filter(extract('month', RegistroFinanceiro.data_registro) == orcamento.mes)
    
    if orcamento.plano_contas_id:
        query = query.filter(RegistroFinanceiro.plano_contas_id == orcamento.plano_contas_id)
    
    if orcamento.departamento:
        query = query.filter(RegistroFinanceiro.centro_custo.contains(orcamento.departamento))
    
    lancamentos = query.order_by(RegistroFinanceiro.data_registro.desc()).all()
    
    return render_template('financeiro/orcamento_detalhes.html',
                         orcamento=orcamento,
                         lancamentos=lancamentos)


@financeiro_bp.route('/api/orcamento/<int:id>/atualizar', methods=['POST'])
@login_required
def api_atualizar_orcamento(id):
    """API para atualizar valor realizado do orçamento"""
    orcamento = Orcamento.query.get_or_404(id)
    
    try:
        realizado = orcamento.calcular_realizado()
        db.session.commit()
        
        return jsonify({
            'success': True,
            'valor_realizado': float(orcamento.valor_realizado),
            'percentual_utilizado': float(orcamento.percentual_utilizado),
            'saldo_disponivel': orcamento.saldo_disponivel(),
            'em_alerta': orcamento.esta_em_alerta(),
            'estourado': orcamento.esta_estourado()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400


# ========== COMPROVANTE DE DÍZIMO/OFERTA E AGRADECIMENTO ==========

@financeiro_bp.route('/comprovante/<int:id>')
@login_required
def comprovante_dizimo(id):
    """Exibe o comprovante de dízimo/oferta para impressão ou compartilhamento"""
    registro = RegistroFinanceiro.query.get_or_404(id)
    
    # Verificar se é uma receita (Dízimo, Oferta, Doação)
    if registro.tipo not in ['Dizimo', 'Dízimo', 'Oferta', 'Doação']:
        flash('Comprovante disponível apenas para dízimos, ofertas e doações.', 'warning')
        return redirect(url_for('financeiro.index'))
    
    # Buscar configurações da igreja
    config = {
        'nome_igreja': Configuracao.obter('igreja_nome', 'MEVAM BRASÍLIA'),
        'razao_social': Configuracao.obter('igreja_razao_social', 'MISSÃO EVANGÉLICA VINDE A MIM - MEVAM'),
        'cnpj': Configuracao.obter('igreja_cnpj', '37.705.916/0001-57'),
        'logo': Configuracao.obter('logo_igreja', 'uploads/config/logo_igreja.png'),
        'endereco': Configuracao.obter('igreja_endereco', 'Qnn 2 Loja 07, Ceilândia, Brasília-DF'),
        'telefone': Configuracao.obter('igreja_telefone', '61 99818-7484'),
        'email': Configuracao.obter('igreja_email', 'contatomevam@gmail.com'),
        'site': Configuracao.obter('igreja_site', 'https://mevambrasilia.netlify.app/')
    }
    
    return render_template('financeiro/comprovante_dizimo.html',
                         registro=registro,
                         config=config)


@financeiro_bp.route('/recibo/<int:id>')
@login_required
def recibo_impressao(id):
    """Exibe o recibo profissional para impressão A4"""
    registro = RegistroFinanceiro.query.get_or_404(id)
    
    # Verificar se é uma receita (Dízimo, Oferta, Doação)
    if registro.tipo not in ['Dizimo', 'Dízimo', 'Oferta', 'Doação']:
        flash('Recibo disponível apenas para dízimos, ofertas e doações.', 'warning')
        return redirect(url_for('financeiro.index'))
    
    # Tipo formatado
    tipo_documento = 'Dízimo' if registro.tipo in ['Dizimo', 'Dízimo'] else registro.tipo
    
    # Configuração da igreja
    config_igreja = {
        'nome': Configuracao.obter('igreja_nome', 'Igreja'),
        'cnpj': Configuracao.obter('igreja_cnpj', ''),
        'endereco': Configuracao.obter('igreja_endereco', ''),
        'telefone': Configuracao.obter('igreja_telefone', ''),
        'email': Configuracao.obter('igreja_email', ''),
        'site': Configuracao.obter('igreja_site', ''),
        'logo': Configuracao.obter('logo_igreja', 'uploads/config/logo_igreja.png')
    }
    
    # Valor por extenso
    valor_extenso = numero_por_extenso(float(registro.valor))
    
    return render_template('financeiro/recibo_impressao.html',
                         registro=registro,
                         config_igreja=config_igreja,
                         tipo_documento=tipo_documento,
                         valor_extenso=valor_extenso,
                         data_impressao=datetime.now())


def numero_por_extenso(valor):
    """Converte número para valor por extenso em português"""
    unidades = ['', 'um', 'dois', 'três', 'quatro', 'cinco', 'seis', 'sete', 'oito', 'nove']
    especiais = ['dez', 'onze', 'doze', 'treze', 'quatorze', 'quinze', 'dezesseis', 'dezessete', 'dezoito', 'dezenove']
    dezenas = ['', '', 'vinte', 'trinta', 'quarenta', 'cinquenta', 'sessenta', 'setenta', 'oitenta', 'noventa']
    centenas = ['', 'cento', 'duzentos', 'trezentos', 'quatrocentos', 'quinhentos', 'seiscentos', 'setecentos', 'oitocentos', 'novecentos']
    
    def extenso_ate_999(n):
        if n == 0:
            return ''
        if n == 100:
            return 'cem'
        
        resultado = []
        c = n // 100
        d = (n % 100) // 10
        u = n % 10
        
        if c > 0:
            resultado.append(centenas[c])
        
        if d == 1:  # 10-19
            resultado.append(especiais[u])
        else:
            if d > 0:
                resultado.append(dezenas[d])
            if u > 0:
                resultado.append(unidades[u])
        
        return ' e '.join(resultado)
    
    reais = int(valor)
    centavos = round((valor - reais) * 100)
    
    if reais == 0:
        parte_reais = 'zero reais'
    elif reais == 1:
        parte_reais = 'um real'
    else:
        if reais >= 1000:
            milhares = reais // 1000
            resto = reais % 1000
            if milhares == 1:
                parte_reais = 'mil'
            else:
                parte_reais = extenso_ate_999(milhares) + ' mil'
            if resto > 0:
                parte_reais += ' e ' + extenso_ate_999(resto)
            parte_reais += ' reais'
        else:
            parte_reais = extenso_ate_999(reais) + ' reais'
    
    if centavos == 0:
        return parte_reais
    elif centavos == 1:
        return parte_reais + ' e um centavo'
    else:
        return parte_reais + ' e ' + extenso_ate_999(centavos) + ' centavos'


@financeiro_bp.route('/comprovante/<int:id>/enviar-whatsapp', methods=['POST'])
@login_required
def enviar_agradecimento_whatsapp(id):
    """Prepara o link do WhatsApp para envio de agradecimento"""
    registro = RegistroFinanceiro.query.get_or_404(id)
    
    # Verificar se é uma receita
    if registro.tipo not in ['Dizimo', 'Dízimo', 'Oferta', 'Doação']:
        return jsonify({'success': False, 'error': 'Tipo de registro inválido'}), 400
    
    # Verificar se tem membro associado
    if not registro.membro:
        return jsonify({'success': False, 'error': 'Nenhum membro associado a este registro'}), 400
    
    # Verificar se o membro tem WhatsApp
    whatsapp = registro.membro.whatsapp or registro.membro.telefone
    if not whatsapp:
        return jsonify({'success': False, 'error': 'Membro não possui WhatsApp cadastrado'}), 400
    
    # Limpar número (remover caracteres não numéricos)
    numero_limpo = ''.join(filter(str.isdigit, whatsapp))
    
    # Adicionar código do país se necessário
    if len(numero_limpo) == 11:  # (XX) 9XXXX-XXXX
        numero_limpo = '55' + numero_limpo
    elif len(numero_limpo) == 10:  # (XX) XXXX-XXXX
        numero_limpo = '55' + numero_limpo
    
    # Buscar configurações da igreja
    nome_igreja = Configuracao.obter('igreja_nome', 'MEVAM BRASÍLIA')
    
    # Tipo de contribuição formatado
    tipo_formatado = 'Dízimo' if registro.tipo in ['Dizimo', 'Dízimo'] else registro.tipo
    
    # Montar mensagem de agradecimento
    mensagem = f"""🙏 *Paz do Senhor, {registro.membro.nome_completo.split()[0]}!*

A *{nome_igreja}* agradece de coração sua fidelidade e generosidade!

📋 *Comprovante de {tipo_formatado}*
━━━━━━━━━━━━━━━━━━━━
📅 Data: {registro.data_registro.strftime('%d/%m/%Y')}
💰 Valor: R$ {float(registro.valor):,.2f}
🧾 Recibo: {registro.numero_recibo or 'N/A'}
━━━━━━━━━━━━━━━━━━━━

_"Cada um dê conforme determinou em seu coração, não com pesar ou por obrigação, pois Deus ama quem dá com alegria."_
*2 Coríntios 9:7*

Que Deus abençoe abundantemente sua vida e família! 🙌

Com amor,
*{nome_igreja}*"""
    
    # Codificar mensagem para URL
    import urllib.parse
    mensagem_codificada = urllib.parse.quote(mensagem)
    
    # Gerar link do WhatsApp
    link_whatsapp = f"https://wa.me/{numero_limpo}?text={mensagem_codificada}"
    
    # Registrar que o agradecimento foi enviado
    try:
        registro.agradecimento_enviado = True
        registro.agradecimento_tipo = 'whatsapp'
        registro.agradecimento_enviado_em = datetime.now()
        registro.updated_at = datetime.now()
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        # Não bloquear o envio por causa do erro de registro
        pass
    
    return jsonify({
        'success': True,
        'link_whatsapp': link_whatsapp,
        'numero': whatsapp,
        'membro': registro.membro.nome_completo
    })


@financeiro_bp.route('/api/registros-para-agradecer')
@login_required
def registros_para_agradecer():
    """Lista registros de dízimos/ofertas que ainda não receberam agradecimento"""
    # Buscar registros de receitas que têm membro associado e não tiveram agradecimento enviado
    registros = RegistroFinanceiro.query.filter(
        RegistroFinanceiro.tipo.in_(['Dizimo', 'Dízimo', 'Oferta', 'Doação']),
        RegistroFinanceiro.membro_id.isnot(None),
        RegistroFinanceiro.agradecimento_enviado == False,
        RegistroFinanceiro.status.in_(['Confirmado', 'Pago'])
    ).order_by(RegistroFinanceiro.data_registro.desc()).limit(50).all()
    
    resultado = []
    for reg in registros:
        if reg.membro and (reg.membro.whatsapp or reg.membro.telefone):
            resultado.append({
                'id': reg.id,
                'tipo': 'Dízimo' if reg.tipo in ['Dizimo', 'Dízimo'] else reg.tipo,
                'valor': float(reg.valor),
                'data': reg.data_registro.strftime('%d/%m/%Y'),
                'membro': reg.membro.nome_completo,
                'whatsapp': reg.membro.whatsapp or reg.membro.telefone
            })
    
    return jsonify(resultado)


@financeiro_bp.route('/api/registro/<int:id>')
@login_required
def api_get_registro(id):
    """Retorna os dados de um registro financeiro para visualização/edição"""
    try:
        registro = RegistroFinanceiro.query.get_or_404(id)
        
        # Construir resposta com tratamento de erro para cada campo
        response_data = {
            'id': registro.id,
            'tipo': registro.tipo,
            'subtipo': registro.subtipo or '',
            'valor': float(registro.valor) if registro.valor else 0,
            'status': registro.status or 'Pendente',
            'observacoes': registro.observacoes or '',
            'centro_custo': registro.centro_custo or '',
            'numero_recibo': registro.numero_recibo or '',
            'numero_documento': registro.numero_documento or '',
            'comprovante': registro.comprovante or ''
        }
        
        # Datas com tratamento
        try:
            response_data['data_registro'] = registro.data_registro.strftime('%Y-%m-%d') if registro.data_registro else None
        except:
            response_data['data_registro'] = None
            
        try:
            response_data['data_vencimento'] = registro.data_vencimento.strftime('%Y-%m-%d') if registro.data_vencimento else None
        except:
            response_data['data_vencimento'] = None
            
        try:
            response_data['data_pagamento'] = registro.data_pagamento.strftime('%Y-%m-%d') if registro.data_pagamento else None
        except:
            response_data['data_pagamento'] = None
        
        # Relacionamentos com tratamento
        response_data['fornecedor_id'] = registro.fornecedor_id
        try:
            response_data['fornecedor_nome'] = registro.fornecedor.nome if registro.fornecedor else None
        except:
            response_data['fornecedor_nome'] = None
            
        response_data['conta_bancaria_id'] = registro.conta_bancaria_id
        try:
            response_data['conta_bancaria_nome'] = registro.conta_bancaria.nome if registro.conta_bancaria else None
        except:
            response_data['conta_bancaria_nome'] = None
            
        response_data['membro_id'] = registro.membro_id
        try:
            response_data['membro_nome'] = registro.membro.nome_completo if registro.membro else None
        except:
            response_data['membro_nome'] = None
        
        return jsonify(response_data)
        
    except Exception as e:
        import traceback
        print(f"ERRO API REGISTRO: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'error': str(e), 'trace': traceback.format_exc()}), 500


@financeiro_bp.route('/registro/<int:id>/editar', methods=['POST'])
@login_required  
def editar_registro(id):
    """Edita um registro financeiro existente"""
    registro = RegistroFinanceiro.query.get_or_404(id)
    
    try:
        # Verificar permissão
        if not current_user.is_admin() and registro.registrado_por != current_user.id:
            return jsonify({'success': False, 'error': 'Sem permissão para editar este registro'}), 403
        
        data = request.get_json() if request.is_json else request.form
        
        # Atualizar campos
        if 'subtipo' in data:
            registro.subtipo = data['subtipo']
        if 'valor' in data:
            registro.valor = float(data['valor'].replace(',', '.')) if isinstance(data['valor'], str) else float(data['valor'])
        if 'data_vencimento' in data and data['data_vencimento']:
            registro.data_vencimento = datetime.strptime(data['data_vencimento'], '%Y-%m-%d').date()
        if 'observacoes' in data:
            registro.observacoes = data['observacoes']
        if 'fornecedor_id' in data:
            registro.fornecedor_id = int(data['fornecedor_id']) if data['fornecedor_id'] else None
        if 'conta_bancaria_id' in data:
            registro.conta_bancaria_id = int(data['conta_bancaria_id']) if data['conta_bancaria_id'] else None
        if 'centro_custo' in data:
            registro.centro_custo = data['centro_custo']
        
        db.session.commit()
        return jsonify({'success': True, 'message': 'Registro atualizado com sucesso'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


