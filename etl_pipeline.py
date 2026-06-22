import os
import subprocess
import logging

# Configuração de Logs
logging.basicConfig(
    filename='etl_pipeline.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

import psycopg2

def run_sql_script(script_path):
    """Executa um script SQL lendo o arquivo e rodando via psycopg2."""
    logging.info(f"Iniciando execução de {script_path}")
    print(f"Executando {script_path}...")
    
    try:
        # Lendo o arquivo SQL e removendo comandos específicos do psql como \encoding
        with open(script_path, 'r', encoding='utf-8') as f:
            sql_content = f.read()
            
        sql_lines = []
        for line in sql_content.split('\n'):
            if not line.strip().startswith('\\'):
                sql_lines.append(line)
        clean_sql = '\n'.join(sql_lines)

        # Conecta ao banco de dados e executa
        conn = psycopg2.connect('dbname=dw_covid user=postgres password=postgres host=localhost')
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(clean_sql)
        conn.close()
        
        logging.info(f"[SUCESSO] {script_path} executado com sucesso.")
        print(f"[OK] {script_path}")
    except Exception as e:
        logging.error(f"[ERRO] Falha ao executar {script_path}: {e}")
        print(f"[ERRO] {script_path}\nDetalhes no etl_pipeline.log")
        raise

def run_python_script(script_path):
    """Executa um script Python."""
    logging.info(f"Iniciando execução de {script_path}")
    print(f"Executando {script_path}...")
    try:
        result = subprocess.run(
            ['python', script_path],
            capture_output=True, text=True, check=True
        )
        logging.info(f"[SUCESSO] {script_path} executado com sucesso.")
        print(f"[OK] {script_path}")
    except subprocess.CalledProcessError as e:
        logging.error(f"[ERRO] Falha ao executar {script_path}: {e.stderr}")
        print(f"[ERRO] {script_path}\nDetalhes no etl_pipeline.log")
        raise

def main():
    logging.info("--- INÍCIO DO PIPELINE ETL ---")
    print("--- INÍCIO DO PIPELINE ETL ---")
    
    # IMPORTANTE:
    # O script 01_setup_database.sql deve ser rodado manualmente ou via psql
    # conectando no banco padrão 'postgres', pois ele cria o banco 'dw_covid'.
    # Aqui assumimos que o banco dw_covid já existe.
    
    try:
        # 1. Staging
        run_sql_script("02_staging.sql")
        
        # 2. Dimensões DDL
        run_sql_script("03_dimensions.sql")
        
        # 3. Fato DDL
        run_sql_script("04_fact.sql")
        
        # 4. Popular Dimensão Tempo (SQL)
        run_sql_script("05_populate_dim_tempo.sql")
        
        # 5. Popular Demais Dimensões (Python)
        run_python_script("06_etl_dimensoes.py")
        
        # 6. Popular Fato (SQL)
        run_sql_script("07_populate_fact.sql")
        
        logging.info("--- PIPELINE ETL CONCLUÍDO COM SUCESSO ---")
        print("--- PIPELINE ETL CONCLUÍDO COM SUCESSO ---")
    except Exception as e:
        logging.error("--- PIPELINE ETL INTERROMPIDO POR ERRO ---")
        print("--- PIPELINE ETL INTERROMPIDO POR ERRO ---")

if __name__ == '__main__':
    main()
