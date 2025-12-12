# Sistema de Gestão de Despesas

## Visão Geral

Este módulo implementa um sistema robusto de controle de despesas para organizações religiosas, com foco em transparência, auditoria e conformidade fiscal.

## Funcionalidades Implementadas

### 1. **Plano de Contas**
Sistema hierárquico de categorização financeira seguindo boas práticas contábeis:

#### Estrutura de Receitas (Grupo 1)
- **1.1 Receitas de Contribuições**
  - 1.1.01 - Dízimos
  - 1.1.02 - Ofertas Gerais
  - 1.1.03 - Ofertas de Missões
  - 1.1.04 - Ofertas de Construção
  - 1.1.05 - Doações Específicas

- **1.2 Receitas de Eventos**
  - 1.2.01 - Inscrições de Eventos
  - 1.2.02 - Venda de Materiais
  - 1.2.03 - Bazares e Promoções

- **1.3 Outras Receitas**
  - 1.3.01 - Rendimentos Financeiros
  - 1.3.02 - Aluguéis
  - 1.3.03 - Doações de Pessoas Jurídicas

#### Estrutura de Despesas (Grupo 2)
- **2.1 Despesas com Pessoal**
  - Salários, Encargos, Vale Transporte, Vale Refeição, Ajuda de Custo

- **2.2 Despesas Administrativas**
  - Água, Energia, Telefone, Material de Escritório/Limpeza, Contabilidade, Seguros, Taxas Bancárias

- **2.3 Despesas com Manutenção**
  - Manutenção Predial, Equipamentos, Veículos, Reformas e Melhorias

- **2.4 Despesas com Departamentos**
  - Infantil, Jovens, Música, EBD, Missões

- **2.5 Despesas com Eventos**
  - Congressos, Retiros, Eventos Evangelísticos, Coffee Break

- **2.6 Despesas com Assistência Social**
  - Cestas Básicas, Auxílio Funeral, Auxílio Médico, Auxílio Alimentação

- **2.7 Outras Despesas**
  - Despesas Financeiras, Multas e Juros, Despesas Diversas

### 2. **Gestão de Fornecedores**

#### Cadastro Completo
- Pessoa Física ou Jurídica
- CPF/CNPJ
- Dados de contato (telefone, e-mail)
- Endereço completo
- Categorização (Serviços, Concessionárias, etc.)
- Dados bancários para pagamento
- Chave PIX
- Status (Ativo/Inativo)

#### Funcionalidades
- Busca por nome, CPF ou CNPJ
- Filtro por categoria
- Visualização de histórico de despesas por fornecedor
- Total gasto e total pendente
- Controle de status (ativo/inativo)

**Rotas:**
- `/financeiro/fornecedores` - Listagem
- `/financeiro/fornecedores/novo` - Cadastro
- `/financeiro/fornecedores/<id>/editar` - Edição
- `/financeiro/fornecedores/<id>/visualizar` - Detalhes e histórico

### 3. **Contas a Pagar**

Sistema inteligente de controle de vencimentos com alertas visuais:

#### Categorias de Vencimento
1. **Vencidas** (Badge Vermelho)
   - Despesas com vencimento passado
   - Mostra dias de atraso
   - Alerta visual prioritário

2. **Vencendo Hoje** (Badge Amarelo)
   - Despesas com vencimento no dia atual
   - Requer atenção imediata

3. **Próximos 7 Dias** (Badge Azul)
   - Planejamento de curto prazo
   - Permite organização da semana

4. **Próximos 30 Dias** (Badge Primário)
   - Visão mensal de compromissos
   - Planejamento de caixa

#### Recursos
- Dashboard com cards resumindo totais por categoria
- Ação rápida "Pagar" que:
  - Marca despesa como paga
  - Registra aprovador e data
  - Permite upload de comprovante
- Ordenação por data de vencimento
- Filtros inteligentes automáticos

**Rota:** `/financeiro/contas-pagar`

### 4. **Anexos Digitais**

Sistema de upload e armazenamento de comprovantes:

- **Upload ao criar/editar lançamento**
  - Notas fiscais (PDF, imagens)
  - Recibos digitalizados
  - Comprovantes de pagamento
  - Timestamp automático no nome do arquivo
  - Armazenamento em `static/uploads/comprovantes/`

- **Upload ao pagar conta**
  - Comprovante de transferência/PIX
  - Vinculado automaticamente ao lançamento

- **Segurança**
  - Filenames sanitizados (secure_filename)
  - Validação de tipo de arquivo
  - Organização por data

### 5. **Melhorias no Modelo de Dados**

