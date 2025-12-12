# 📁 Documentação Completa dos Arquivos CSS
## Sistema de Gestão de Igreja MEVAM

---

## 📊 Visão Geral

| Arquivo | Tamanho | Descrição |
|---------|---------|-----------|
| `style.css` | 28.5 KB | Estilos globais do sistema |
| `print.css` | 65.0 KB | Estilos para impressão |
| `pages/auth.css` | 1.2 KB | Página de perfil |
| `pages/configuracoes.css` | 0.5 KB | Configurações do sistema |
| `pages/eventos.css` | 4.8 KB | Módulo de eventos |
| `pages/financeiro.css` | 17.2 KB | Módulo financeiro |
| `pages/membros.css` | 10.1 KB | Módulo de membros |
| `pages/public.css` | 9.1 KB | Páginas públicas |
| `pages/relatorios.css` | 5.2 KB | Relatórios |
| `pages/usuarios.css` | 3.7 KB | Gestão de usuários |

---

## 🎨 STYLE.CSS (Global)

**Arquivo:** `static/css/style.css`  
**Carregado em:** TODAS as páginas (via `base.html`)

### O que contém:

| Componente | Classes Principais | O que faz |
|------------|---------------------|-----------|
| **Variáveis CSS** | `:root { ... }` | Define cores, sombras, tamanhos padrão |
| **Layout Base** | `.wrapper`, `.main-content` | Estrutura geral da página |
| **Sidebar** | `.sidebar`, `.sidebar-menu`, `.nav-link` | Menu lateral esquerdo |
| **Header** | `.top-header`, `.header-title` | Barra superior |
| **Cards** | `.card`, `.stat-card`, `.card-header` | Cartões de conteúdo |
| **Tabelas** | `.table`, `.table-striped`, `.table-hover` | Tabelas de dados |
| **Formulários** | `.form-control`, `.form-label`, `.form-select` | Campos de entrada |
| **Botões** | `.btn`, `.btn-primary`, `.btn-outline-*` | Botões de ação |
| **Badges** | `.badge`, `.status-badge` | Etiquetas coloridas |
| **Modais** | `.modal`, `.modal-dialog`, `.modal-content` | Janelas popup |
| **Paginação** | `.pagination`, `.page-link` | Navegação de páginas |
| **Alertas** | `.alert`, `.alert-success`, `.alert-danger` | Mensagens de feedback |
| **Responsivo** | `@media (max-width: *)` | Adaptação mobile/tablet |

### Quando alterar:
- ✏️ Mudar cores do sistema → edite `:root { ... }`
- ✏️ Modificar sidebar → edite `.sidebar*`
- ✏️ Estilo de cards genérico → edite `.card`
- ✏️ Estilo de tabelas → edite `.table*`
- ✏️ Botões globais → edite `.btn*`

---

## 🖨️ PRINT.CSS (Impressão)

**Arquivo:** `static/css/print.css`  
**Carregado em:** `base.html` com `media="print"`

### O que contém:

| Componente | Classes Principais | O que faz |
|------------|---------------------|-----------|
| **Reset Impressão** | `@media print` | Remove sidebar, header, botões |
| **Recibos** | `.recibo-container`, `.recibo-header` | Layout de recibos |
| **Fichas** | `.ficha-membro`, `.ficha-completa` | Fichas de cadastro |
| **Listas** | `.lista-impressao` | Listas de membros/eventos |
| **Relatórios** | `.relatorio-print` | Relatórios financeiros |
| **Carteirinha** | `.carteirinha`, `.carteirinha-front`, `.carteirinha-back` | Cartão de membro |

### Quando alterar:
- 🖨️ Ajustar layout de recibos → edite `.recibo-*`
- 🖨️ Modificar ficha de membro → edite `.ficha-*`
- 🖨️ Carteirinha de membro → edite `.carteirinha*`

---

## 👥 PAGES/MEMBROS.CSS

**Arquivo:** `static/css/pages/membros.css`  
**Carregado em:** `/membros/*`

