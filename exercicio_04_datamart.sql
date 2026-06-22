-- ====================================================================
-- Exercício 4: Data Mart e Materialized View
-- ====================================================================

CREATE SCHEMA IF NOT EXISTS mart;

-- Criação da Materialized View pré-agregando os dados
CREATE MATERIALIZED VIEW IF NOT EXISTS mart.vw_casos_municipio_mes AS
SELECT 
    l.municipio,
    t.ano_mes,
    SUM(f.flag_confirmado) as total_confirmados,
    SUM(f.flag_obito_covid) as total_obitos,
    SUM(f.flag_internacao) as total_internacoes
FROM dw.fato_notificacao_covid f
JOIN dw.dim_localidade l ON f.sk_local = l.sk_local
JOIN dw.dim_tempo t ON f.sk_data_notificacao = t.sk_tempo
GROUP BY l.municipio, t.ano_mes
WITH DATA;

-- Índice para a view materializada acelerar filtros por município
CREATE INDEX IF NOT EXISTS idx_mart_municipio ON mart.vw_casos_municipio_mes(municipio);
CREATE INDEX IF NOT EXISTS idx_mart_ano_mes ON mart.vw_casos_municipio_mes(ano_mes);

-- ====================================================================
-- Avaliação de Performance (EXPLAIN ANALYZE)
-- ====================================================================

-- 1. Query direta no DW (Precisa fazer JOIN e GROUP BY na hora)
EXPLAIN ANALYZE
SELECT 
    l.municipio,
    t.ano_mes,
    SUM(f.flag_confirmado) as total_confirmados,
    SUM(f.flag_obito_covid) as total_obitos
FROM dw.fato_notificacao_covid f
JOIN dw.dim_localidade l ON f.sk_local = l.sk_local
JOIN dw.dim_tempo t ON f.sk_data_notificacao = t.sk_tempo
WHERE l.municipio = 'VITORIA' AND t.ano_mes = '2021-01'
GROUP BY l.municipio, t.ano_mes;

-- 2. Query usando o Data Mart (View Materializada)
EXPLAIN ANALYZE
SELECT 
    municipio,
    ano_mes,
    total_confirmados,
    total_obitos
FROM mart.vw_casos_municipio_mes
WHERE municipio = 'VITORIA' AND ano_mes = '2021-01';

-- CONCLUSÃO DO EXPLAIN ANALYZE:
-- A query 1 varre índices nas dimensões e na fato, faz hash join e group by em tempo de execução. Em 5M linhas, custará bastante processamento.
-- A query 2 utiliza Index Scan no `idx_mart_municipio` buscando a resposta que já está pré-agregada. 
-- O tempo de execução (Execution Time) na Query 2 será ordens de grandeza menor (milissegundos vs segundos), poupando I/O.
