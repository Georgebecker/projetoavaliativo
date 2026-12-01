-- =============================================================================
-- 0_criar_banco.sql
-- Projeto Avaliativo "Analise de Dados com Python [T7]" - Modulo 1, Semana 13
-- Banco escolhido: PostgreSQL 18
--
-- Por que PostgreSQL: o driver psycopg2 ja estava instalado e, aqui, o TRUNCATE
-- e transacional (da para desfazer). Isso deixa a recarga da camada Raw mais
-- segura. O script usa apenas sintaxe de PostgreSQL.
--
-- Como rodar (usuario administrador do PostgreSQL):
--   psql -U postgres -f sql/0_criar_banco.sql
--
-- O script pode ser reexecutado: a database so e criada se ainda nao existir e
-- as oito tabelas sao recriadas do zero. ATENCAO: recriar as tabelas apaga os
-- dados que ja estavam nelas - rode novamente o 1_extrair.py e o 2_transformar.py
-- depois de rodar este arquivo.
-- =============================================================================

\set ON_ERROR_STOP on

-- CREATE DATABASE nao pode rodar dentro de transacao; por isso usamos \gexec,
-- que executa o comando apenas se a database ainda nao existir.
SELECT 'CREATE DATABASE transparencia WITH ENCODING ''UTF8'' TEMPLATE template0'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'transparencia')\gexec

\connect transparencia

-- Ordem de remocao: filhas primeiro, depois a tabela pai.
DROP TABLE IF EXISTS silver_trecho CASCADE;
DROP TABLE IF EXISTS silver_passagem CASCADE;
DROP TABLE IF EXISTS silver_pagamento CASCADE;
DROP TABLE IF EXISTS silver_viagem CASCADE;
DROP TABLE IF EXISTS raw_trecho CASCADE;
DROP TABLE IF EXISTS raw_passagem CASCADE;
DROP TABLE IF EXISTS raw_pagamento CASCADE;
DROP TABLE IF EXISTS raw_viagem CASCADE;

-- =============================================================================
-- CAMADA RAW - copia fiel dos CSVs
-- Todas as colunas sao VARCHAR, sem PK, sem FK e sem constraint, como pede o
-- enunciado. VARCHAR sem tamanho no PostgreSQL = texto de tamanho ilimitado,
-- o que evita truncar "Motivo" ou "Destinos" sem avisar.
-- Eu entendi: por isso nao escrevo VARCHAR(255) aqui. Na Raw eu nao
-- julgo o tamanho do dado - isso e papel da Silver.
-- Os nomes das colunas sao os mesmos dos CSVs (so removemos o espaco sobrando
-- no fim do cabecalho do 2025_Trecho.csv).
-- =============================================================================

CREATE TABLE raw_viagem (
    "Identificador do processo de viagem" VARCHAR,
    "Número da Proposta (PCDP)" VARCHAR,
    "Situação" VARCHAR,
    "Viagem Urgente" VARCHAR,
    "Justificativa Urgência Viagem" VARCHAR,
    "Código do órgão superior" VARCHAR,
    "Nome do órgão superior" VARCHAR,
    "Código órgão solicitante" VARCHAR,
    "Nome órgão solicitante" VARCHAR,
    "CPF viajante" VARCHAR,
    "Nome" VARCHAR,
    "Cargo" VARCHAR,
    "Função" VARCHAR,
    "Descrição Função" VARCHAR,
    "Período - Data de início" VARCHAR,
    "Período - Data de fim" VARCHAR,
    "Destinos" VARCHAR,
    "Motivo" VARCHAR,
    "Valor diárias" VARCHAR,
    "Valor passagens" VARCHAR,
    "Valor devolução" VARCHAR,
    "Valor outros gastos" VARCHAR
);

CREATE TABLE raw_pagamento (
    "Identificador do processo de viagem" VARCHAR,
    "Número da Proposta (PCDP)" VARCHAR,
    "Código do órgão superior" VARCHAR,
    "Nome do órgão superior" VARCHAR,
    "Codigo do órgão pagador" VARCHAR,
    "Nome do órgao pagador" VARCHAR,
    "Código da unidade gestora pagadora" VARCHAR,
    "Nome da unidade gestora pagadora" VARCHAR,
    "Tipo de pagamento" VARCHAR,
    "Valor" VARCHAR
);