### O que contém:

| Componente | Classes Principais | O que faz |
|------------|---------------------|-----------|
| **Avatares** | `.member-avatar`, `.member-avatar-sm` | Foto/iniciais do membro |
| **Lista de Membros** | `.member-info`, `.member-actions` | Estilo da tabela |
| **Formulário** | `.photo-container`, `.file-input-wrapper` | Upload de foto |
| **Filtros** | `.filter-section`, `.filter-badges` | Filtros de busca |
| **Status** | `.status-active`, `.status-inactive` | Indicadores de status |

### Quando alterar:
- ✏️ Cor/tamanho do avatar → edite `.member-avatar`
- ✏️ Layout da lista → edite `.member-info`, `.member-actions`
- ✏️ Upload de foto → edite `.photo-container`

---

## 📅 PAGES/EVENTOS.CSS

**Arquivo:** `static/css/pages/eventos.css`  
**Carregado em:** `/eventos/*`

### O que contém:

| Componente | Classes Principais | O que faz |
|------------|---------------------|-----------|
| **Cards de Estatística** | `.stat-card`, `.stat-icon` | Total de eventos, inscritos |
| **Lista de Eventos** | `.event-card`, `.event-info` | Cards de cada evento |
| **Badges** | `.badge.bg-success/warning/danger` | Status do evento |
| **Placeholder** | `.event-date-placeholder` | Ícone quando sem imagem |
| **Ações** | `.btn-group` | Botões de editar/excluir |

### Quando alterar:
- ✏️ Cards de estatísticas → edite `.stat-card`, `.stat-icon`
- ✏️ Cores dos ícones → edite `.stat-icon.bg-*`
- ✏️ Lista de eventos → edite `.event-*`

---

## 💰 PAGES/FINANCEIRO.CSS

**Arquivo:** `static/css/pages/financeiro.css`  
**Carregado em:** `/financeiro/*`

### O que contém:

| Componente | Classes Principais | O que faz |
|------------|---------------------|-----------|
| **Dashboard** | `.finance-summary`, `.summary-card` | Resumo financeiro |
| **Gráficos** | `.chart-container` | Container de Chart.js |
| **Orçamento** | `.budget-card`, `.budget-progress` | Cards de orçamento |
| **Relatórios** | `.report-table`, `.report-filters` | Tabelas de relatório |
| **Recibos** | `.recibo-*` | Preview de recibos |
| **Formulários** | `.lancamento-form` | Form de lançamentos |
| **Status** | `.status-pago`, `.status-pendente` | Cores de status |

### Quando alterar:
- ✏️ Cards de resumo → edite `.summary-card`
- ✏️ Cores de status → edite `.status-*`
- ✏️ Progresso de orçamento → edite `.budget-progress`
- ✏️ Gráficos → edite `.chart-container`

---

## 📊 PAGES/RELATORIOS.CSS

**Arquivo:** `static/css/pages/relatorios.css`  
**Carregado em:** `/relatorios/*`

### O que contém:

| Componente | Classes Principais | O que faz |
|------------|---------------------|-----------|
| **Filtros** | `.filter-form`, `.date-range` | Formulário de filtros |
| **Tabelas** | `.report-table`, `.data-row` | Tabelas de dados |
| **Totalizadores** | `.total-row`, `.subtotal` | Linhas de soma |
| **Exportação** | `.export-buttons` | Botões PDF/Excel |

### Quando alterar:
- ✏️ Área de filtros → edite `.filter-*`
- ✏️ Estilo das tabelas → edite `.report-table`
- ✏️ Linhas de total → edite `.total-row`

---

## 👤 PAGES/USUARIOS.CSS

**Arquivo:** `static/css/pages/usuarios.css`  
**Carregado em:** `/usuarios/*`

### O que contém:

