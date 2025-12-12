# Sistema de Orçamento (Budget)

## Visão Geral

O módulo de Orçamento permite que a igreja planeje e controle suas despesas de forma eficiente, evitando gastos excessivos e garantindo a sustentabilidade financeira. O sistema oferece alertas automáticos quando departamentos estão próximos de estourar seus orçamentos.

## Funcionalidades Principais

### 1. **Planejamento Orçamentário**

#### Orçamento Anual por Departamento
Defina quanto cada departamento pode gastar no ano:
- **Departamento Infantil**: R$ 12.000,00/ano
- **Departamento de Jovens**: R$ 15.000,00/ano
- **Departamento de Música**: R$ 10.000,00/ano
- **EBD**: R$ 8.000,00/ano
- **Missões**: R$ 30.000,00/ano
- **Assistência Social**: R$ 20.000,00/ano

#### Orçamento Mensal por Categoria
Para despesas recorrentes (água, luz, internet):
- **Energia Elétrica**: R$ 1.500,00/mês
- **Água**: R$ 800,00/mês
- **Internet e Telefone**: R$ 600,00/mês
- **Material de Escritório**: R$ 400,00/mês
- **Material de Limpeza**: R$ 300,00/mês

### 2. **Cálculo Automático**

O sistema calcula automaticamente:
- ✅ **Valor Realizado**: Soma das despesas confirmadas/pagas
- ✅ **Percentual Utilizado**: (Realizado / Previsto) × 100
- ✅ **Saldo Disponível**: Previsto - Realizado
- ✅ **Status do Orçamento**: Normal, Alerta ou Estourado

### 3. **Sistema de Alertas**

#### Alerta Amarelo (Warning)
Quando o orçamento atinge o percentual configurado (padrão: 80%):
```
⚠️ Atenção! Departamento de Jovens atingiu 85% do orçamento
   Previsto: R$ 15.000,00
   Realizado: R$ 12.750,00
   Saldo: R$ 2.250,00
```

#### Alerta Vermelho (Danger)
Quando o orçamento é estourado (>100%):
```
🚨 Orçamento Estourado! Departamento de Música
   Previsto: R$ 10.000,00
   Realizado: R$ 11.200,00
   Acima do limite: R$ 1.200,00
```

### 4. **Vínculo Automático com Lançamentos**

O sistema vincula despesas ao orçamento baseado em:

#### Por Departamento
Se o **Centro de Custo** do lançamento contém o nome do departamento:
```python
Lançamento:
- Centro de Custo: "Departamento de Jovens - Retiro"
- Valor: R$ 1.500,00

→ Vinculado automaticamente ao orçamento "Departamento de Jovens"
```

#### Por Plano de Contas
Se o lançamento usa a categoria orçada:
```python
Lançamento:
- Plano de Contas: "2.2.02 - Energia Elétrica"
- Valor: R$ 1.450,00
- Data: Março/2025

→ Vinculado ao orçamento mensal de Março
```

### 5. **Dashboard Visual**

#### Resumo Geral
- Total Previsto para o ano
- Total Realizado até o momento
- Saldo Disponível
- Percentual geral utilizado

#### Barras de Progresso
Indicadores visuais coloridos:
- 🟢 **Verde** (0-79%): Dentro do orçamento
- 🟡 **Amarelo** (80-99%): Em alerta
- 🔴 **Vermelho** (≥100%): Estourado

#### Accordion de Meses
Visualize orçamentos mensais organizados por mês com totais.

## Instalação

### 1. Executar o Script SQL

```bash
# No MySQL/MariaDB
mysql -u root -p gestaomevam_db < scripts/adicionar_orcamento.sql
```

Este script irá:
- Criar a tabela `orcamentos`
- Inserir orçamentos de exemplo para 2025
- Configurar orçamentos anuais por departamento
- Configurar orçamentos mensais para despesas fixas

### 2. Verificar Modelos

O modelo `Orcamento` possui métodos úteis:
```python
orcamento.calcular_realizado()    # Atualiza valor realizado
orcamento.esta_em_alerta()        # True se >= alerta_percentual
orcamento.esta_estourado()        # True se > 100%
orcamento.saldo_disponivel()      # Retorna saldo restante
```

## Fluxo de Trabalho

### Planejamento Anual (Janeiro)

1. **Acesse Financeiro → Orçamento**
2. **Clique em "Novo Orçamento"**
3. **Preencha:**
   - Ano: 2025
   - Mês: (vazio para anual)
   - Departamento: "Departamento de Jovens"
   - Valor Previsto: R$ 15.000,00
   - Alerta em: 80%
   - Observações: "Eventos, retiros, materiais didáticos"
4. **Salvar**

### Durante o Ano

#### Registrar Despesa
Ao lançar uma despesa:
```
Tipo: Despesa
Centro de Custo: "Departamento de Jovens - Material"
Valor: R$ 500,00
```

