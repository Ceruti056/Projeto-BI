-- ====================================================================
-- Exercício 3: Criação da Tabela Fato Exame
-- ====================================================================
-- O grão é "um exame realizado" por um paciente em uma data específica.

-- Usaremos "Conformed Dimensions" (Dimensões Conformadas), ou seja,
-- reaproveitaremos as tabelas dim_tempo, dim_localidade e dim_paciente
-- que já existem no projeto e que compartilham o mesmo contexto.

-- 1. Criação de uma dimensão específica de Exame para guardar atributos do teste
CREATE TABLE IF NOT EXISTS dw.dim_tipo_exame (
    sk_tipo_exame SERIAL PRIMARY KEY,
    descricao_exame VARCHAR(100), -- RT-PCR, Teste Rápido Antígeno, etc.
    resultado_exame VARCHAR(50),  -- Positivo, Negativo, Inconclusivo
    laboratorio_processador VARCHAR(150)
);

-- Inserindo o membro "Desconhecido" padrão Kimball
INSERT INTO dw.dim_tipo_exame (sk_tipo_exame, descricao_exame, resultado_exame, laboratorio_processador) 
VALUES (-1, 'Desconhecido', 'Desconhecido', 'Desconhecido') 
ON CONFLICT (sk_tipo_exame) DO NOTHING;

-- 2. Criação da Tabela Fato
CREATE TABLE IF NOT EXISTS dw.fato_exame (
    sk_exame BIGSERIAL PRIMARY KEY,
    
    -- Foreign Keys para Conformed Dimensions (Dimensões Conformadas)
    sk_data_coleta INT NOT NULL REFERENCES dw.dim_tempo(sk_tempo),
    sk_data_resultado INT NOT NULL REFERENCES dw.dim_tempo(sk_tempo),
    sk_local INT NOT NULL REFERENCES dw.dim_localidade(sk_local),
    sk_paciente INT NOT NULL REFERENCES dw.dim_paciente(sk_paciente),
    
    -- Foreign Key para dimensão específica do processo de Exame
    sk_tipo_exame INT NOT NULL REFERENCES dw.dim_tipo_exame(sk_tipo_exame),
    
    -- Medidas da fato (Facts)
    qtd_exames INT DEFAULT 1,             -- Medida Aditiva para count simples
    tempo_coleta_resultado INT,           -- Medida derivada: dias entre coleta e resultado
    flag_resultado_positivo INT DEFAULT 0 -- Flag para sumarização rápida
);

-- 3. Criação de índices para melhoria de performance (OLAP)
CREATE INDEX idx_fato_exame_data_coleta ON dw.fato_exame(sk_data_coleta);
CREATE INDEX idx_fato_exame_local ON dw.fato_exame(sk_local);
CREATE INDEX idx_fato_exame_paciente ON dw.fato_exame(sk_paciente);
CREATE INDEX idx_fato_exame_tipo ON dw.fato_exame(sk_tipo_exame);

-- NOTA: Como dim_tempo, dim_localidade e dim_paciente são conformed dimensions,
-- é possível fazer drill-across (cruzar dados de fato_notificacao_covid e fato_exame)
-- perfeitamente usando JOIN com essas mesmas dimensões.