| Componente | Classes Principais | O que faz |
|------------|---------------------|-----------|
| **Lista** | `.user-list`, `.user-card` | Lista de usuários |
| **Avatar** | `.user-avatar` | Foto do usuário |
| **Permissões** | `.permission-badge` | Badges de perfil |
| **Formulários** | `.user-form`, `.password-field` | Cadastro/edição |
| **Ações** | `.user-actions` | Botões de ação |

### Quando alterar:
- ✏️ Cards de usuário → edite `.user-card`
- ✏️ Badges de permissão → edite `.permission-badge`
- ✏️ Formulário de senha → edite `.password-field`

---

## 🔐 PAGES/AUTH.CSS

**Arquivo:** `static/css/pages/auth.css`  
**Carregado em:** `/perfil`

### O que contém:

| Componente | Classes Principais | O que faz |
|------------|---------------------|-----------|
| **Container** | `.profile-container` | Layout da página |
| **Avatar** | `.profile-avatar`, `.avatar-edit` | Foto com edição |
| **Informações** | `.profile-info` | Dados do usuário |
| **Formulário** | `.profile-form` | Edição de dados |

### Quando alterar:
- ✏️ Layout do perfil → edite `.profile-*`
- ✏️ Avatar → edite `.profile-avatar`

---

## ⚙️ PAGES/CONFIGURACOES.CSS

**Arquivo:** `static/css/pages/configuracoes.css`  
**Carregado em:** `/configuracoes`

### O que contém:

| Componente | Classes Principais | O que faz |
|------------|---------------------|-----------|
| **Seções** | `.config-section` | Grupos de config |
| **Formulário** | `.config-form` | Campos de config |
| **Logo** | `.logo-preview` | Preview do logo |

### Quando alterar:
- ✏️ Layout de configurações → edite `.config-*`

---

## 🌐 PAGES/PUBLIC.CSS

**Arquivo:** `static/css/pages/public.css`  
**Carregado em:** Páginas públicas (sem login)

### O que contém:

| Componente | Classes Principais | O que faz |
|------------|---------------------|-----------|
| **Background** | `body { background: gradient }` | Fundo degradê |
| **Container** | `.public-container` | Centralização |
| **Cards** | `.inscription-card`, `.confirmation-card` | Formulários públicos |
| **Header** | `.public-header`, `.logo` | Cabeçalho com logo |
| **Formulários** | `.inscription-form` | Campos de inscrição |
| **Sucesso** | `.success-message`, `.success-icon` | Confirmação |

### Quando alterar:
- ✏️ Fundo das páginas públicas → edite `body`
- ✏️ Cards de inscrição → edite `.inscription-*`
- ✏️ Mensagem de sucesso → edite `.success-*`

---

## 📝 Como Adicionar Novos Estilos

### 1. Estilo GLOBAL (todas as páginas):
Adicione em `style.css`

### 2. Estilo de MÓDULO específico:
Adicione em `pages/MODULO.css`

### 3. Estilo de IMPRESSÃO:
Adicione em `print.css` dentro de `@media print { }`

### 4. Novo módulo:
```bash
# Criar novo arquivo
static/css/pages/novo_modulo.css

# No template do módulo:
{% block extra_css %}
<link rel="stylesheet" href="{{ url_for('static', filename='css/pages/novo_modulo.css') }}">
{% endblock %}
```

---

## 🎨 Paleta de Cores Oficial

```css
/* Cores Principais */
--primary:   #0d6efd;  /* Azul - botões, links */
--success:   #198754;  /* Verde - confirmado, pago */
--warning:   #ffc107;  /* Amarelo - pendente, atenção */
--danger:    #dc3545;  /* Vermelho - cancelado, erro */
--info:      #0dcaf0;  /* Ciano - informação */
--dark:      #212529;  /* Escuro - sidebar, textos */
--secondary: #6c757d;  /* Cinza - textos secundários */

/* Fundos */
--page-bg:   #f4f6f9;  /* Fundo cinza claro */
--card-bg:   #ffffff;  /* Fundo branco dos cards */
--sidebar-bg: #212529; /* Fundo escuro sidebar */
```

---

*Documentação criada em: 04/12/2025*
