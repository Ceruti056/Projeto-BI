import pandas as pd
import os

def analisar_nulos(caminho_csv):
    print(f"Iniciando Análise Exploratória (EDA) em: {caminho_csv}")
    print("-" * 50)
    
    if not os.path.exists(caminho_csv):
        print(f"Erro: Arquivo '{caminho_csv}' não encontrado na raiz.")
        print("Certifique-se de que o CSV dos MICRODADOS está na pasta.")
        return

    # Usando chunksize ou sample se o arquivo for muito grande (5M linhas)
    # Como queremos o % de nulos real, vamos ler tudo (pode demorar alguns segundos)
    print("Lendo o CSV... isso pode levar um momento devido ao tamanho.")
    try:
        df = pd.read_csv(caminho_csv, sep=';', encoding='latin1', low_memory=False)
    except Exception as e:
        print(f"Falha ao ler o CSV: {e}")
        return

    total_linhas = len(df)
    print(f"\nTotal de registros: {total_linhas:,}")
    
    # Calcula percentual de nulos
    nulos = df.isnull().sum()
    percentual_nulos = (nulos / total_linhas) * 100
    
    # Cria dataframe sumarizado
    df_nulos = pd.DataFrame({
        'Valores Nulos': nulos,
        'Percentual (%)': percentual_nulos
    }).sort_values(by='Percentual (%)', ascending=False)
    
    print("\n--- Relatório de Valores Nulos por Coluna ---")
    print(df_nulos.to_string(formatters={'Percentual (%)': '{:.2f}%'.format}))
    
    print("\n--- Comparação / Discussão ---")
    print("Conforme discutido em aula, colunas com mais de 70% de dados nulos")
    print("podem não ser confiáveis para a criação de dimensões robustas a menos")
    print("que o valor nulo tenha um significado de negócio claro (ex: 'Não informado').")
    print("Na carga para a Staging Area e DW, todos os nulos e brancos devem")
    print("ser mapeados para a chave substituta (SK) do membro 'Desconhecido' (-1).")

if __name__ == "__main__":
    analisar_nulos("MICRODADOS.csv")
