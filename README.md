# 🦠 DW COVID-19 — Projeto de Business Intelligence
**FAESA – Ciência da Computação | Business Intelligence 2026/1**

> Data Warehouse completo para análise epidemiológica de notificações de COVID-19 no Espírito Santo, construído com PostgreSQL, Python e Streamlit, seguindo a metodologia Kimball (Modelo Estrela).

---

## 📋 Índice

- [Visão Geral](#visão-geral)
- [Arquitetura](#arquitetura)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Pré-requisitos](#pré-requisitos)
- [Instalação e Configuração](#instalação-e-configuração)
- [Pipeline ETL — Passo a Passo](#pipeline-etl--passo-a-passo)
- [Modelo Estrela — Diagrama](#modelo-estrela--diagrama)
- [Tabelas do DW](#tabelas-do-dw)
- [Consultas Analíticas](#consultas-analíticas)
- [Dashboard (Streamlit)](#dashboard-streamlit)
- [Exercícios Implementados](#exercícios-implementados)
- [Decisões de Design](#decisões-de-design)

---

## Visão Geral

Este projeto implementa um **Data Warehouse (DW)** completo para análise de dados de notificações de COVID-19, cobrindo o pipeline de ponta a ponta:

```
CSV Bruto (MICRODADOS.csv)
        │
        ▼
  [Staging Area]           ← Carga rápida via COPY (5M linhas em minutos)
  stg.notificacao_raw
        │
        ▼
  [ETL / Transformação]    ← Limpeza, padronização, geração de surrogate keys
        │
        ▼
  [Data Warehouse]         ← Modelo Estrela (Kimball)
  dw.dim_* + dw.fato_*
        │
        ▼
  [Data Mart]              ← Materialized Views pré-agregadas
  mart.vw_casos_municipio_mes
        │
        ▼
  [Dashboard]              ← Streamlit (app_dw.py)
```

**Tecnologias utilizadas:**
| Camada | Tecnologia |
|---|---|
| Banco de dados | PostgreSQL 14+ |
| ETL Python | SQLAlchemy + psycopg2 |
| Análise exploratória | pandas + numpy |
| Dashboard | Streamlit |
| Orquestração | Python (`etl_pipeline.py`) |

---

## Arquitetura

O projeto segue os **3 schemas** do PostgreSQL:

| Schema | Finalidade |
|---|---|
| `stg` | **Staging Area** — dados brutos do CSV, sem transformação |
| `dw` | **Data Warehouse** — modelo estrela (dimensões + fato) |
| `mart` | **Data Mart** — views materializadas pré-agregadas para BI |

---

## Estrutura do Projeto

```
dataWarehause/
│
├── 01_setup_database.sql        # Criação do banco, schemas e roles
├── 02_staging.sql               # Tabela staging + carga via COPY do CSV
├── 03_dimensions.sql            # DDL de todas as dimensões (+ membro Desconhecido)
├── 04_fact.sql                  # DDL da tabela fato + índices OLAP
├── 05_populate_dim_tempo.sql    # Carga da DIM_TEMPO via generate_series
├── 06_etl_dimensoes.py          # ETL Python: popula dimensões (SCD2 localidade)
├── 07_populate_fact.sql         # INSERT...SELECT da fato com todos os JOINs
├── 08_validation.sql            # Testes de integridade + consultas analíticas Q1-Q5
│
├── etl_pipeline.py              # Orquestrador: executa os passos 02→07 em ordem
├── exercicio_01_eda.py          # Exercício 1: EDA com pandas (% de nulos por coluna)
├── exercicios.sql               # Exercícios 3, 4 e 7 (fato_exame, mart, stored proc)
│
├── streamlit_app_dw.py          # Dashboard Streamlit com métricas e gráficos (Q1–Q5)
├── app_csv.py                   # Dashboard Streamlit (versão CSV — para benchmark)
├── benchmark.py                 # Comparação de performance: CSV vs. DW
│
├── MICRODADOS.csv               # Fonte de dados bruta (não versionada pelo .gitignore)
└── README.md                    # Esta documentação
```

---

## Pré-requisitos

- **PostgreSQL** 14 ou superior (com locale `pt_BR.UTF-8` disponível)
- **Python** 3.10+
- Bibliotecas Python:

```bash
pip install sqlalchemy psycopg2-binary pandas numpy streamlit
```

- Arquivo `MICRODADOS.csv` na raiz do projeto (obtido no portal de dados abertos do ES)

---

## Instalação e Configuração

### 1. Criar o banco de dados

Execute manualmente via `psql` conectado ao banco padrão `postgres`:

```bash
psql -U postgres -f 01_setup_database.sql
```

> ⚠️ Este script cria o banco `dw_covid` com encoding UTF8 e locale `pt_BR.UTF-8`. Deve rodar **antes** do pipeline, pois ele muda o banco-alvo.

### 2. Ajustar as credenciais

Verifique se as configurações de conexão coincidem com o seu ambiente. Os seguintes arquivos usam a string de conexão:

- `etl_pipeline.py` → linha 31: `psycopg2.connect(...)`
- `06_etl_dimensoes.py` → linha 5: `create_engine(...)`
- `app_dw.py` → linha 11: `create_engine(...)`

**Padrão configurado:**
```
host=localhost  porta=5432  banco=dw_covid  usuário=postgres  senha=postgres
```

### 3. Ajustar o caminho do CSV

No arquivo `02_staging.sql`, linha 53, ajuste o caminho absoluto:

```sql
FROM 'C:/Users/SEU_USUARIO/caminho/para/MICRODADOS.csv'
```

### 4. Executar o pipeline completo

```bash
python etl_pipeline.py
```

O orquestrador executa os passos na ordem correta e registra logs em `etl_pipeline.log`.

---

## Pipeline ETL — Passo a Passo

| Passo | Script | Descrição |
|---|---|---|
| 1 | `01_setup_database.sql` | Criar banco e schemas *(manual)* |
| 2 | `02_staging.sql` | Criar tabela staging e carregar CSV via `COPY` |
| 3 | `03_dimensions.sql` | DDL das 7 dimensões + membros "Desconhecido" |
| 4 | `04_fact.sql` | DDL da tabela fato + índices OLAP |
| 5 | `05_populate_dim_tempo.sql` | Gerar todas as datas 2020–2026 com `generate_series` |
| 6 | `06_etl_dimensoes.py` | Popular dimensões com `DISTINCT` da staging |
| 7 | `07_populate_fact.sql` | `INSERT...SELECT` com JOINs para preencher a fato |
| 8 | `08_validation.sql` | Verificar integridade e rodar consultas OLAP |

> 💡 **Por que `COPY` e não `INSERT`?**  
> O comando `COPY` carrega milhões de linhas em minutos aproveitando o protocolo binário do PostgreSQL. Um `INSERT` linha a linha para 5M registros levaria horas. Essa é a **Regra nº 1 do ETL com volume**.

---

## Modelo Estrela — Diagrama

```
                         ┌─────────────────┐
                         │   DIM_TEMPO      │
                         │  (role-playing)  │
                         │ PK: sk_tempo     │
                         └────────┬────────┘
                    ┌─────────────┼─────────────┐
                    │ (6 papéis)  │             │
                    │notificacao  │cadastro      │...
                    │
┌──────────────┐    │         ┌──────────────────────────────┐    ┌──────────────────┐
│DIM_LOCALIDADE│────┤         │   FATO_NOTIFICACAO_COVID      │────│ DIM_CLASSIFICACAO│
│ sk_local     │    │         │                              │    │ sk_class         │
│ municipio    │    │─────────│ sk_data_notificacao (FK)     │    │ classificacao    │
│ bairro       │             │ sk_data_cadastro    (FK)     │    │ evolucao         │
│ uf           │             │ sk_data_diagnostico (FK)     │    │ criterio_conf.   │
│ regiao_es    │             │ sk_data_coleta      (FK)     │    │ status_notif.    │
│ macrorregiao │             │ sk_data_encerramento(FK)     │    └──────────────────┘
│ data_inicio  │             │ sk_data_obito       (FK)     │
│ data_fim     │             │                              │    ┌──────────────────┐
│ versao_atual │             │ sk_local            (FK)─────┘────│   DIM_SINTOMAS   │
└──────────────┘             │ sk_perfil           (FK)         │   (junk)         │
                             │ sk_class            (FK)         │ sk_sint          │
┌──────────────────┐         │ sk_sint             (FK)─────────│ febre, tosse...  │
│DIM_PERFIL_PACIENT│─────────│ sk_como             (FK)         └──────────────────┘
│ sk_perfil        │         │ sk_teste            (FK)
│ sexo             │         │                              │    ┌──────────────────┐
│ faixa_etaria     │         │ -- MEDIDAS --                │────│  DIM_COMORBIDADE │
│ raca_cor         │         │ qtd_notificacao              │    │   (junk)         │
│ escolaridade     │         │ flag_confirmado              │    │ sk_como          │
│ gestante         │         │ flag_obito_covid             │    │ com_pulmao...    │
│ profissional_s.  │         │ flag_internado               │    └──────────────────┘
│ morador_rua      │         │ flag_cura                   │
│ possui_defic.    │         │ idade_anos                  │    ┌──────────────────┐
└──────────────────┘         │ dias_notif_encerramento     │────│   DIM_TESTE      │
                             │ dias_notif_obito            │    │ sk_teste         │
                             └──────────────────────────────┘    │ tipo_teste_rap.  │
                                                                  │ resultado_pcr... │
                                                                  └──────────────────┘
```

---

## Tabelas do DW

### `dw.dim_tempo` — Dimensão de Tempo (Role-Playing)
A mesma tabela é usada 6 vezes na fato, representando papéis diferentes (data de notificação, cadastro, diagnóstico, coleta, encerramento e óbito).

| Coluna | Tipo | Descrição |
|---|---|---|
| `sk_tempo` | `INT PK` | Smart key no formato `YYYYMMDD` (ex.: `20211015`) |
| `data` | `DATE` | Data real |
| `dia`, `mes`, `ano`, `trimestre` | `SMALLINT` | Componentes da data |
| `nome_mes` | `VARCHAR(15)` | Nome por extenso (ex.: `Outubro`) |
| `dia_semana` | `VARCHAR(15)` | Dia da semana (ex.: `Sexta-feira`) |
| `ano_mes` | `CHAR(7)` | Formato `'2021-10'` para séries temporais |
| `eh_fim_de_semana` | `BOOLEAN` | `true` para sábado/domingo |
| `semana_epidemiologica` | `SMALLINT` | Semana ISO do ano |

> 💡 **Smart Key (Kimball):** A `sk_tempo = YYYYMMDD` permite ordenar datas apenas pela SK, sem JOIN, e é humanamente legível.

---

### `dw.dim_localidade` — Localidade (SCD Tipo 2)
Implementa **Slowly Changing Dimension Tipo 2** para rastrear mudanças históricas de atributos geográficos (ex.: mudança de região administrativa).

| Coluna | Tipo | Descrição |
|---|---|---|
| `sk_local` | `SERIAL PK` | Surrogate key gerada automaticamente |
| `municipio` | `VARCHAR(100)` | Nome do município |
| `bairro` | `VARCHAR(150)` | Nome do bairro |
| `uf` | `CHAR(2)` | Unidade federativa (padrão `'ES'`) |
| `regiao_es` | `VARCHAR(30)` | Região do ES |
| `macrorregiao` | `VARCHAR(30)` | Macrorregião |
| `data_inicio` | `DATE` | Início da validade do registro |
| `data_fim` | `DATE` | Fim da validade (`NULL` = versão atual) |
| `versao_atual` | `BOOLEAN` | `true` para a versão vigente |

---

### `dw.fato_notificacao_covid` — Tabela Fato
**Grão:** uma linha = uma notificação de COVID-19.

**Surrogate keys (FKs):** 6 de tempo + 6 descritivas = 12 FKs no total.

**Medidas:**
| Coluna | Tipo | Descrição |
|---|---|---|
| `qtd_notificacao` | `SMALLINT` | Sempre `1` (contagem de notificações) |
| `flag_confirmado` | `SMALLINT` | `1` se classificação = `'Confirmados'` |
| `flag_obito_covid` | `SMALLINT` | `1` se evolução = `'Óbito pelo COVID-19'` |
| `flag_internado` | `SMALLINT` | `1` se ficou internado = `'Sim'` |
| `flag_cura` | `SMALLINT` | `1` se evolução = `'Cura'` |
| `idade_anos` | `SMALLINT` | Idade na notificação (extraída do texto) |
| `dias_notif_encerramento` | `INT` | Diferença em dias entre notificação e encerramento |
| `dias_notif_obito` | `INT` | Diferença em dias entre notificação e óbito |

> 💡 **Flags 0/1:** Permitem `SUM(flag_confirmado)` = total de confirmados, sem GROUP BY em texto.

---

## Consultas Analíticas

As consultas Q1–Q5 estão em [`08_validation.sql`](./08_validation.sql):

| Query | Pergunta de negócio |
|---|---|
| **Q1** | Casos confirmados por município e mês (anos 2021/2022) |
| **Q2** | Taxa de letalidade (%) por faixa etária |
| **Q3** | Combinações de sintomas mais associadas à internação |
| **Q4** | Tempo médio (dias) entre notificação e encerramento por município |
| **Q5** | Impacto de comorbidades (cardio, diabetes, obesidade) na letalidade |

**Exemplo — Consulta Q2 (Letalidade por Faixa Etária):**
```sql
SELECT
    p.faixa_etaria,
    SUM(f.flag_confirmado) AS confirmados,
    SUM(f.flag_obito_covid) AS obitos,
    ROUND(100.0 * SUM(f.flag_obito_covid) / NULLIF(SUM(f.flag_confirmado), 0), 2) AS letalidade_pct
FROM dw.fato_notificacao_covid f
JOIN dw.dim_perfil_paciente p ON p.sk_perfil = f.sk_perfil
GROUP BY p.faixa_etaria
ORDER BY letalidade_pct DESC;
```

---

## Dashboard (Streamlit)

Execute com:
```bash
python -m streamlit run streamlit_app_dw.py
```

**Funcionalidades:**
- 🔍 Filtro por município (sidebar)
- 📊 KPIs: Total de Notificações, Casos Confirmados, Óbitos
- ⏱️ Tempo de resposta da query (benchmark do DW)
- 📈 Série temporal de notificações por mês
- 🏙️ Top 10 municípios por volume de notificações

**Para comparar com a versão CSV:**
```bash
python -m streamlit run app_csv.py
```

---

## Exercícios Implementados

### Exercício 1 — Análise Exploratória (EDA)
📄 [`exercicio_01_eda.py`](./exercicio_01_eda.py)

Gera relatório com o percentual de nulos por coluna do CSV usando `pandas`.
```bash
python exercicio_01_eda.py
```
**Conclusão esperada:** colunas de datas secundárias (RT-PCR, sorologia, óbito) terão alto índice de nulos — justificando o membro `Desconhecido (-1)` na `dim_tempo`.

---

### Exercício 2 — Snowflake vs. Estrela

**Proposta de modelo Snowflake para DIM_LOCALIDADE:**

Em vez de uma única tabela plana, o modelo Snowflake normalizaria a localidade em:

```
dim_municipio              dim_bairro               dim_regiao
──────────────             ──────────────           ──────────────
sk_municipio PK            sk_bairro PK             sk_regiao PK
nome_municipio             nome_bairro              nome_regiao
sk_regiao FK ──────────►   sk_municipio FK ──────►  macrorregiao
uf                                                  uf
```

**Comparativo Estrela × Floco de Neve:**

| Critério | Estrela (atual) | Floco de Neve |
|---|---|---|
| **Nº de JOINs por query** | 1 (direto na fato) | 2–3 (encadeados) |
| **Performance OLAP** | ✅ Melhor | ❌ Mais lento |
| **Redundância de dados** | Alta (municipio repetido) | Baixa (normalizado) |
| **Facilidade de manutenção** | ✅ Mais simples | ❌ Mais tabelas |
| **Consistência ao atualizar** | Precisa atualizar N linhas | Atualiza 1 linha (tabela pai) |
| **Ferramentas BI (Metabase, PBI)** | ✅ Suporte nativo excelente | Requer configuração extra |
| **Recomendação Kimball** | ✅ Preferida para DW | Apenas se cardinalidade > 1M |

> **Conclusão:** Para este dataset do ES, a **Estrela é superior** — o ganho de normalização é mínimo (municípios são ~78 no ES), mas o custo em JOINs extras prejudica todas as queries OLAP.

---

### Exercício 3 — Novo Fato: `fato_exame`
📄 [`exercicios.sql`](./exercicios.sql) — linhas 1–21

**Grão:** uma linha = um exame realizado.

Compartilha **conformed dimensions** com a fato principal:
- `dw.dim_tempo` (data de coleta e resultado)
- `dw.dim_localidade`
- `dw.dim_perfil_paciente`
- `dw.dim_teste` (dimensão específica deste processo)

---

### Exercício 4 — Data Mart com Materialized View
📄 [`exercicios.sql`](./exercicios.sql) — linhas 23–46

```sql
-- mart/schema criado automaticamente
CREATE MATERIALIZED VIEW mart.vw_casos_municipio_mes AS
SELECT municipio, ano, mes, nome_mes,
       SUM(flag_confirmado), SUM(flag_obito_covid), SUM(flag_internado)
FROM dw.fato_notificacao_covid f
JOIN dw.dim_localidade l ...
JOIN dw.dim_tempo t ...
GROUP BY municipio, ano, mes, nome_mes;

-- Índice único para refresh e acesso
CREATE UNIQUE INDEX idx_mv_mun_mes ON mart.vw_casos_municipio_mes (municipio, ano, mes);
```

Para avaliar o ganho de performance:
```sql
EXPLAIN ANALYZE SELECT * FROM mart.vw_casos_municipio_mes WHERE municipio = 'Vitória';
```

---

### Exercício 5 — Dashboard
📄 [`streamlit_app_dw.py`](./streamlit_app_dw.py)

Conectado ao banco `dw_covid` via SQLAlchemy. Implementa série temporal, filtro por município e KPIs principais. Veja seção [Dashboard](#dashboard-streamlit).

---

### Exercício 6 — SCD Tipo 2 na DIM_LOCALIDADE
Já implementado diretamente no [`03_dimensions.sql`](./03_dimensions.sql) e [`06_etl_dimensoes.py`](./06_etl_dimensoes.py).

**Esquema adicionado:**
```sql
data_inicio  DATE NOT NULL DEFAULT CURRENT_DATE,  -- início da vigência
data_fim     DATE,                                  -- NULL = versão atual
versao_atual BOOLEAN NOT NULL DEFAULT TRUE          -- flag da versão vigente
```

**Como funciona:** ao detectar uma mudança num atributo (ex.: `regiao_es`), o processo ETL:
1. Atualiza `data_fim = CURRENT_DATE - 1` e `versao_atual = FALSE` no registro antigo
2. Insere novo registro com `data_inicio = CURRENT_DATE` e `versao_atual = TRUE`

Assim, o histórico completo é preservado e queries históricas usam `versao_atual = TRUE` para a visão atual.

---

### Exercício 7 — Stored Procedure de Quality Assurance
📄 [`exercicios.sql`](./exercicios.sql) — linhas 52–84

```sql
CALL dw.prc_valida_dw();
```

**Validações executadas:**
| Teste | O que verifica |
|---|---|
| **A** | Membro `Desconhecido (-1)` existe em toda dimensão |
| **B** | Nenhuma FK na fato aponta para `NULL` (sem registros órfãos) |
| **C** | `SUM(qtd_notificacao)` da fato = `COUNT(*)` da staging |

---

## Decisões de Design

### 1. Membro "Desconhecido" (-1) em todas as dimensões
**Problema:** dados epidemiológicos têm alto índice de nulos (ex.: datas de exames, bairros).  
**Solução:** toda dimensão tem um registro `sk = -1` com rótulo `'Desconhecido'`. A fato usa `COALESCE(sk, -1)`, garantindo que nenhuma linha da staging seja descartada silenciosamente.

### 2. Smart Key de Tempo (YYYYMMDD)
**Justificativa Kimball:** `sk_tempo = 20211015` é um inteiro que:
- Ordena cronologicamente sem JOIN na dim_tempo
- É humanamente legível em queries de debug
- Ocupa apenas 4 bytes (vs. 8 bytes de BIGINT)

### 3. Flags 0/1 em vez de texto nas medidas
`SUM(flag_confirmado)` = total de confirmados — elimina a necessidade de `COUNT(CASE WHEN ...)`.

### 4. LEFT JOIN + COALESCE(-1) na carga da fato
Garante que **toda linha da staging vira exatamente uma linha da fato**, mesmo com combinações de dimensões não encontradas. Previne perda silenciosa de dados.

### 5. Padrão COALESCE(NULLIF(TRIM(·), ''), 'Desconhecido')
Padroniza strings vazias, com espaços e nulas em um único rótulo — pré-requisito para que `ON CONFLICT DO NOTHING` funcione corretamente nas dimensões.

### 6. `COPY` em vez de `INSERT` na staging
Para volumes de 5M+ linhas, `COPY` é ordens de magnitude mais rápido por usar o protocolo binário do PostgreSQL e desabilitar logging de WAL por padrão.

---

## Contato

Projeto acadêmico — FAESA, Ciência da Computação, 2026/1.
