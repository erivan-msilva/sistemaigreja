# Migração de Endereços - Normalização do Banco de Dados

## 📋 Visão Geral

Esta migração move os dados de endereço da tabela `membros` para uma nova tabela `enderecos`, seguindo as melhores práticas de normalização de banco de dados (3NF).

### 🎯 Objetivos

- ✅ Separar dados de endereço em tabela própria
- ✅ Melhorar organização e manutenibilidade do banco de dados
- ✅ Facilitar consultas e filtros por campos de endereço
- ✅ Preparar para futuras funcionalidades (histórico de endereços, validação, geocoding)

### 📊 Estrutura Antiga vs Nova

**ANTES (Tabela membros):**
```sql
CREATE TABLE membros (
    id INT PRIMARY KEY,
    nome_completo VARCHAR(150),
    -- ... outros campos ...
    endereco VARCHAR(255),  -- Endereço misturado em um campo
    cidade VARCHAR(100),
    uf VARCHAR(2),
    cep VARCHAR(10)
);
```

**DEPOIS (Tabela enderecos):**
```sql
CREATE TABLE enderecos (
    id INT PRIMARY KEY AUTO_INCREMENT,
    membro_id INT UNIQUE,
    cep VARCHAR(9),
    logradouro VARCHAR(255),
    numero VARCHAR(10),
    complemento VARCHAR(100),
    bairro VARCHAR(100),
    cidade VARCHAR(100),
    uf VARCHAR(2),
    created_at DATETIME,
    updated_at DATETIME,
    FOREIGN KEY (membro_id) REFERENCES membros(id) ON DELETE CASCADE,
    INDEX idx_cep (cep),
    INDEX idx_cidade (cidade),
    INDEX idx_uf (uf)
);
```

## 🚀 Como Executar a Migração

### Passo 1: Fazer Backup do Banco de Dados

**MUITO IMPORTANTE:** Sempre faça backup antes de executar migrações!

```powershell
# Backup via mysqldump (ajuste usuário e senha)
mysqldump -u root -p gestaomevam_db > backup_antes_migracao_$(Get-Date -Format 'yyyyMMdd_HHmmss').sql

# Ou use o phpMyAdmin/MySQL Workbench para exportar
```

### Passo 2: Executar o Script de Migração

```powershell
# Ativar ambiente virtual (se usar)
.\venv\Scripts\Activate.ps1

# Executar migração
python scripts/migrar_enderecos.py
```

### Passo 3: Verificar a Migração

O script irá:

1. ✅ Criar a tabela `enderecos`
2. ✅ Migrar todos os dados existentes
3. ✅ Mostrar estatísticas da migração
4. ✅ Exibir exemplos de endereços migrados
5. ❓ Perguntar se deseja remover campos antigos

**Exemplo de saída:**
```
============================================================
CRIAÇÃO DA TABELA DE ENDEREÇOS
============================================================
✅ Tabela 'enderecos' criada com sucesso!

============================================================
MIGRAÇÃO DE DADOS DE ENDEREÇOS
============================================================

📊 Total de membros: 150

✅ Migração concluída com sucesso!
   📦 Endereços migrados: 142
   ⚠️  Membros sem endereço: 8
   ℹ️  Endereços já existentes: 0

============================================================
VERIFICAÇÃO DA MIGRAÇÃO
============================================================

📊 Total de membros: 150
📊 Total de endereços: 142

📋 Exemplos de endereços migrados:
------------------------------------------------------------

👤 João Silva
   📍 Rua das Flores, 123, Centro, São Paulo - SP, CEP: 01234-567

👤 Maria Santos
   📍 Av. Paulista, 1000, Bela Vista, São Paulo - SP, CEP: 01310-100
```

### Passo 4: Atualizar Código da Aplicação

Após a migração bem-sucedida, o código já está preparado para usar a nova estrutura:

#### ✅ Já Atualizado:

- `models.py` - Comentários nos campos antigos
- `models_endereco.py` - Modelo completo da tabela enderecos
- `templates/membros/formulario.html` - Formulário com CEP primeiro e auto-fill
- `scripts/migrar_enderecos.py` - Script de migração completo

#### 🔄 Próximas Atualizações Necessárias:

1. **routes/membros.py** - Atualizar rotas para salvar endereço separado
2. **templates/membros/visualizar.html** - Exibir endereço da tabela separada
3. **templates/membros/index.html** - Listar usando novo relacionamento

### Passo 5: Remover Campos Antigos (Opcional)

**⚠️ ATENÇÃO: Esta operação é IRREVERSÍVEL!**

Após confirmar que tudo está funcionando com a nova estrutura:

```powershell
# Remover campos antigos da tabela membros
python scripts/migrar_enderecos.py --remover-campos
```

Ou executar SQL manualmente:
```sql
ALTER TABLE membros DROP COLUMN endereco;
ALTER TABLE membros DROP COLUMN cidade;
ALTER TABLE membros DROP COLUMN uf;
ALTER TABLE membros DROP COLUMN cep;
```