Novos campos em `RegistroFinanceiro`:
```python
fornecedor_id          # FK para Fornecedor
plano_contas_id        # FK para PlanoContas
parcela_atual          # Para despesas parceladas
total_parcelas         # Total de parcelas
numero_documento       # Nº da Nota Fiscal, Boleto, etc.
```

## Instalação e Configuração

### 1. Executar o Script SQL

```bash
# No MySQL/MariaDB
mysql -u root -p gestaomevam_db < scripts/adicionar_gestao_despesas.sql
```

Este script irá:
- Criar tabela `fornecedores`
- Criar tabela `plano_contas`
- Adicionar novos campos em `registros_financeiros`
- Popular o plano de contas padrão
- Inserir fornecedores de exemplo

### 2. Atualizar o Banco de Dados

Se estiver usando migrações Flask-Migrate:
```bash
flask db migrate -m "Adicionar gestão de despesas"
flask db upgrade
```

Ou manualmente:
```bash
mysql -u root -p gestaomevam_db < scripts/adicionar_gestao_despesas.sql
```

### 3. Verificar Permissões de Diretório

```bash
# Windows PowerShell
New-Item -ItemType Directory -Force -Path "static\uploads\comprovantes"
```

## Fluxo de Trabalho Recomendado

### Para Despesas Recorrentes (Água, Luz, Internet)
1. Acesse **Contas a Pagar**
2. Ao receber a fatura, crie um lançamento com:
   - Tipo: Despesa
   - Plano de Contas: 2.2.01 (Água) ou 2.2.02 (Energia)
   - Fornecedor: Companhia de Água/Energia
   - Data de Vencimento
   - Status: Agendado
   - Upload do boleto/fatura
3. No dia do vencimento, clique em "Pagar" e anexe comprovante

### Para Despesas Eventuais
1. Cadastre o fornecedor em **Fornecedores** (se novo)
2. Em **Financeiro > Novo Lançamento**:
   - Tipo: Despesa
   - Selecione Plano de Contas apropriado
   - Vincule ao Fornecedor
   - Anexe nota fiscal/recibo
   - Status: Pendente ou Pago

### Para Prestação de Contas ao Conselho Fiscal
1. Acesse **Plano de Contas** para visão hierárquica
2. Use **Relatórios** (quando implementado) filtrado por:
   - Período
   - Plano de Contas
   - Fornecedor
3. Todos os comprovantes estarão anexados aos lançamentos

## Vantagens do Sistema

### ✅ **Controle Rigoroso**
- Categorização padronizada impede lançamentos "genéricos"
- Vínculo obrigatório com fornecedor cadastrado
- Rastreabilidade completa (quem registrou, quem aprovou)

### ✅ **Prevenção de Desvios**
- Anexos digitais obrigatórios
- Aprovação em dois níveis (registro + pagamento)
- Histórico completo de alterações
- Auditoria facilitada

### ✅ **Transparência**
- Relatórios por categoria (departamento, tipo de despesa)
- Visualização de gastos por fornecedor
- Comprovantes acessíveis digitalmente
- Plano de contas padronizado

### ✅ **Eficiência Operacional**
- Alertas automáticos de vencimento
- Dashboard visual de pendências
- Busca rápida por fornecedor/categoria
- Recibos gerados automaticamente

## Próximos Passos Sugeridos

1. **Orçamento (Budget)**
   - Definir limites mensais por plano de contas
   - Alertas de estouro de orçamento
   - Comparativo orçado vs realizado

2. **Relatórios Avançados**
   - Balancete mensal
   - Demonstrativo por departamento
   - Gráficos de evolução de despesas
   - Exportação para Excel/PDF

3. **Workflow de Aprovação**
   - Despesas acima de X precisam aprovação do pastor/tesoureiro
   - Notificações por e-mail
   - Histórico de aprovações

4. **Integração Bancária**
   - Importação de extratos (OFX)
   - Conciliação automática
   - Geração de PIX via API

## Suporte e Documentação

- **Templates Criados:**
  - `financeiro/fornecedores.html`
  - `financeiro/fornecedor_form.html`
  - `financeiro/fornecedor_visualizar.html`
  - `financeiro/contas_pagar.html`
  - `financeiro/plano_contas.html`
  - `financeiro/plano_conta_form.html`

- **Rotas Adicionadas:**
  - Fornecedores: 4 rotas
  - Plano de Contas: 2 rotas
  - Contas a Pagar: 2 rotas

- **Modelos Criados:**
  - `Fornecedor`
  - `PlanoContas`
  - Campos adicionados em `RegistroFinanceiro`
