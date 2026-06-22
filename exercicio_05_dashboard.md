# Exercício 5: Conexão Metabase / Power BI ao DW COVID-19

Conectar ferramentas de visualização ao PostgreSQL com o modelo Kimball é extremamente simples graças à ausência de complexidade nos JOINs.

## Conexão

### No Metabase
1. Vá em **Admin Settings > Databases > Add Database**.
2. Tipo: `PostgreSQL`.
3. Host: `localhost`, Porta: `5432`.
4. Database Name: `dw_covid`, User: `postgres`, Password: `postgres`.
5. Vá na aba "Data Model" e certifique-se de que a `fato_notificacao_covid` tem as Foreign Keys apontadas para as Dimensões corretamente.

### No Power BI
1. Clique em **Obter Dados > Banco de Dados PostgreSQL**.
2. Servidor: `localhost`, Banco: `dw_covid`.
3. Importe as tabelas do schema `dw`.
4. Na aba de "Modelo", crie os relacionamentos (1 para N) conectando a Fato com as Dimensões (o PowerBI costuma detectar automaticamente pelas chaves `sk_`).

---

## Construção do Painel Mínimo Solicitado

| Gráfico Solicitado | Ferramenta BI (Como Fazer) |
| :--- | :--- |
| **(A) Série temporal de notificações** | • **Visual:** Gráfico de Linhas (Line Chart).<br>• **Eixo X:** `dim_tempo.ano_mes` (da coluna sk_data_notificacao).<br>• **Eixo Y (Valores):** `Soma de fato.qtd_notificacao`. |
| **(B) Mapa de calor por município** | • **Visual:** Mapa Coroplético ou Matriz com formatação condicional.<br>• **Localização:** `dim_localidade.municipio`.<br>• **Valores (Saturação):** `Soma de fato.qtd_notificacao`. |
| **(C) Pirâmide etária dos óbitos** | • **Visual:** Gráfico de Barras Empilhadas (Horizontal).<br>• **Eixo Y:** `dim_paciente.faixa_etaria`.<br>• **Eixo X:** `Soma de fato.flag_obito_covid`. (No PBI, faça valores negativos para homens e positivos para mulheres, usando a coluna `dim_paciente.sexo` como Legenda para separar e criar o formato pirâmide). |
| **(D) Top-5 comorbidades em óbitos** | • **Visual:** Gráfico de Barras Verticais (Bar Chart).<br>• **Eixo X:** `dim_comorbidade.descricao_comorbidades`.<br>• **Eixo Y:** `Soma de fato.flag_obito_covid`.<br>• **Filtro:** Filtrar os Top N = 5 usando o valor de óbitos. Excluir o valor 'Sem comorbidades registradas'. |
