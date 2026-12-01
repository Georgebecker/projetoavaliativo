# Projeto Avaliativo — Análise de Dados com Python [T7]

![Python](https://img.shields.io/badge/python-3.14-blue)
![PostgreSQL](https://img.shields.io/badge/postgresql-18-336791)
![Licença](https://img.shields.io/badge/licen%C3%A7a-pendente-lightgrey)
![Status](https://img.shields.io/badge/status-em%20desenvolvimento-orange)

Projeto da Situação de Aprendizagem do **Módulo 1, Semana 13** do curso Análise de
Dados com Python [T7]: um pipeline de ponta a ponta que transforma os dados públicos de
**Viagens a Serviço do Governo Federal** em informação tratada e rastreável.

O problema real que ele resolve é simples de explicar e chato de fazer à mão: quatro
planilhas de centenas de megabytes, com valores em `1.272,97`, datas em `DD/MM/AAAA` e
tudo gravado como texto. Sem tratamento, ninguém consegue responder "qual órgão gastou
mais" sem abrir 1,8 milhão de linhas no Excel.

## Classificação

| Campo | Valor |
|---|---|
| **Propósito** | Pipeline Medallion (Raw, Silver, Gold) sobre os dados de viagens a serviço de 2025 |
| **Maturidade** | Em desenvolvimento — Fases 0, 1 e 2 escritas; Fase 3 (análise) em andamento |
| **O que está sendo treinado** | Modelagem relacional, carga em blocos, conversão de dados brasileiros, SQL analítico e versionamento |
| **Quem usaria** | Quem precisa auditar gastos de viagem por órgão, destino ou tipo de pagamento |

## Metodologia Loop

Este projeto nasce do repositório base [`projeto_loop`](https://github.com/Georgebecker/projeto_loop)
e segue **Loop Engineering**: hipótese → mudança pequena → teste → métrica → decisão
ACEITO/REJEITADO. Cada passo virou um commit, e as decisões não óbvias ficam registradas
no [NOTES.md](./NOTES.md), com o número medido que sustentou a escolha.

A primeira medição, por exemplo, derrubou uma suposição: o enunciado fala em separador de
milhar, mas os arquivos reais só trazem `1272,97`. O conversor trata os dois casos, mas o
fato medido ficou documentado para não virar lenda.

## O que tem aqui

- **Banco (Fase 0)** — `sql/0_criar_banco.sql` cria a database e as **8 tabelas**: 4 Raw
  (todas as colunas `VARCHAR`, sem constraints, com os nomes reais dos CSVs) e 4 Silver
  (tipadas, com PK, FK e as **8 constraints adicionais** pedidas).
- **Extração (Fase 1)** — `src/1_extrair.py` baixa o ZIP do Google Drive, valida que é
  ZIP mesmo, recusa caminho malicioso na extração e carrega os CSVs em blocos de 50 mil
  linhas, com `TRUNCATE` antes de cada carga.
- **Transformação (Fase 2)** — `src/2_transformar.py` converte moeda e data, valida a FK
  antes de inserir as filhas, calcula `valor_total` e `duracao_dias`, e grava as linhas
  recusadas em `data/descartados/rejeicoes.csv` com o motivo.
- **Análise (Fase 3)** — `notebooks/3_analise.ipynb`: em construção.

```text
projetoavaliativo/
├── sql/
│   └── 0_criar_banco.sql      # database + 8 tabelas (Raw e Silver)
├── src/
│   ├── config.py              # caminhos, .env e parâmetros
│   ├── banco.py               # conexão e utilitários do PostgreSQL
│   ├── 1_extrair.py           # download, ZIP e carga Raw
│   └── 2_transformar.py       # Raw → Silver
├── notebooks/
│   └── 3_analise.ipynb        # perguntas, gráficos e Gold
├── data/                      # CSVs e recusas (fora do Git)
├── _MySQL/ _PostgreSQL/       # material do curso, como veio
├── NOTES.md                   # decisões e aprendizados
├── requirements.txt
└── README.md
```

## Como rodar

Requisitos medidos na máquina onde o pipeline rodou: **Python 3.14**, **PostgreSQL 18**.

```powershell
# 1. ambiente e dependências
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. banco e tabelas
psql -U postgres -f sql/0_criar_banco.sql

# 3. credenciais (o .env fica fora do Git)
Copy-Item .env.example .env
#    preencha POSTGRES_PASSWORD e DRIVE_FILE_ID

# 4. pipeline, na ordem
cd src
python 1_extrair.py
python 2_transformar.py
```

O `1_extrair.py` pula o download se os quatro CSVs já estiverem em
`data/viagens_2025_6meses/` — útil para quem só quer reprocessar.

## 🚀 Convite à interação

**Iniciantes:** este repositório é meu primeiro pipeline Medallion de verdade e foi
construído em passos pequenos, um commit por etapa. Se algo aqui te ajudar, pegue uma
tarefa simples — melhorar uma mensagem de erro, escrever um teste para o conversor de
moeda — e abra um Pull Request. Eu reviso e explico o que mudei.

**Colegas de programação:** se você encontrar um gargalo, uma brecha de segurança ou
discordar de uma decisão de modelagem, abra uma Issue. Principalmente se discordar: as
decisões de `duracao_dias` e `valor_total` estão documentadas no NOTES.md justamente
para serem contestadas.

**Recrutadores e visitantes:** não é tutorial copiado. O código, os erros que encontrei
e o raciocínio estão no histórico de commits e no [NOTES.md](./NOTES.md).

## Transparência e limitações

- **A Fase 3 ainda não existe.** Não há notebook, gráfico nem camada Gold neste
  repositório ainda; o README não vai fingir o contrário.
- **O download automático depende do `DRIVE_FILE_ID`**, que ainda não foi configurado.
  Sem ele, o script usa os CSVs já extraídos localmente.
- **A contagem inclusiva** de `duracao_dias` (`fim − início + 1`) é a escolha atual, mas
  precisa ser confirmada com o docente.
- **55 datas de fim estão em 2026** numa base de jan–jun/2025. São prováveis erros de
  digitação na fonte; a viagem entra na Silver, mas o caso é registrado.
- **A camada Raw não tem constraint por exigência do enunciado**, então ela aceita
  qualquer texto — a validação mora toda na Silver.

## Tags sugeridas

```text
python
postgresql
medallion-architecture
data-engineering
etl-pipeline
dados-abertos
loop-engineering
```
