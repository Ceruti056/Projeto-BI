import streamlit as st
import pandas as pd
import time

st.set_page_config(page_title="Dashboard COVID - CSV", layout="wide")

st.title("Análise COVID-19 (Versão CSV)")

@st.cache_data
def load_data():
    inicio = time.time()
    df = pd.read_csv("MICRODADOS.csv", sep=";", encoding="latin1", dtype=str)
    
    # Processamentos básicos para métricas
    df['confirmado'] = df['classificacao'] == 'Confirmados'
    df['obito'] = df['evolucao'] == 'Óbito pelo COVID-19'
    df['data_notificacao_dt'] = pd.to_datetime(df['data_notificacao'], errors='coerce')
    
    fim = time.time()
    tempo_carga = fim - inicio
    return df, tempo_carga

df, tempo_carga = load_data()

st.sidebar.metric("Tempo de Carga (CSV)", f"{tempo_carga:.4f} seg")
st.sidebar.write("Total de linhas:", len(df))

# --- Métricas ---
col1, col2, col3 = st.columns(3)
col1.metric("Total de Notificações", len(df))
col2.metric("Casos Confirmados", df['confirmado'].sum())
col3.metric("Óbitos por COVID", df['obito'].sum())

# --- Filtros ---
municipios = df['municipio'].dropna().unique().tolist()
municipios.sort()
mun_selecionado = st.sidebar.selectbox("Filtrar por Município", ["Todos"] + municipios)

df_filtrado = df if mun_selecionado == "Todos" else df[df['municipio'] == mun_selecionado]

# --- Gráficos ---
st.subheader("Evolução no Tempo")
df_tempo = df_filtrado.groupby(df_filtrado['data_notificacao_dt'].dt.to_period('M')).size()
df_tempo.index = df_tempo.index.astype(str)
st.bar_chart(df_tempo)

st.subheader("Top 10 Municípios (Notificações)")
df_mun = df_filtrado['municipio'].value_counts().head(10)
st.bar_chart(df_mun)
