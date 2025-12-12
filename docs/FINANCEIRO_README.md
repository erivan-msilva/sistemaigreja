# Sistema Financeiro - Nova Estrutura

## 📊 Visão Geral

O sistema financeiro foi completamente reorganizado para separar claramente **Receitas** e **Despesas**, facilitando o controle e oferecendo relatórios mais complexos.

---

## 🎯 Principais Melhorias

### 1. **Sistema de Abas Intuitivo**

A página principal do financeiro (`/financeiro`) agora possui **3 abas principais**:

#### 📥 **ABA RECEITAS**
- **Formulário exclusivo** para registro de entradas
- Tipos aceitos:
  - 💰 **Dízimos**
  - 🎁 **Ofertas**
  - ❤️ **Doações**
- Campos específicos:
  - Tipo de receita
  - Valor
  - Data do registro
  - Forma de pagamento (Dinheiro, PIX, Transferência, Cartão)
  - Membro doador (opcional - pode ser anônimo)
  - Conta bancária de destino
  - Observações
  - Upload de comprovante

#### 📤 **ABA DESPESAS (Contas a Pagar)**
- **Formulário exclusivo** para contas a pagar
- Campos específicos:
  - Descrição da despesa
  - Valor
  - Fornecedor (opcional)
  - Categoria (Energia, Água, Aluguel, etc.)
  - Data de emissão
  - **Data de vencimento**
  - Status (Pendente, Agendado, Pago)
  - Forma de pagamento
  - Conta bancária
  - Upload de nota fiscal/comprovante
- Link direto para o painel completo de **Contas a Pagar**

#### 📈 **ABA RELATÓRIOS**
- Filtros por período (mês/ano)
- Acesso rápido a:
  - Relatório Anual Completo
  - Gestão de Orçamento
  - Conciliação Bancária
- Área reservada para relatórios avançados futuros

---

## 🔧 Funcionalidades Técnicas

### **Rotas Novas**

```python
# RECEITAS
POST /financeiro/nova-receita
- Campos obrigatórios: tipo, valor, data_registro
- Status sempre "Confirmado"
- Tipos permitidos: Dízimo, Oferta, Doação

# DESPESAS
POST /financeiro/nova-despesa
- Campos obrigatórios: centro_custo (descrição), valor, data_registro
- Status: Pendente, Agendado ou Pago
- Suporta data_vencimento e fornecedor_id
```

### **Melhorias no Backend**

1. **Separação de lógica**: Receitas e Despesas têm rotas completamente independentes
2. **Validação específica**: Cada tipo tem suas próprias regras de negócio
3. **Geração automática de recibo**: Formato `REC-YYYY-NNNN`
4. **Upload seguro**: Comprovantes salvos em `static/uploads/comprovantes/`

---

## 📊 Dashboard Principal

### Cards de Resumo
- **Entradas**: Total de Dízimos + Ofertas
- **Saídas**: Total de Despesas
- **Saldo**: Entradas - Saídas
- **Período**: Mês/Ano selecionado

### Tabelas Separadas
- **Receitas**: Exibe apenas registros de tipo Dízimo, Oferta ou Doação
- **Despesas**: Exibe apenas registros de tipo Despesa
- Cada tabela mostra informações relevantes ao seu contexto

---

## 🎨 Interface do Usuário

### Modais de Cadastro Rápido