O sistema automaticamente:
1. ✅ Vincula ao orçamento do departamento
2. ✅ Atualiza valor realizado
3. ✅ Recalcula percentual
4. ✅ Verifica se atingiu alerta

#### Monitoramento
- Dashboard atualiza em tempo real
- Alertas aparecem no topo da página
- Barras de progresso mostram status visual
- Clique em "Detalhes" para ver todos os lançamentos

### Final do Mês

1. **Acesse o dashboard de orçamento**
2. **Revise orçamentos em alerta**
3. **Clique em "Detalhes" para investigar**
4. **Ajuste orçamentos se necessário**

## Casos de Uso

### Caso 1: Departamento de Jovens

**Situação:** Planejaram retiro que custará mais que o previsto

**Solução:**
1. Visualizar orçamento atual
2. Editar e aumentar valor previsto
3. Ou redistribuir de outro departamento
4. Documentar justificativa nas observações

### Caso 2: Energia Elétrica Cara

**Situação:** Conta de luz de Março veio R$ 2.000 (previsto R$ 1.500)

**Dashboard mostrará:**
```
🔴 Março - Energia Elétrica: 133% utilizado
   Alerta: Estourado em R$ 500,00
```

**Ações:**
1. Investigar motivo (vazamento, ar-condicionado)
2. Ajustar orçamento dos próximos meses
3. Implementar economia de energia

### Caso 3: Orçamento Trimestral de Eventos

**Configuração:**
```
Q1 (Janeiro): R$ 5.000,00
Q2 (Abril): R$ 8.000,00
Q3 (Julho): R$ 6.000,00
Q4 (Outubro): R$ 7.000,00
```

**Vantagem:** Controle mais granular que anual

## Melhores Práticas

### ✅ Defina Orçamentos Realistas
- Base em histórico de anos anteriores
- Adicione 10-15% de margem para imprevistos
- Revise trimestralmente

### ✅ Configure Alertas Apropriados
- Despesas fixas: 90% (pouca variação esperada)
- Departamentos: 80% (permite ajustes)
- Eventos: 75% (alta variabilidade)

### ✅ Monitore Regularmente
- Semanal: Tesoureiro revisa alertas
- Mensal: Reunião de diretoria analisa relatório
- Trimestral: Ajustes nos orçamentos

### ✅ Documente Decisões
Use o campo "Observações" para registrar:
- Por que aumentou/diminuiu orçamento
- Eventos especiais previstos
- Aprovações do conselho

### ⚠️ Evite
- ❌ Orçamentos muito apertados (causa alertas constantes)
- ❌ Não revisar orçamentos estourados
- ❌ Criar orçamentos sem base histórica
- ❌ Ignorar alertas do sistema

## Relatórios e Análises

### Disponíveis no Dashboard

1. **Resumo Geral do Ano**
   - Total previsto vs realizado
   - Saldo disponível global
   - Lista de orçamentos em alerta

2. **Por Departamento**
   - Progresso individual
   - Lançamentos detalhados
   - Comparação com outros departamentos

3. **Por Mês**
   - Orçamentos mensais agrupados
   - Totais por mês
   - Tendências

### Futuros Aprimoramentos

- 📊 Gráficos de evolução mensal
- 📈 Comparação ano a ano
- 💾 Exportação para Excel/PDF
- 🔔 Notificações por e-mail quando atingir alerta
- 🤖 Sugestões automáticas baseadas em histórico
- 📅 Projeção de gastos futuros

## Perguntas Frequentes

### Como vincular uma despesa a um orçamento?

**Resposta:** É automático! Basta:
- Preencher o "Centro de Custo" com o nome do departamento, OU
- Selecionar o "Plano de Contas" correto

### Posso ter orçamento anual E mensal?

**Resposta:** Sim! Por exemplo:
- Orçamento anual de R$ 15.000 para "Departamento de Jovens"
- E orçamentos mensais de R$ 1.500 para "Energia Elétrica"

### O que acontece se estourar o orçamento?

**Resposta:** 
- Sistema mostra alerta vermelho
- Administradores são notificados
- Mas não bloqueia lançamentos (evita travamentos operacionais)
- Decisão de aprovar ou não fica com tesoureiro/pastor

### Posso editar um orçamento no meio do ano?

**Resposta:** Sim! Use "Editar Orçamento" para:
- Aumentar/diminuir valor previsto
- Alterar percentual de alerta
- Desativar orçamento temporariamente

## Suporte Técnico

**Rotas Criadas:**
- `/financeiro/orcamento` - Dashboard principal
- `/financeiro/orcamento/novo` - Cadastro
- `/financeiro/orcamento/<id>/editar` - Edição
- `/financeiro/orcamento/<id>/detalhes` - Detalhes e lançamentos
- `/api/orcamento/<id>/atualizar` - API de atualização

**Templates:**
- `financeiro/orcamento.html`
- `financeiro/orcamento_form.html`
- `financeiro/orcamento_detalhes.html`

**Modelo:** `Orcamento` em `models.py`