## 📝 Mudanças no Código

### Acessar Endereço do Membro

**ANTES:**
```python
# Acesso direto aos campos
membro = Membro.query.get(1)
print(membro.endereco)
print(membro.cidade)
print(membro.uf)
```

**DEPOIS:**
```python
# Via relacionamento
membro = Membro.query.get(1)
if membro.endereco_obj:
    print(membro.endereco_obj.logradouro)
    print(membro.endereco_obj.cidade)
    print(membro.endereco_obj.uf)
    print(membro.endereco_obj.endereco_completo())

# Ou usar o método helper (funciona durante e após migração)
print(membro.get_endereco_completo())
```

### Criar/Atualizar Membro com Endereço

**ANTES:**
```python
novo_membro = Membro(
    nome_completo="João Silva",
    endereco="Rua das Flores, 123",
    cidade="São Paulo",
    uf="SP",
    cep="01234-567"
)
db.session.add(novo_membro)
db.session.commit()
```

**DEPOIS:**
```python
# Criar membro
novo_membro = Membro(nome_completo="João Silva")
db.session.add(novo_membro)
db.session.flush()  # Gera o ID do membro

# Criar endereço
novo_endereco = Endereco(
    membro_id=novo_membro.id,
    cep="01234-567",
    logradouro="Rua das Flores",
    numero="123",
    bairro="Centro",
    cidade="São Paulo",
    uf="SP"
)
db.session.add(novo_endereco)
db.session.commit()
```

### Filtrar Membros por Endereço

**ANTES:**
```python
# Filtro simples
membros = Membro.query.filter(Membro.cidade == "São Paulo").all()
```

**DEPOIS:**
```python
# Join com tabela de endereços
from models_endereco import Endereco

membros = Membro.query.join(Endereco).filter(
    Endereco.cidade == "São Paulo"
).all()

# Ou filtrar membros sem endereço
membros_sem_endereco = Membro.query.filter(
    ~Membro.id.in_(db.session.query(Endereco.membro_id))
).all()
```

## 🔧 Solução de Problemas

### Erro: "Table 'enderecos' already exists"

A tabela já foi criada. Você pode:
- Pular a criação e ir direto para migração de dados
- Ou dropar a tabela e começar de novo (⚠️ perderá dados!)

```sql
-- Ver se a tabela existe
SHOW TABLES LIKE 'enderecos';

-- Dropar se necessário (CUIDADO!)
DROP TABLE IF EXISTS enderecos;
```

### Erro: "Duplicate entry for key 'membro_id'"

Alguns endereços já foram migrados. O script ignora duplicatas automaticamente.

### Membros sem Endereço Após Migração

Normal! Membros que não tinham endereço cadastrado não terão registro na tabela `enderecos`. Você pode:

```python
# Listar membros sem endereço
membros_sem_endereco = Membro.query.filter(
    ~Membro.id.in_(db.session.query(Endereco.membro_id))
).all()

for membro in membros_sem_endereco:
    print(f"Membro sem endereço: {membro.nome_completo}")
```

### Rollback da Migração

Se algo der errado e você precisar reverter:

```powershell
# 1. Restaurar backup do banco
mysql -u root -p gestaomevam_db < backup_antes_migracao_20240101_120000.sql

# 2. Dropar tabela de endereços
mysql -u root -p -e "USE gestaomevam_db; DROP TABLE IF EXISTS enderecos;"

# 3. Reverter código (git)
git checkout -- models.py models_endereco.py
```

## 📈 Benefícios da Normalização

### Antes da Migração:
- ❌ Endereço misturado em um campo de texto
- ❌ Difícil filtrar por bairro, rua, etc.
- ❌ Dados duplicados e inconsistentes
- ❌ Impossível fazer validação adequada

### Depois da Migração:
- ✅ Cada componente do endereço em campo próprio
- ✅ Fácil filtrar e buscar por qualquer parte do endereço
- ✅ Dados organizados e consistentes
- ✅ Validação de CEP via API ViaCEP
- ✅ Pronto para geocoding e mapas no futuro
- ✅ Melhor performance em consultas

## 🎯 Próximos Passos

1. ✅ Executar migração
2. ✅ Verificar dados migrados
3. 🔄 Atualizar rotas de membros
4. 🔄 Atualizar templates de visualização
5. 🔄 Testar criação/edição de membros
6. 🔄 Testar busca e filtros
7. ✅ Remover campos antigos (quando tudo estiver funcionando)

## 📞 Suporte

Se encontrar problemas durante a migração:

1. **Não entre em pânico!** - Você fez backup, certo? 😅
2. Verifique os logs do script de migração
3. Consulte a seção "Solução de Problemas" acima
4. Restaure o backup se necessário

---

**Data da Migração:** _A ser preenchida quando executar_  
**Responsável:** _Seu nome_  
**Status:** ⏳ Pendente / ✅ Concluída / ❌ Revertida