CREATE TABLE raw_passagem (
    "Identificador do processo de viagem" VARCHAR,
    "Número da Proposta (PCDP)" VARCHAR,
    "Meio de transporte" VARCHAR,
    "País - Origem ida" VARCHAR,
    "UF - Origem ida" VARCHAR,
    "Cidade - Origem ida" VARCHAR,
    "País - Destino ida" VARCHAR,
    "UF - Destino ida" VARCHAR,
    "Cidade - Destino ida" VARCHAR,
    "País - Origem volta" VARCHAR,
    "UF - Origem volta" VARCHAR,
    "Cidade - Origem volta" VARCHAR,
    "Pais - Destino volta" VARCHAR,
    "UF - Destino volta" VARCHAR,
    "Cidade - Destino volta" VARCHAR,
    "Valor da passagem" VARCHAR,
    "Taxa de serviço" VARCHAR,
    "Data da emissão/compra" VARCHAR,
    "Hora da emissão/compra" VARCHAR
);

CREATE TABLE raw_trecho (
    "Identificador do processo de viagem" VARCHAR,
    "Número da Proposta (PCDP)" VARCHAR,
    "Sequência Trecho" VARCHAR,
    "Origem - Data" VARCHAR,
    "Origem - País" VARCHAR,
    "Origem - UF" VARCHAR,
    "Origem - Cidade" VARCHAR,
    "Destino - Data" VARCHAR,
    "Destino - País" VARCHAR,
    "Destino - UF" VARCHAR,
    "Destino - Cidade" VARCHAR,
    "Meio de transporte" VARCHAR,
    "Número Diárias" VARCHAR,
    "Missao?" VARCHAR
);

-- =============================================================================
-- CAMADA SILVER - dados tipados, com chave primaria, chave estrangeira e as
-- oito constraints adicionais pedidas no enunciado (duas por tabela).
-- Os nomes de tabela e coluna seguem exatamente o dicionario do enunciado.
-- =============================================================================

CREATE TABLE silver_viagem (
    id_viagem            VARCHAR(20)  PRIMARY KEY,
    num_proposta         VARCHAR(20),
    situacao             VARCHAR(50),
    viagem_urgente       VARCHAR(5),
    cod_orgao_superior   VARCHAR(20),
    nome_orgao_superior  VARCHAR(255) CONSTRAINT nn_silver_viagem_orgao_superior NOT NULL,
    nome_viajante        VARCHAR(255),
    cargo                VARCHAR(255),
    data_inicio          DATE,
    data_fim             DATE,
    destinos             VARCHAR(4000),
    motivo               VARCHAR(4000),
    valor_diarias        DECIMAL(10,2) CONSTRAINT ck_silver_viagem_valor_diarias CHECK (valor_diarias >= 0),
    valor_passagens      DECIMAL(10,2),
    valor_devolucao      DECIMAL(10,2),
    valor_outros_gastos  DECIMAL(10,2),
    valor_total          DECIMAL(12,2),
    duracao_dias         INT
);

COMMENT ON TABLE silver_viagem IS
    'Uma linha por viagem. valor_total e duracao_dias sao calculados no 2_transformar.py';

CREATE TABLE silver_pagamento (
    -- Eu entendi: GENERATED ALWAYS AS IDENTITY e o "auto incremento" do
    -- PostgreSQL. No MySQL a mesma ideia se escreve AUTO_INCREMENT.
    id_pagamento        INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_viagem           VARCHAR(20) NOT NULL,
    num_proposta        VARCHAR(20),
    nome_orgao_pagador  VARCHAR(255),
    nome_ug_pagadora    VARCHAR(255),
    tipo_pagamento      VARCHAR(50) CONSTRAINT nn_silver_pagamento_tipo NOT NULL,
    valor               DECIMAL(10,2) CONSTRAINT ck_silver_pagamento_valor CHECK (valor >= 0),
    CONSTRAINT fk_silver_pagamento_viagem
        FOREIGN KEY (id_viagem) REFERENCES silver_viagem (id_viagem)
);

