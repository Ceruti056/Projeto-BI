# Exercício 6: Implementação de Slowly Changing Dimension (SCD) Tipo 2

## Cenário
Se o arquivo CSV passasse a trazer a coluna `PopulacaoMunicipio` e quiséssemos acompanhar o crescimento da população com o tempo sem perder o histórico do passado, precisaríamos transformar a `DIM_LOCALIDADE` para um SCD Tipo 2.

## O Que é SCD Tipo 2?
É a técnica de manter versões históricas completas de uma linha em uma dimensão. Em vez de atualizar um campo (que seria Tipo 1), nós "encerramos" a vigência do registro atual e criamos uma "nova" linha para refletir a mudança. A Fato sempre aponta para o `sk_local` da versão que era vigente na data do acontecimento.

## Novo Esquema da `DIM_LOCALIDADE`

A tabela ganharia os seguintes atributos de versionamento:
- `data_inicio_vigencia` (DATE): Quando esta versão dos dados passou a ser válida.
- `data_fim_vigencia` (DATE): Quando esta versão deixou de ser válida (Geralmente `9999-12-31` se for a atual).
- `flag_atual` (BOOLEAN ou 1/0): Indica rapidamente qual é a versão ativa mais recente.

```sql
CREATE TABLE dw.dim_localidade_scd2 (
    sk_local SERIAL PRIMARY KEY,        -- Surrogate Key Única
    id_municipio_ibge VARCHAR(20),      -- Natural Key (Chave do negócio)
    municipio VARCHAR(150),
    populacao_municipio INT,            -- O atributo que pode mudar
    
    -- Colunas SCD2
    data_inicio_vigencia DATE NOT NULL, 
    data_fim_vigencia DATE NOT NULL,    
    flag_atual BOOLEAN NOT NULL DEFAULT TRUE
);
```

## Como o ETL processa isso?

1. O ETL lê o CSV. Ele identifica que o município `VITORIA` agora tem população `370000`, mas no DW ele está registrado como `360000`.
2. **Passo de Encerramento (UPDATE):**
   ```sql
   UPDATE dw.dim_localidade_scd2 
   SET data_fim_vigencia = CURRENT_DATE - 1, flag_atual = FALSE
   WHERE municipio = 'VITORIA' AND flag_atual = TRUE;
   ```
3. **Passo de Inserção da Nova Versão (INSERT):**
   ```sql
   INSERT INTO dw.dim_localidade_scd2 (id_municipio_ibge, municipio, populacao_municipio, data_inicio_vigencia, data_fim_vigencia, flag_atual)
   VALUES ('3205309', 'VITORIA', 370000, CURRENT_DATE, '9999-12-31', TRUE);
   ```
4. **Carga da Fato:**
   O processo que popula a Fato deve buscar a chave correta baseada na data da notificação:
   ```sql
   SELECT sk_local 
   FROM dw.dim_localidade_scd2
   WHERE municipio = 'VITORIA'
     AND data_notificacao BETWEEN data_inicio_vigencia AND data_fim_vigencia;
   ```

Dessa forma, ocorrências de COVID de 2021 ficarão ligadas ao ID com a população antiga, e ocorrências de 2026 ficarão ligadas ao ID com a população nova. O DW preserva a verdade histórica com perfeição.
