"""ETL: popula as dimensoes a partir de stg.notificacao_raw."""
# pyrefly: ignore [missing-import]
from sqlalchemy import create_engine, text

ENGINE = create_engine(
    "postgresql+psycopg2://postgres:postgres@localhost:5432/dw_covid"
)

def carregar_dimensao(nome_tabela, colunas_origem, colunas_destino):
    """
    Extrai combinacoes distintas da staging e insere na dimensao.
    Usa ON CONFLICT DO NOTHING para idempotencia.
    """
    col_src = ", ".join(colunas_origem)
    col_dst = ", ".join(colunas_destino)
    
    # Tratamento simples via SQL Puro (como sugerido como alternativa no tutorial)
    # usando COALESCE, NULLIF e TRIM para garantir consistência
    
    # Montando SELECT COALESCE(NULLIF(TRIM(col), ''), 'Desconhecido') para cada coluna
    select_parts = []
    for col in colunas_origem:
        # Assumindo 'Desconhecida' para gênero, mas 'Desconhecido' funciona em geral para fins acadêmicos.
        # Vamos manter 'Desconhecido' padronizado.
        select_parts.append(f"COALESCE(NULLIF(TRIM({col}), ''), 'Desconhecido')")
    
    select_cols = ", ".join(select_parts)
    
    sql = f"""
    INSERT INTO dw.{nome_tabela} ({col_dst})
    SELECT DISTINCT {select_cols}
    FROM stg.notificacao_raw
    ON CONFLICT ({col_dst}) DO NOTHING;
    """
    with ENGINE.begin() as conn:
        conn.execute(text(sql))
    print(f"[OK] Dimensao {nome_tabela} carregada.")

def carregar_dimensao_scd2_localidade():
    """
    Carrega dim_localidade aplicando a logica de Slowly Changing Dimension (Tipo 2).
    Apenas insere as localidades novas. Para simplificar no contexto acadêmico,
    como o dataset original de COVID não muda a 'localidade', focamos em inserir os inéditos.
    """
    sql = """
    INSERT INTO dw.dim_localidade (municipio, bairro, uf, regiao_es, macrorregiao, data_inicio, versao_atual)
    SELECT DISTINCT
        COALESCE(NULLIF(TRIM(municipio), ''), 'Desconhecido') AS municipio,
        COALESCE(NULLIF(TRIM(bairro), ''), 'Desconhecido') AS bairro,
        'ES' AS uf,
        'Desconhecida' AS regiao_es,
        'Desconhecida' AS macrorregiao,
        CURRENT_DATE AS data_inicio,
        TRUE AS versao_atual
    FROM stg.notificacao_raw s
    WHERE NOT EXISTS (
        SELECT 1 FROM dw.dim_localidade d 
        WHERE d.municipio = COALESCE(NULLIF(TRIM(s.municipio), ''), 'Desconhecido')
          AND d.bairro = COALESCE(NULLIF(TRIM(s.bairro), ''), 'Desconhecido')
    );
    """
    with ENGINE.begin() as conn:
        conn.execute(text(sql))
    print("[OK] Dimensao dim_localidade (SCD2) carregada.")

# --- DIM_LOCALIDADE ---
carregar_dimensao_scd2_localidade()

# --- DIM_CLASSIFICACAO ---
carregar_dimensao(
    "dim_classificacao",
    colunas_origem=["classificacao", "evolucao", "criterio_confirmacao", "status_notificacao"],
    colunas_destino=["classificacao", "evolucao", "criterio_confirmacao", "status_notificacao"]
)

# --- DIM_PERFIL_PACIENTE ---
carregar_dimensao(
    "dim_perfil_paciente",
    colunas_origem=["sexo", "faixa_etaria", "raca_cor", "escolaridade", 
                    "gestante", "profissional_saude", "morador_rua", "possui_deficiencia"],
    colunas_destino=["sexo", "faixa_etaria", "raca_cor", "escolaridade", 
                     "gestante", "profissional_saude", "morador_rua", "possui_deficiencia"]
)

# --- DIM_SINTOMAS (junk) ---
carregar_dimensao(
    "dim_sintomas",
    colunas_origem=["febre", "dif_respiratoria", "tosse", "coriza", 
                    "dor_garganta", "diarreia", "cefaleia"],
    colunas_destino=["febre", "dif_respiratoria", "tosse", "coriza", 
                     "dor_garganta", "diarreia", "cefaleia"]
)

# --- DIM_COMORBIDADE (junk) ---
carregar_dimensao(
    "dim_comorbidade",
    colunas_origem=["com_pulmao", "com_cardio", "com_renal", 
                    "com_diabetes", "com_tabagismo", "com_obesidade"],
    colunas_destino=["com_pulmao", "com_cardio", "com_renal", 
                     "com_diabetes", "com_tabagismo", "com_obesidade"]
)

# --- DIM_TESTE ---
carregar_dimensao(
    "dim_teste",
    colunas_origem=["tipo_teste_rapido", "resultado_rt_pcr", 
                    "resultado_teste_rap", "resultado_sorologia", "resultado_sorol_igg"],
    colunas_destino=["tipo_teste_rapido", "resultado_rt_pcr", 
                     "resultado_teste_rap", "resultado_sorologia", "resultado_sorol_igg"]
)