CREATE TABLE silver_passagem (
    id_passagem         INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_viagem           VARCHAR(20) NOT NULL,
    meio_transporte     VARCHAR(50),
    pais_origem_ida     VARCHAR(60),
    uf_origem_ida       VARCHAR(40),
    cidade_origem_ida   VARCHAR(80),
    pais_destino_ida    VARCHAR(60),
    uf_destino_ida      VARCHAR(40),
    cidade_destino_ida  VARCHAR(80),
    valor_passagem      DECIMAL(10,2) CONSTRAINT ck_silver_passagem_valor CHECK (valor_passagem >= 0),
    taxa_servico        DECIMAL(10,2) CONSTRAINT ck_silver_passagem_taxa CHECK (taxa_servico >= 0),
    data_emissao        DATE,
    CONSTRAINT fk_silver_passagem_viagem
        FOREIGN KEY (id_viagem) REFERENCES silver_viagem (id_viagem)
);

CREATE TABLE silver_trecho (
    id_trecho          INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_viagem          VARCHAR(20) NOT NULL,
    -- NOT NULL aqui e proposital: no PostgreSQL, UNIQUE permite varios NULL.
    -- Se sequencia_trecho aceitasse nulo, a constraint UNIQUE abaixo deixaria
    -- passar varios trechos sem sequencia na mesma viagem, perdendo a garantia.
    sequencia_trecho   INT NOT NULL,
    origem_data        DATE,
    origem_uf          VARCHAR(40),
    origem_cidade      VARCHAR(80),
    destino_data       DATE,
    destino_uf         VARCHAR(40),
    destino_cidade     VARCHAR(80),
    meio_transporte    VARCHAR(50),
    numero_diarias     DECIMAL(10,2) CONSTRAINT ck_silver_trecho_numero_diarias CHECK (numero_diarias >= 0),
    CONSTRAINT fk_silver_trecho_viagem
        FOREIGN KEY (id_viagem) REFERENCES silver_viagem (id_viagem),
    CONSTRAINT uq_silver_trecho_viagem_sequencia UNIQUE (id_viagem, sequencia_trecho)
);

-- =============================================================================
-- INDICES - nao fazem parte do dicionario, mas sem eles as consultas da Gold
-- percorrem a tabela inteira (763 mil trechos) a cada JOIN.
-- O trecho NAO ganha indice em id_viagem porque a constraint UNIQUE
-- (id_viagem, sequencia_trecho) ja cria um indice que comeca por id_viagem.
-- =============================================================================
CREATE INDEX idx_silver_pagamento_viagem ON silver_pagamento (id_viagem);
CREATE INDEX idx_silver_passagem_viagem  ON silver_passagem  (id_viagem);
CREATE INDEX idx_silver_pagamento_tipo   ON silver_pagamento (tipo_pagamento);
CREATE INDEX idx_silver_pagamento_orgao  ON silver_pagamento (nome_orgao_pagador);
CREATE INDEX idx_silver_viagem_orgao     ON silver_viagem    (nome_orgao_superior);
CREATE INDEX idx_silver_trecho_destino   ON silver_trecho    (destino_uf);

COMMENT ON TABLE silver_pagamento IS
    'Um pagamento por linha. Nao tem chave natural: a mesma viagem pode ter varios pagamentos iguais.';
COMMENT ON TABLE silver_passagem IS
    'Uma passagem por linha. Nao tem chave natural, pelo mesmo motivo dos pagamentos.';
COMMENT ON TABLE silver_trecho IS
    'Um trecho por linha, unico por (id_viagem, sequencia_trecho).';
COMMENT ON COLUMN silver_viagem.valor_total IS
    'diarias + passagens + outros gastos - devolucao. Sem CHECK >= 0: existem 3 viagens com total negativo na fonte.';
COMMENT ON COLUMN silver_viagem.duracao_dias IS
    'Contagem inclusiva: data_fim - data_inicio + 1. Idas e voltas no mesmo dia valem 1.';