#### Modal de Receita (Verde)
- Ícone: 💰 Moeda
- Cor: Verde (#28a745)
- Foco: Captar doações e contribuições
- Campos simplificados para entrada rápida

#### Modal de Despesa (Vermelho)
- Ícone: 💳 Carteira
- Cor: Vermelho (#dc3545)
- Foco: Controle de pagamentos
- Campos completos para rastreabilidade

---

## 📋 Fluxo de Trabalho

### **Registrar uma Receita**
1. Acesse `/financeiro`
2. Clique na aba **"Receitas"**
3. Clique no botão **"Nova Receita"**
4. Preencha:
   - Tipo (Dízimo/Oferta/Doação)
   - Valor
   - Data
   - Membro (opcional)
   - Conta bancária
5. Envie comprovante (opcional)
6. **Registrar Receita**

### **Registrar uma Despesa**
1. Acesse `/financeiro`
2. Clique na aba **"Despesas"**
3. Clique no botão **"Nova Despesa"**
4. Preencha:
   - Descrição
   - Valor
   - Fornecedor
   - Vencimento
   - Status
5. Envie nota fiscal (opcional)
6. **Registrar Despesa**

### **Pagar uma Despesa**
1. Na aba Despesas, localize a despesa pendente
2. Clique no botão verde ✅
3. Confirme o pagamento
4. Status atualizado automaticamente para "Pago"

---

## 🔗 Integrações

### Contas a Pagar (Painel Completo)
- Acesse: `/financeiro/contas-pagar`
- Visualização por status:
  - ❌ Vencidas
  - ⏰ Vencendo Hoje
  - 📅 A Vencer
  - ✅ Pagas
- Filtros por fornecedor e período
- Totalizadores por categoria

### Fornecedores
- Acesse: `/financeiro/fornecedores`
- Cadastro completo de fornecedores
- Histórico de despesas por fornecedor
- Dados bancários e PIX

### Orçamento
- Acesse: `/financeiro/orcamento`
- Gestão de orçamento anual e mensal
- Alertas de limite (80%, 100%)
- Comparativo previsto vs. realizado

### Relatório Anual
- Acesse: `/financeiro/relatorio`
- Gráfico evolutivo mensal
- Tabela comparativa
- Análise de tendências
- Função de impressão

---

## 📊 Próximas Funcionalidades (Roadmap)

### Relatórios Avançados
- [ ] Dashboard com gráficos interativos (pizza, barras, linhas)
- [ ] Análise de tendências e projeções
- [ ] Comparativo entre períodos
- [ ] Ranking de categorias de despesas
- [ ] Gráfico de evolução patrimonial
- [ ] Exportação para Excel/PDF

### Recursos Adicionais
- [ ] Parcelamento de despesas
- [ ] Lançamentos recorrentes automáticos
- [ ] Alertas de vencimento (email/notificação)
- [ ] Conciliação bancária automática via OFX
- [ ] Aprovação de despesas (workflow)
- [ ] Centro de custo por departamento

---

## 🎓 Boas Práticas

### Registro de Receitas
- ✅ **SEMPRE** registre a conta bancária de destino
- ✅ Informe o membro doador quando possível (rastreabilidade)
- ✅ Anexe comprovante para valores acima de R$ 100
- ✅ Use observações para contexto adicional

### Registro de Despesas
- ✅ **SEMPRE** informe a data de vencimento
- ✅ Cadastre o fornecedor antes de lançar a despesa
- ✅ Use categorias consistentes (padronize)
- ✅ Anexe a nota fiscal ou comprovante
- ✅ Mantenha status atualizado (Pendente → Pago)

### Organização Financeira
- ✅ Faça conciliação bancária mensal
- ✅ Revise o orçamento a cada trimestre
- ✅ Gere relatório anual para prestação de contas
- ✅ Mantenha backup dos comprovantes

---

## 🆘 Troubleshooting

### "Nenhuma conta bancária disponível"
**Solução**: Cadastre pelo menos uma conta em `/financeiro/contas-bancarias`

### "Fornecedor não aparece na lista"
**Solução**: Verifique se o fornecedor está marcado como "Ativo" em `/financeiro/fornecedores`

### "Receita não alimenta a conta bancária"
**Solução**: Certifique-se de selecionar a conta bancária no formulário de receita

### "Como faço conciliação bancária?"
**Solução**: Acesse a conta em `/financeiro/contas-bancarias` e clique em "Conciliar"

---

## 📞 Suporte

Para dúvidas, problemas ou sugestões de melhorias no sistema financeiro, entre em contato com a equipe de TI da igreja.

**Versão**: 2.0 (Nov/2025)
**Última atualização**: 26/11/2025
