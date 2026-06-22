# Exercício 2: Modelagem Alternativa (Estrela vs Snowflake)

## Proposta: Modelo Snowflake para DIM_LOCALIDADE

No modelo Snowflake (Floco de Neve), as dimensões são normalizadas em múltiplas tabelas para reduzir a redundância de dados.
Se fôssemos aplicar isso à `DIM_LOCALIDADE`, dividiríamos as informações geográficas da seguinte forma:

1. **`DIM_ESTADO`**: `sk_estado`, `uf`, `estado`
2. **`DIM_REGIAO_SAUDE`**: `sk_regiao`, `nome_regiao`, `sk_estado` (FK)
3. **`DIM_MACRORREGIAO`**: `sk_macrorregiao`, `nome_macrorregiao`, `sk_estado` (FK)
4. **`DIM_LOCALIDADE` (Município)**: `sk_local`, `municipio`, `bairro`, `sk_regiao` (FK), `sk_macrorregiao` (FK)

Dessa forma, o município não repetiria o nome do Estado e da Macrorregião em todas as linhas.

## Comparativo de Performance e Manutenção

| Critério | Modelo Estrela (Desnormalizado) | Modelo Snowflake (Normalizado) |
| :--- | :--- | :--- |
| **Performance de Leitura (Queries)** | **ALTA**. Menos JOINs (Geralmente 1 JOIN da Fato para a Dimensão). Muito mais rápido para BI. | **BAIXA/MÉDIA**. Exige múltiplos JOINs (Fato -> Localidade -> Macrorregiao -> Estado) reduzindo a velocidade das consultas analíticas. |
| **Performance de Escrita (Carga)** | **RÁPIDA**. Inserções massivas não precisam verificar e atualizar chaves estrangeiras em múltiplas camadas. | **LENTA**. O pipeline de ETL se torna complexo. É necessário carregar Estado, pegar o ID, carregar Macrorregião com o ID, etc. |
| **Armazenamento (Espaço em Disco)** | **ALTO**. Há repetição de strings (ex: 'Espírito Santo' repetido milhares de vezes para cada bairro/município). | **BAIXO**. Não há redundância de dados. As strings são salvas apenas uma vez e referenciadas por IDs inteiros. |
| **Complexidade de Manutenção (ETL)** | **MÉDIA**. Atualizações podem exigir alteração em várias linhas se um estado mudar de nome, mas a carga inicial é simples. | **ALTA**. Se um município mudar de região, a integridade referencial exige muito cuidado e lida com Foreign Keys em cascata. |
| **Usabilidade para o Usuário Final** | **SIMPLES**. O analista arrasta colunas de uma única tabela (`dim_localidade`) no Power BI/Streamlit. | **COMPLEXO**. O analista de BI precisa navegar e entender o relacionamento hierárquico entre 4 tabelas diferentes de localidade. |

## Conclusão
Para um Data Warehouse moderno onde o espaço em disco é barato, mas a performance de leitura (queries) e a simplicidade de uso são cruciais, o **Modelo Estrela** quase sempre vence. O ganho de espaço do Snowflake não compensa o custo computacional dos JOINs adicionais.
