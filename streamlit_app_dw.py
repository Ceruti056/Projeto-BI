import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from sqlalchemy import create_engine
import time

# ==========================================
# Configuração da Página
# ==========================================
st.set_page_config(
    page_title="DW COVID-19 | BI Dashboard",
    page_icon="🦠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================
# CSS Customizado (Premium UI)
# ==========================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .main { background-color: #0f1117; }

    .kpi-card {
        background: linear-gradient(135deg, #1e2130, #252a3d);
        border: 1px solid #2e3454;
        border-radius: 12px;
        padding: 20px 24px;
        text-align: center;
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        transition: transform 0.2s ease-in-out;
    }
    
    .kpi-card:hover {
        transform: translateY(-5px);
    }
    
    .kpi-label { color: #8b92a5; font-size: 0.85rem; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; margin-bottom: 8px; }
    .kpi-value { color: #e8eaf0; font-size: 2.2rem; font-weight: 700; margin-bottom: 4px; }
    .kpi-sub   { color: #5c6480; font-size: 0.8rem; margin-top: 4px; }

    .section-title {
        color: #c8cfe8;
        font-size: 1.2rem;
        font-weight: 600;
        margin: 24px 0 16px 0;
        padding-bottom: 8px;
        border-bottom: 2px solid #2e3454;
    }

    .badge-info {
        background: #1a2744;
        border: 1px solid #2d4a8a;
        color: #8bb2ff;
        padding: 4px 8px;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.05em;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# Conexão com o Banco de Dados
# ==========================================
@st.cache_resource
def init_connection():
    return create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/dw_covid")

engine = init_connection()

# ==========================================
# Funções de Carregamento de Dados (Q1-Q5)
# ==========================================

@st.cache_data(ttl=600)
def load_kpis():
    query = """
    SELECT 
        SUM(qtd_notificacao) AS total_notificacoes,
        SUM(flag_confirmado) AS casos_confirmados,
        SUM(flag_obito_covid) AS obitos,
        SUM(flag_internacao) AS internacoes
    FROM dw.fato_notificacao_covid
    """
    df = pd.read_sql_query(query, engine)
    return df.iloc[0]

@st.cache_data(ttl=600)
def q1_casos_mes_municipio(municipios_selecionados=None):
    # Q1: Casos confirmados por município e mês (Anos 2021/2022)
    where_clause = "WHERE t.ano IN (2021, 2022) AND f.flag_confirmado = 1"
    params = {}
    
    if municipios_selecionados:
        mun_str = "', '".join(municipios_selecionados)
        where_clause += f" AND l.municipio IN ('{mun_str}')"
        
    query = f"""
    SELECT 
        l.municipio,
        t.ano_mes as mes,
        SUM(f.flag_confirmado) as total_confirmados
    FROM dw.fato_notificacao_covid f
    JOIN dw.dim_localidade l ON f.sk_local = l.sk_local
    JOIN dw.dim_tempo t ON f.sk_data_notificacao = t.sk_tempo
    {where_clause}
    GROUP BY l.municipio, t.ano_mes
    ORDER BY t.ano_mes, total_confirmados DESC
    """
    return pd.read_sql_query(query, engine)

@st.cache_data(ttl=600)
def q2_letalidade_faixa_etaria():
    # Q2: Taxa de letalidade por faixa etária
    query = """
    SELECT 
        p.faixa_etaria,
        SUM(f.flag_confirmado) as casos_confirmados,
        SUM(f.flag_obito_covid) as obitos,
        ROUND((SUM(f.flag_obito_covid)::NUMERIC / NULLIF(SUM(f.flag_confirmado), 0)) * 100, 2) as taxa_letalidade
    FROM dw.fato_notificacao_covid f
    JOIN dw.dim_paciente p ON f.sk_paciente = p.sk_paciente
    WHERE p.faixa_etaria != 'Desconhecida' AND f.flag_confirmado = 1
    GROUP BY p.faixa_etaria
    ORDER BY taxa_letalidade DESC
    """
    return pd.read_sql_query(query, engine)

@st.cache_data(ttl=600)
def q3_sintomas_internacao():
    # Q3: Combinações de sintomas mais associadas à internação
    query = """
    SELECT 
        s.descricao_sintomas as sintomas,
        SUM(f.flag_internacao) as internacoes,
        SUM(f.qtd_notificacao) as total_casos,
        ROUND((SUM(f.flag_internacao)::NUMERIC / NULLIF(SUM(f.qtd_notificacao), 0)) * 100, 2) as taxa_internacao
    FROM dw.fato_notificacao_covid f
    JOIN dw.dim_sintomas s ON f.sk_sintomas = s.sk_sintomas
    WHERE s.descricao_sintomas != 'Sem sintomas registrados' AND f.flag_internacao = 1
    GROUP BY s.descricao_sintomas
    HAVING SUM(f.flag_internacao) > 50
    ORDER BY taxa_internacao DESC
    LIMIT 15
    """
    return pd.read_sql_query(query, engine)

@st.cache_data(ttl=600)
def q4_tempo_medio_encerramento():
    # Q4: Tempo médio entre notificação e encerramento por município
    query = """
    SELECT 
        l.municipio,
        ROUND(AVG(f.tempo_notificacao_encerramento), 1) as tempo_medio_dias,
        COUNT(f.sk_notificacao) as volume_casos
    FROM dw.fato_notificacao_covid f
    JOIN dw.dim_localidade l ON f.sk_local = l.sk_local
    WHERE f.tempo_notificacao_encerramento IS NOT NULL 
      AND f.tempo_notificacao_encerramento BETWEEN 0 AND 365
      AND l.municipio != 'Desconhecido'
    GROUP BY l.municipio
    HAVING COUNT(f.sk_notificacao) > 100
    ORDER BY tempo_medio_dias ASC
    LIMIT 20
    """
    return pd.read_sql_query(query, engine)

@st.cache_data(ttl=600)
def q5_impacto_comorbidades():
    # Q5: Impacto de comorbidades na letalidade
    query = """
    SELECT 
        c.descricao_comorbidades as comorbidades,
        SUM(f.flag_confirmado) as casos,
        SUM(f.flag_obito_covid) as obitos,
        ROUND((SUM(f.flag_obito_covid)::NUMERIC / NULLIF(SUM(f.flag_confirmado), 0)) * 100, 2) as taxa_letalidade
    FROM dw.fato_notificacao_covid f
    JOIN dw.dim_comorbidade c ON f.sk_comorbidade = c.sk_comorbidade
    WHERE c.descricao_comorbidades != 'Sem comorbidades registradas' AND f.flag_confirmado = 1
    GROUP BY c.descricao_comorbidades
    HAVING SUM(f.flag_confirmado) > 100
    ORDER BY taxa_letalidade DESC
    LIMIT 15
    """
    return pd.read_sql_query(query, engine)

@st.cache_data
def get_lista_municipios():
    query = "SELECT DISTINCT municipio FROM dw.dim_localidade WHERE municipio != 'Desconhecido' ORDER BY municipio"
    return pd.read_sql_query(query, engine)['municipio'].tolist()

# ==========================================
# Interface do App
# ==========================================

st.sidebar.image("https://img.icons8.com/color/96/000000/coronavirus.png", width=60)
st.sidebar.title("DW COVID-19")
st.sidebar.markdown("Dashboard Analítico")
st.sidebar.markdown("---")

menu = st.sidebar.radio("Navegação", [
    "Resumo Executivo (KPIs)", 
    "Q1: Casos no Tempo (Mun/Mês)", 
    "Q2: Letalidade e Idade",
    "Q3: Sintomas e Internação",
    "Q4: Eficiência (Tempo Encerramento)",
    "Q5: Comorbidades e Letalidade"
])

st.sidebar.markdown("---")
st.sidebar.info("Projeto construído para a disciplina de Business Intelligence FAESA 2026/1. \n\nUtiliza PostgreSQL + Streamlit + Modelo Kimball.")

# Carregar KPIs globais
kpis = load_kpis()

if menu == "Resumo Executivo (KPIs)":
    st.title("🦠 Resumo Executivo COVID-19 (ES)")
    st.markdown("<div class='section-title'>Métricas Gerais (Toda Base)</div>", unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Total Notificações</div>
            <div class="kpi-value">{int(kpis['total_notificacoes'] or 0):,}</div>
            <div class="kpi-sub">Volume de Registros</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col2:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Confirmados</div>
            <div class="kpi-value" style="color: #ff9e42;">{int(kpis['casos_confirmados'] or 0):,}</div>
            <div class="kpi-sub">Casos Positivos</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col3:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Internações</div>
            <div class="kpi-value" style="color: #ff6b6b;">{int(kpis['internacoes'] or 0):,}</div>
            <div class="kpi-sub">Pacientes Internados</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col4:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Óbitos (COVID)</div>
            <div class="kpi-value" style="color: #fca311;">{int(kpis['obitos'] or 0):,}</div>
            <div class="kpi-sub">Perdas Registradas</div>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.info("Navegue pelo menu lateral para acessar as Análises Específicas (Q1 a Q5) solicitadas pelo projeto.")


elif menu == "Q1: Casos no Tempo (Mun/Mês)":
    st.title("📈 Q1: Evolução Temporal por Município")
    st.markdown("Casos confirmados ao longo de 2021 e 2022.")
    
    municipios_lista = get_lista_municipios()
    selecionados = st.multiselect("Filtrar Municípios (vazio = Top Geral)", municipios_lista, default=["VITORIA", "VILA VELHA", "SERRA", "CARIACICA"])
    
    df_q1 = q1_casos_mes_municipio(selecionados if selecionados else ["VITORIA", "VILA VELHA", "SERRA", "CARIACICA", "LINHARES"])
    
    if not df_q1.empty:
        fig = px.line(df_q1, x="mes", y="total_confirmados", color="municipio", markers=True,
                      title="Casos Confirmados por Mês e Município",
                      labels={"mes": "Mês/Ano", "total_confirmados": "Casos Confirmados", "municipio": "Município"},
                      template="plotly_dark")
        fig.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
        
        with st.expander("Ver dados tabulares"):
            st.dataframe(df_q1)
    else:
        st.warning("Sem dados para a seleção.")


elif menu == "Q2: Letalidade e Idade":
    st.title("📊 Q2: Taxa de Letalidade por Faixa Etária")
    st.markdown("Identificação dos grupos de risco baseados na letalidade (Óbitos / Casos Confirmados).")
    
    df_q2 = q2_letalidade_faixa_etaria()
    
    if not df_q2.empty:
        fig = px.bar(df_q2, x="taxa_letalidade", y="faixa_etaria", orientation='h',
                     title="Letalidade % por Faixa Etária",
                     color="taxa_letalidade", color_continuous_scale="Reds",
                     text="taxa_letalidade",
                     labels={"taxa_letalidade": "Letalidade (%)", "faixa_etaria": "Faixa Etária"},
                     template="plotly_dark")
        fig.update_traces(texttemplate='%{text}%', textposition='outside')
        fig.update_layout(yaxis={'categoryorder':'total ascending'}, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("Sem dados.")


elif menu == "Q3: Sintomas e Internação":
    st.title("🏥 Q3: Sintomas e Internação")
    st.markdown("Combinações de sintomas que mais frequentemente levaram o paciente a ser internado.")
    
    df_q3 = q3_sintomas_internacao()
    
    if not df_q3.empty:
        fig = px.treemap(df_q3, path=['sintomas'], values='internacoes',
                         color='taxa_internacao', hover_data=['taxa_internacao', 'total_casos'],
                         color_continuous_scale='Magma',
                         title="Sintomas vs Volume de Internação (Cor = % de Internação)",
                         template="plotly_dark")
        fig.update_layout(margin = dict(t=50, l=25, r=25, b=25))
        st.plotly_chart(fig, use_container_width=True)
        
        st.dataframe(df_q3.style.format({"taxa_internacao": "{:.2f}%"}))
    else:
        st.warning("Sem dados.")


elif menu == "Q4: Eficiência (Tempo Encerramento)":
    st.title("⏱️ Q4: Tempo Médio de Encerramento")
    st.markdown("Média de dias entre a Notificação e o Encerramento do caso por município (Foco em eficiência).")
    
    df_q4 = q4_tempo_medio_encerramento()
    
    if not df_q4.empty:
        fig = px.bar(df_q4, x="municipio", y="tempo_medio_dias",
                     title="Top 20 Municípios mais Ágeis (Menor Tempo de Encerramento)",
                     color="tempo_medio_dias", color_continuous_scale="Teal_r",
                     text="tempo_medio_dias",
                     labels={"tempo_medio_dias": "Tempo Médio (Dias)", "municipio": "Município"},
                     template="plotly_dark")
        fig.update_traces(texttemplate='%{text} dias', textposition='outside')
        fig.update_layout(xaxis={'categoryorder':'total ascending'}, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("Sem dados.")


elif menu == "Q5: Comorbidades e Letalidade":
    st.title("⚠️ Q5: Comorbidades vs Letalidade")
    st.markdown("Impacto das comorbidades ou combinações delas na taxa de letalidade do vírus.")
    
    df_q5 = q5_impacto_comorbidades()
    
    if not df_q5.empty:
        fig = px.scatter(df_q5, x="casos", y="taxa_letalidade", size="obitos", color="taxa_letalidade",
                         hover_name="comorbidades", log_x=True, size_max=60,
                         color_continuous_scale="YlOrRd",
                         title="Volume de Casos vs Taxa de Letalidade por Comorbidade",
                         labels={"casos": "Volume de Casos (Log)", "taxa_letalidade": "Taxa de Letalidade (%)"},
                         template="plotly_dark")
        fig.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
        
        st.dataframe(df_q5.style.format({"taxa_letalidade": "{:.2f}%"}))
    else:
        st.warning("Sem dados.")
