import time
import psutil
import os
import pandas as pd
# pyrefly: ignore [missing-import]
from sqlalchemy import create_engine

# Configuração do DW
ENGINE = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/dw_covid")

def log_memory():
    process = psutil.Process(os.getpid())
    mem_info = process.memory_info()
    return mem_info.rss / (1024 ** 2)  # Em MB

def test_csv_load():
    inicio_mem = log_memory()
    inicio_tempo = time.time()
    
    df = pd.read_csv("MICRODADOS.csv", sep=";", encoding="latin1", dtype=str)
    _ = len(df)
    
    fim_tempo = time.time()
    fim_mem = log_memory()
    
    del df # Liberar memoria
    
    return fim_tempo - inicio_tempo, fim_mem - inicio_mem

def test_dw_load():
    inicio_mem = log_memory()
    inicio_tempo = time.time()
    
    query = """
    SELECT 
        SUM(f.qtd_notificacao) AS total_notificacoes,
        SUM(f.flag_confirmado) AS casos_confirmados,
        SUM(f.flag_obito_covid) AS obitos
    FROM dw.fato_notificacao_covid f
    """
    df = pd.read_sql_query(query, ENGINE)
    _ = len(df)
    
    fim_tempo = time.time()
    fim_mem = log_memory()
    
    return fim_tempo - inicio_tempo, fim_mem - inicio_mem

def main():
    print("Iniciando Benchmarking (CSV vs DW)...")
    
    try:
        print("\nTestando CSV...")
        t_csv, m_csv = test_csv_load()
        print(f"Tempo CSV: {t_csv:.4f} seg | Pico de Memória: +{m_csv:.2f} MB")
        
        print("\nTestando Data Warehouse...")
        t_dw, m_dw = test_dw_load()
        print(f"Tempo DW: {t_dw:.4f} seg | Pico de Memória: +{m_dw:.2f} MB")
        
        print("\nConclusão Preliminar:")
        print("Para agregados simples, o DW tende a ser muito mais rápido e usar quase nenhuma memória na aplicação Python, "
              "enquanto o CSV carrega tudo para a RAM do Pandas.")
    except Exception as e:
        print(f"Erro ao executar testes: {e}")
        print("Verifique se o arquivo MICRODADOS.csv existe e se o banco PostgreSQL está rodando.")

if __name__ == "__main__":
    main()
