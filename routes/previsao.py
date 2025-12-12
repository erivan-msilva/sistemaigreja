"""
Rotas para Previsão de Gastos - Sistema Manual
Permite cadastrar, editar, duplicar e excluir previsões de gastos
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from extensions import db
from models import PrevisaoGasto
from datetime import datetime, date
from calendar import monthrange
from sqlalchemy import func

previsao_bp = Blueprint('previsao', __name__)


@previsao_bp.route('/previsao-gastos')
@login_required
def index():
    """Lista previsões de gastos do mês selecionado"""
    # Parâmetros de filtro
    mes = request.args.get('mes', datetime.now().month, type=int)
    ano = request.args.get('ano', datetime.now().year, type=int)
    categoria = request.args.get('categoria', '')
    status = request.args.get('status', '')
    
    # Query base
    query = PrevisaoGasto.query.filter(
        PrevisaoGasto.mes == mes,
        PrevisaoGasto.ano == ano
    )
    
    # Filtros
    if categoria:
        query = query.filter(PrevisaoGasto.categoria == categoria)
    if status:
        query = query.filter(PrevisaoGasto.status == status)
    
    previsoes = query.order_by(PrevisaoGasto.data_vencimento, PrevisaoGasto.descricao).all()
    
    # Verificar e atualizar itens atrasados
    hoje = date.today()
    for p in previsoes:
        if p.status == 'Previsto' and p.data_vencimento and p.data_vencimento < hoje:
            p.status = 'Atrasado'
    db.session.commit()
    
    # Totais
    total_previsto = sum(float(p.valor_previsto) for p in previsoes if p.status != 'Cancelado')
    total_realizado = sum(float(p.valor_realizado or 0) for p in previsoes if p.status == 'Pago')
    total_pendente = total_previsto - total_realizado
    
    # Categorias para filtro
    categorias = db.session.query(PrevisaoGasto.categoria).filter(
        PrevisaoGasto.categoria.isnot(None),
        PrevisaoGasto.categoria != ''
    ).distinct().all()
    categorias = sorted([c[0] for c in categorias if c[0]])
    
    # Nomes dos meses
    meses_nomes = ['', 'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
                   'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']
    
    return render_template('financeiro/previsao_gastos.html',
                         previsoes=previsoes,
                         mes=mes,
                         ano=ano,
                         mes_nome=meses_nomes[mes],
                         categoria_filtro=categoria,
                         status_filtro=status,
                         categorias=categorias,
                         total_previsto=total_previsto,
                         total_realizado=total_realizado,
                         total_pendente=total_pendente,
                         hoje=hoje)


@previsao_bp.route('/previsao-gastos/nova', methods=['POST'])
@login_required
def nova_previsao():
    """Cadastra nova previsão de gasto"""
    try:
        descricao = request.form.get('descricao')
        categoria = request.form.get('categoria')
        valor_previsto = request.form.get('valor_previsto', '0').replace('.', '').replace(',', '.')
        mes = request.form.get('mes', type=int)
        ano = request.form.get('ano', type=int)
        data_vencimento = request.form.get('data_vencimento')
        recorrente = request.form.get('recorrente') == 'on'
        observacoes = request.form.get('observacoes')
        
        previsao = PrevisaoGasto(
            descricao=descricao,
            categoria=categoria if categoria else None,
            valor_previsto=float(valor_previsto) if valor_previsto else 0,
            mes=mes,
            ano=ano,
            data_vencimento=datetime.strptime(data_vencimento, '%Y-%m-%d').date() if data_vencimento else None,
            recorrente=recorrente,
            observacoes=observacoes if observacoes else None,
            status='Previsto',
            created_by=current_user.id
        )
        
        db.session.add(previsao)
        db.session.commit()
        
        flash(f'Previsão "{descricao}" cadastrada com sucesso!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao cadastrar previsão: {str(e)}', 'danger')
    
    return redirect(url_for('previsao.index', mes=mes, ano=ano))


@previsao_bp.route('/previsao-gastos/<int:id>/editar', methods=['POST'])
@login_required
def editar_previsao(id):
    """Edita uma previsão de gasto"""
    previsao = PrevisaoGasto.query.get_or_404(id)
    
    try:
        previsao.descricao = request.form.get('descricao')
        previsao.categoria = request.form.get('categoria') or None
        valor = request.form.get('valor_previsto', '0').replace('.', '').replace(',', '.')
        previsao.valor_previsto = float(valor) if valor else 0
        
        data_vencimento = request.form.get('data_vencimento')
        previsao.data_vencimento = datetime.strptime(data_vencimento, '%Y-%m-%d').date() if data_vencimento else None
        
        previsao.recorrente = request.form.get('recorrente') == 'on'
        previsao.observacoes = request.form.get('observacoes') or None
        
        db.session.commit()
        flash('Previsão atualizada com sucesso!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao atualizar previsão: {str(e)}', 'danger')
    
    return redirect(url_for('previsao.index', mes=previsao.mes, ano=previsao.ano))


@previsao_bp.route('/previsao-gastos/<int:id>/excluir', methods=['POST'])
@login_required
def excluir_previsao(id):
    """Exclui uma previsão de gasto"""
    previsao = PrevisaoGasto.query.get_or_404(id)
    mes, ano = previsao.mes, previsao.ano
    
    try:
        db.session.delete(previsao)
        db.session.commit()
        flash('Previsão excluída com sucesso!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir previsão: {str(e)}', 'danger')
    
    return redirect(url_for('previsao.index', mes=mes, ano=ano))


@previsao_bp.route('/previsao-gastos/<int:id>/marcar-pago', methods=['POST'])
@login_required
def marcar_pago(id):
    """Marca uma previsão como paga"""
    previsao = PrevisaoGasto.query.get_or_404(id)
    
    try:
        valor_realizado = request.form.get('valor_realizado', '0').replace('.', '').replace(',', '.')
        previsao.valor_realizado = float(valor_realizado) if valor_realizado else float(previsao.valor_previsto)
        previsao.status = 'Pago'
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Gasto marcado como pago!',
            'valor_realizado': float(previsao.valor_realizado)
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@previsao_bp.route('/previsao-gastos/<int:id>/cancelar', methods=['POST'])
@login_required
def cancelar_previsao(id):
    """Cancela uma previsão de gasto"""
    previsao = PrevisaoGasto.query.get_or_404(id)
    
    try:
        previsao.status = 'Cancelado'
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Previsão cancelada!'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@previsao_bp.route('/previsao-gastos/<int:id>/reativar', methods=['POST'])
@login_required
def reativar_previsao(id):
    """Reativa uma previsão cancelada"""
    previsao = PrevisaoGasto.query.get_or_404(id)
    
    try:
        previsao.status = 'Previsto'
        previsao.valor_realizado = 0
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Previsão reativada!'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@previsao_bp.route('/previsao-gastos/<int:id>/duplicar', methods=['POST'])
@login_required
def duplicar_previsao(id):
    """Duplica uma previsão para outro mês"""
    previsao = PrevisaoGasto.query.get_or_404(id)
    
    try:
        mes_destino = request.form.get('mes_destino', type=int)
        ano_destino = request.form.get('ano_destino', type=int)
        
        # Calcular nova data de vencimento mantendo o mesmo dia
        nova_data_venc = None
        if previsao.data_vencimento:
            dia = min(previsao.data_vencimento.day, monthrange(ano_destino, mes_destino)[1])
            nova_data_venc = date(ano_destino, mes_destino, dia)
        
        nova_previsao = PrevisaoGasto(
            descricao=previsao.descricao,
            categoria=previsao.categoria,
            valor_previsto=previsao.valor_previsto,
            mes=mes_destino,
            ano=ano_destino,
            data_vencimento=nova_data_venc,
            recorrente=previsao.recorrente,
            observacoes=previsao.observacoes,
            status='Previsto',
            created_by=current_user.id
        )
        
        db.session.add(nova_previsao)
        db.session.commit()
        
        return jsonify({
            'success': True, 
            'message': f'Previsão duplicada para {mes_destino:02d}/{ano_destino}!'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@previsao_bp.route('/previsao-gastos/duplicar-mes', methods=['POST'])
@login_required
def duplicar_mes():
    """Duplica todas as previsões recorrentes de um mês para outro"""
    try:
        mes_origem = request.form.get('mes_origem', type=int)
        ano_origem = request.form.get('ano_origem', type=int)
        mes_destino = request.form.get('mes_destino', type=int)
        ano_destino = request.form.get('ano_destino', type=int)
        
        # Buscar previsões recorrentes do mês de origem
        previsoes_origem = PrevisaoGasto.query.filter(
            PrevisaoGasto.mes == mes_origem,
            PrevisaoGasto.ano == ano_origem,
            PrevisaoGasto.recorrente == True,
            PrevisaoGasto.status != 'Cancelado'
        ).all()
        
        if not previsoes_origem:
            flash('Nenhuma previsão recorrente encontrada no mês de origem.', 'warning')
            return redirect(url_for('previsao.index', mes=mes_origem, ano=ano_origem))
        
        count = 0
        for p in previsoes_origem:
            # Verificar se já existe
            existente = PrevisaoGasto.query.filter_by(
                descricao=p.descricao,
                mes=mes_destino,
                ano=ano_destino
            ).first()
            
            if not existente:
                nova_data_venc = None
                if p.data_vencimento:
                    dia = min(p.data_vencimento.day, monthrange(ano_destino, mes_destino)[1])
                    nova_data_venc = date(ano_destino, mes_destino, dia)
                
                nova = PrevisaoGasto(
                    descricao=p.descricao,
                    categoria=p.categoria,
                    valor_previsto=p.valor_previsto,
                    mes=mes_destino,
                    ano=ano_destino,
                    data_vencimento=nova_data_venc,
                    recorrente=p.recorrente,
                    observacoes=p.observacoes,
                    status='Previsto',
                    created_by=current_user.id
                )
                db.session.add(nova)
                count += 1
        
        db.session.commit()
        
        if count > 0:
            flash(f'{count} previsão(ões) duplicada(s) para {mes_destino:02d}/{ano_destino}!', 'success')
        else:
            flash('Todas as previsões já existem no mês de destino.', 'info')
        
        return redirect(url_for('previsao.index', mes=mes_destino, ano=ano_destino))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao duplicar previsões: {str(e)}', 'danger')
        return redirect(url_for('previsao.index'))


@previsao_bp.route('/previsao-gastos/<int:id>')
@login_required
def detalhes_previsao(id):
    """Retorna detalhes de uma previsão (JSON)"""
    previsao = PrevisaoGasto.query.get_or_404(id)
    
    return jsonify({
        'id': previsao.id,
        'descricao': previsao.descricao,
        'categoria': previsao.categoria or '',
        'valor_previsto': float(previsao.valor_previsto),
        'valor_realizado': float(previsao.valor_realizado or 0),
        'mes': previsao.mes,
        'ano': previsao.ano,
        'data_vencimento': previsao.data_vencimento.strftime('%Y-%m-%d') if previsao.data_vencimento else '',
        'recorrente': previsao.recorrente,
        'status': previsao.status,
        'observacoes': previsao.observacoes or ''
    })


@previsao_bp.route('/previsao-gastos/comparativo')
@login_required
def comparativo():
    """Comparativo anual previsto vs realizado"""
    ano = request.args.get('ano', datetime.now().year, type=int)
    
    meses_nomes = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
                   'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']
    
    resumo = []
    for mes in range(1, 13):
        # Total previsto
        total_previsto = db.session.query(func.sum(PrevisaoGasto.valor_previsto)).filter(
            PrevisaoGasto.mes == mes,
            PrevisaoGasto.ano == ano,
            PrevisaoGasto.status != 'Cancelado'
        ).scalar() or 0
        
        # Total realizado (pago)
        total_realizado = db.session.query(func.sum(PrevisaoGasto.valor_realizado)).filter(
            PrevisaoGasto.mes == mes,
            PrevisaoGasto.ano == ano,
            PrevisaoGasto.status == 'Pago'
        ).scalar() or 0
        
        total_previsto = float(total_previsto)
        total_realizado = float(total_realizado)
        diferenca = total_previsto - total_realizado
        percentual = (total_realizado / total_previsto * 100) if total_previsto > 0 else 0
        
        resumo.append({
            'mes': mes,
            'nome_mes': meses_nomes[mes - 1],
            'previsto': total_previsto,
            'realizado': total_realizado,
            'diferenca': diferenca,
            'percentual': percentual
        })
    
    total_ano_previsto = sum(r['previsto'] for r in resumo)
    total_ano_realizado = sum(r['realizado'] for r in resumo)
    
    return render_template('financeiro/previsao_resumo.html',
                         resumo=resumo,
                         ano=ano,
                         total_ano_previsto=total_ano_previsto,
                         total_ano_realizado=total_ano_realizado)
