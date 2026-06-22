-- ====================================================================
-- Exercício 7: Stored Procedure de Validação de Qualidade de Dados
-- ====================================================================
-- Valida três regras importantes de negócio antes ou depois do ETL.

CREATE OR REPLACE PROCEDURE dw.sp_validar_data_quality()
LANGUAGE plpgsql
AS $$
DECLARE
    v_count INT;
    v_total_staging BIGINT;
    v_total_fato BIGINT;
    dim_name TEXT;
    
    -- Array de dimensões para testar existência do membro desconhecido (-1)
    dim_tables TEXT[] := ARRAY['dim_tempo', 'dim_localidade', 'dim_paciente', 'dim_sintomas', 'dim_comorbidade', 'dim_classificacao', 'dim_criterio'];
BEGIN
    RAISE NOTICE 'Iniciando validação de Data Quality do DW COVID-19...';

    -- REGRA A: Valida a existência do Membro "Desconhecido" (-1) em TODAS as dimensões
    FOREACH dim_name IN ARRAY dim_tables LOOP
        EXECUTE format('SELECT COUNT(*) FROM dw.%I WHERE sk_%s = -1', dim_name, 
                       CASE 
                           WHEN dim_name = 'dim_tempo' THEN 'tempo'
                           WHEN dim_name = 'dim_localidade' THEN 'local'
                           ELSE REPLACE(dim_name, 'dim_', '')
                       END) INTO v_count;
        
        IF v_count = 0 THEN
            RAISE EXCEPTION 'FALHA DE QUALIDADE: Dimensão % não possui o membro Desconhecido (SK = -1)!', dim_name;
        END IF;
    END LOOP;
    RAISE NOTICE 'SUCESSO: Todas as dimensões contêm o membro Desconhecido (-1).';


    -- REGRA B: Nenhuma SK da Fato aponta para uma dimensão inexistente (Teste Órfão)
    -- Postgres já impede isso com Foreign Keys, mas se FKs estiverem desabilitadas por performance, este teste é vital:
    SELECT COUNT(*) INTO v_count
    FROM dw.fato_notificacao_covid f
    LEFT JOIN dw.dim_localidade d ON f.sk_local = d.sk_local
    WHERE d.sk_local IS NULL;
    
    IF v_count > 0 THEN
        RAISE EXCEPTION 'FALHA DE QUALIDADE: Fato possui % registros com sk_local órfãos!', v_count;
    END IF;
    RAISE NOTICE 'SUCESSO: Teste de chaves órfãs passou sem erros.';


    -- REGRA C: A soma de qtd_notificacao na fato bate com COUNT(*) da staging?
    -- Conta na Staging
    SELECT COUNT(*) INTO v_total_staging FROM stg.notificacao_raw;
    
    -- Soma na Fato
    SELECT COALESCE(SUM(qtd_notificacao), 0) INTO v_total_fato FROM dw.fato_notificacao_covid;
    
    IF v_total_staging != v_total_fato THEN
        RAISE EXCEPTION 'FALHA DE QUALIDADE: Volume difere! Staging tem % registros, Fato tem % notificações contabilizadas.', v_total_staging, v_total_fato;
    END IF;
    RAISE NOTICE 'SUCESSO: Totais da Staging e Fato batem perfeitamente (%).', v_total_fato;

    RAISE NOTICE '---------------------------------------------------------';
    RAISE NOTICE 'TODOS OS TESTES DE QUALIDADE FORAM APROVADOS!';
END;
$$;

-- Comando para executar a procedure de teste:
-- CALL dw.sp_validar_data_quality();
