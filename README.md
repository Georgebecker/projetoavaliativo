# Projeto Avaliativo — Análise de Dados com Python [T7]

![Python](https://img.shields.io/badge/python-3.14-blue)
![PostgreSQL](https://img.shields.io/badge/postgresql-18-336791)
![Licença](https://img.shields.io/badge/licen%C3%A7a-todos%20os%20direitos%20reservados-red)
![Status](https://img.shields.io/badge/status-MVP-brightgreen)

> **Projeto avaliativo.** O código e a análise são de autoria própria e **não podem ser
> copiados** — veja [LICENSE.txt](./LICENSE.txt). Copiar este repositório em outra
> avaliação é plágio e viola a licença.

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
| **Maturidade** | MVP — Fases 0 a 3 escritas e testadas ponta a ponta sobre os dados reais |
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
- **Análise (Fase 3)** — `notebooks/3_analise.ipynb` responde as sete perguntas com
  consulta SQL, tabela e gráfico, e cria a camada Gold: `vw_gold_viagem_consolidada`
  (VIEW com as filhas pré-agregadas por `id_viagem`), 5 tabelas `gold_*` e 3 VIEWs de
  agregação.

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
├── docs/
│   ├── img/                   # os sete gráficos exportados
│   ├── PENTEFINO.md           # verificação final e o que ela encontrou
│   └── TELAS.md               # legenda de cada visualização
├── data/                      # CSVs e recusas (fora do Git)
├── _MySQL/ _PostgreSQL/       # material do curso, como veio
├── LICENSE.txt                # todos os direitos reservados: proíbe cópia
├── NOTES.md                   # diário de decisões e aprendizados
├── requirements.txt
└── README.md
```

## Fonte dos dados

| Campo | Valor |
| --- | --- |
| **Origem** | [Pasta no Google Drive](https://drive.google.com/drive/folders/1J_0kDNI_2p3wHtmgbiwTpGD744beMvdL?usp=sharing) cedida para fins educacionais |
| **Arquivo** | `viagens_2025_6meses.zip` (64,5 MB, dentro da subpasta `data`) |
| **Período** | janeiro a junho de 2025 (seis meses) |
| **Formato** | CSV com separador `;`, encoding `latin-1`, decimal com vírgula, datas `DD/MM/AAAA` |
| **ID no `.env`** | `1J_0kDNI_2p3wHtmgbiwTpGD744beMvdL` — é o ID da **pasta**, e o script acha o ZIP dentro dela |

O ZIP contém quatro arquivos, e cada um vira uma tabela Raw:

| CSV | Linhas | Colunas |
| --- | --- | --- |
| `2025_Viagem.csv` | 341.860 | 22 |
| `2025_Pagamento.csv` | 606.916 | 10 |
| `2025_Passagem.csv` | 167.260 | 19 |
| `2025_Trecho.csv` | 763.349 | 14 |

O download é automático: o `1_extrair.py` lê o `DRIVE_FILE_ID` do `.env`, procura o `.zip`
na pasta (descendo até dois níveis de subpasta) e baixa. A pasta precisa estar
compartilhada como "qualquer pessoa com o link".

## Branches e fases

O projeto foi construído **uma branch por fase**, e cada branch foi fechada com
`git merge --no-ff` na `main` — o merge cria um commit próprio, então o histórico mostra
o ponto exato em que a fase entrou.

| Branch | O que entregou | Commits | Merge na `main` |
| --- | --- | --- | --- |
| `fase-0-banco` | database, as 8 tabelas, `config.py`, `banco.py` e `requirements.txt` | 2 | `c3a7ee8` · 30/11 21:42 |
| `fase-1-extracao` | download do Drive, leitura em blocos e carga Raw | 1 | `04df010` · 30/11 22:05 |
| `fase-1-download-robusto` | link de pasta, busca em subpastas e `authuser=0` | 1 | `0c071f1` · 30/11 23:18 |
| `fase-2-silver` | transformação Raw → Silver e README | 2 | `ee2774e` · 30/11 22:05 |
| `fase-3-gold` | as sete perguntas, os gráficos e a camada Gold | 2 | `53cd72b` · 30/11 23:05 |
| `fase-3-validacao-real` | pipeline rodado no PostgreSQL local | 1 | `293380c` · 01/12 10:49 |
| `criterios-modelagem` | modelagem reforçada, relatório de qualidade, dataviz e docs | 4 | `930b0cb` · 01/12 11:31 |

Todas as branches continuam publicadas no GitHub (sem apagar), então é possível abrir cada
uma e ver a fase isolada: <https://github.com/Georgebecker/projetoavaliativo/branches>

Cada fase também tem uma **tag anotada** apontando para o commit em que fechou:
`fase-0-concluida`, `fase-1-concluida`, `fase-2-concluida`, `fase-3-concluida` e
`v1.0-mvp-completo`.

**Como conferir:**

```powershell
git log --graph --oneline --all     # a árvore completa, com os merges
git branch -r                       # as branches publicadas
git tag -n1                         # as tags e a mensagem de cada uma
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
#    preencha só POSTGRES_PASSWORD; o DRIVE_FILE_ID já vem preenchido
#    (é a pasta pública do enunciado, não é segredo)

# 4. pipeline, na ordem
cd src
python 1_extrair.py
python 2_transformar.py
```

O `1_extrair.py` pula o download se os quatro CSVs já estiverem em
`data/viagens_2025_6meses/` — útil para quem só quer reprocessar. Para forçar o
download de novo, use `python 1_extrair.py --forcar-download`.

O `.env` aceita três formatos em `DRIVE_FILE_ID`: o ID do arquivo, o ID da pasta ou o
link inteiro copiado do navegador. Se for pasta, o script desce até dois níveis de
subpasta para achar o `.zip` — a pasta do enunciado tem os arquivos dentro de `data/`.

## Resultados

O pipeline rodou de ponta a ponta sobre os dados reais: **341.860 viagens**,
**606.916 pagamentos**, **167.260 passagens** e **763.349 trechos**, com **zero linhas
recusadas** na transformação. O custo somado das viagens é **R$ 1.188.144.731,13**.

**Pergunta 1 — cinco órgãos com maior custo total.**

![Barras horizontais com os cinco ministérios de maior custo total de viagens](docs/img/01-custo-por-orgao.png)

*O Ministério da Justiça e Segurança Pública lidera com R$ 486,9 milhões em 75.742
viagens — quase três vezes o segundo colocado.*

**Pergunta 2 — três destinos com maior custo médio por viagem.**

![Barras horizontais com Jacareacanga/PA, Tucumã/PA e Bonn/Alemanha](docs/img/02-custo-medio-destino.png)

*Jacareacanga e Tucumã ficam no Pará, em áreas de difícil acesso na Amazônia; Bonn é o
caso internacional. O ranking exige no mínimo 30 viagens por destino.*

**Pergunta 4 — tipo de pagamento com maior valor médio.**

![Barras horizontais com o valor médio de cada tipo de pagamento](docs/img/04-valor-medio-tipo-pagamento.png)

*DIÁRIAS tem a maior média (R$ 2.078,28) e também 70% de tudo que foi pago.*

**Pergunta 5 — meio de transporte mais usado nos trechos.**

![Barras horizontais com a contagem de trechos por meio de transporte](docs/img/05-trechos-meio-transporte.png)

*Veículo Oficial domina com 386.424 trechos: deslocamento curto não gera passagem, gera
trecho com carro do órgão.*

**Pergunta 7 — órgão que pagou o maior valor total.**

![Barras horizontais com os dez órgãos pagadores de maior valor total](docs/img/07-total-orgao-pagador.png)

*O Fundo Nacional de Segurança Pública pagou R$ 278,5 milhões. Note que ele não é o mesmo
órgão que lidera o custo na pergunta 1: autorizar a viagem e executar o pagamento são
atos diferentes.*

As perguntas 3 (viagem mais longa) e 6 (UF de destino) têm seus gráficos em
[docs/TELAS.md](./docs/TELAS.md), com a explicação de cada um.

## Critérios de avaliação

Onde cada item da rubrica está atendido neste repositório:

| Critério | Onde está a evidência |
| --- | --- |
| **Versionamento com branches e commits** | Uma branch por fase, todas fechadas com merge `--no-ff` (a tabela em [Branches e fases](#branches-e-fases) mostra o que cada uma entregou), 35 commits descritivos e 5 tags. `git log --graph` mostra a construção em pedaços. |
| **Organização dos arquivos** | `sql/`, `src/`, `notebooks/`, `docs/img/`, `requirements.txt`, `.env.example`, `.gitignore`, `NOTES.md`. Nada de arquivo solto na raiz. |
| **Extração e camada Raw** | `src/1_extrair.py`: download do Drive (pasta ou arquivo), ZIP validado, proteção contra *zip slip*, leitura em blocos de 50 mil linhas, `TRUNCATE` antes da carga e erro com saída 1. |
| **Tipagem e limpeza** | `src/2_transformar.py`: moeda brasileira com `Decimal`, datas com `strptime`, vazio → `NULL` (nunca zero), rejeições em `data/descartados/rejeicoes.csv` e relatório de qualidade no fim da carga. |
| **Camada Gold com agregação e JOIN** | `vw_gold_viagem_consolidada` (JOIN com filhas pré-agregadas) + 5 tabelas `gold_*` + 3 VIEWs. O notebook confere que 341.860 viagens continuam sendo 341.860 linhas distintas. |
| **Perguntas de negócio** | As sete perguntas do enunciado, cada uma com consulta SQL, tabela de resultado e leitura crítica no notebook. |
| **Gráficos com dataviz aplicado** | Sete visualizações em `docs/img/`, cada uma com título, eixos nomeados, unidade, valor escrito na marca e R$ na convenção brasileira. Forma escolhida pela pergunta: cartões, barras verticais, rosca com legenda. |
| **Modelagem e camada Silver** | 4 tabelas tipadas, PK, FK, as 8 constraints adicionais, `sequencia_trecho NOT NULL` (justificado) e 6 índices para as colunas usadas nos JOINs. |

A conferência final, com o que foi verificado e o que ela encontrou, está em
[docs/PENTEFINO.md](./docs/PENTEFINO.md).

## Transparência e limitações

- **A Fase 3 depende do banco já carregado**: o notebook assume que o `2_transformar.py`
  rodou e que a Silver tem dados; ele não cria as tabelas.
- **O download automático funciona com a pasta do Drive** desde que ela esteja pública.
  A pasta do enunciado tem três subpastas e o ZIP fica em `data/`; o script desce até
  dois níveis. Se o link mudar, basta atualizar `DRIVE_FILE_ID` no `.env`.
- **A contagem inclusiva** de `duracao_dias` (`fim − início + 1`), a **composição de
  `valor_total`** (que desconta a devolução) e o **critério de destino** da pergunta 2
  (primeiro destino, com piso de 30 viagens) são escolhas declaradas.
- **55 datas de fim estão em 2026** numa base de jan–jun/2025. São prováveis erros de
  digitação na fonte; a viagem entra na Silver, mas o caso é registrado.
- **3 viagens têm `valor_total` negativo** (o pior: −R$ 30,27), porque a devolução superou
  o custo. É dado real, não erro de conversão — por isso não existe `CHECK >= 0` em
  `valor_total`.
- **A camada Raw não tem constraint por exigência do enunciado**, então ela aceita
  qualquer texto — a validação mora toda na Silver.

### Três decisões abertas para validação — sua opinião é bem-vinda

O enunciado pede confirmar algumas regras de negócio antes de considerá-las fechadas. As
três estão implementadas, justificadas e medidas — mas ficam abertas de propósito, para
serem contestadas:

| Regra | Decisão tomada | O que muda se a resposta for outra |
| --- | --- | --- |
| `duracao_dias` | inclusiva (`fim − início + 1`) | todas as viagens perdem 1 dia; a ordem do ranking não muda |
| `valor_total` | diárias + passagens + outros − devolução | total sobe R$ 6.307.679,36 |
| Destino (pergunta 2) | primeiro destino de `destinos`, piso de 30 viagens | a lista do top 3 muda por completo |

**Avaliador, professor ou colega:** se você discorda de alguma destas escolhas, comente na
[Issue #1](https://github.com/Georgebecker/projetoavaliativo/issues/1) — ela existe
exatamente para isso, com o impacto de cada alternativa medido. Discordar é a contribuição
que melhora o trabalho, e as decisões foram registradas no [NOTES.md](./NOTES.md) para
serem revisadas, não para ficarem intocadas.

## Agradecimentos

**Nota de Agradecimento:** Pelos conhecimentos compartilhados neste curso Análise de Dados
com Python [T7] pelo Professor Clebson Souza, que pacientemente nos guiou neste pequeno
trecho desta longa caminhada (SENAI/SC – Programa SCTEC).

- LinkedIn: [clébson-freire](https://www.linkedin.com/in/cl%C3%A9bson-freire-b29669160/)
- GitHub: [ClebsonSouza](https://github.com/ClebsonSouza?tab=repositories)

**Nota de Agradecimento:** Os dados utilizados neste Projeto de análise foram gentilmente
cedidos para fins educacionais pela mentora Amanda Carvalheira Ribeiro, no âmbito do curso
de Análise de Dados com Python (SENAI/SC – Programa SCTEC).

- LinkedIn: [amandacarvalheiraribeiro](https://www.linkedin.com/in/amandacarvalheiraribeiro/)

## Licença

**Todos os Direitos Reservados (All Rights Reserved).**

Copyright © 2026 George Becker (Georgebecker) — Nov/2026

### Por que mudei a licença

Mudei para **me proteger e proteger os colegas**, exatamente como o projeto avaliativo
avisa: o enunciado é explícito ao dizer que *"plágio de soluções da internet ou de
colegas pode resultar em nota zero"*.

A lógica é simples e vale para os dois lados:

- **Protege quem escreveu:** este trabalho é de autoria própria, construído em 34
  commits verificáveis. Copiá-lo apaga a autoria de quem realmente fez.
- **Protege quem copia:** quem entrega uma cópia não é avaliado pelo que aprendeu. A nota
  zero atinge a pessoa errada — e hoje esse tipo de cópia é fácil de detectar.

Por isso a licença não é permissiva. Licenças como MIT ou Apache **permitem** justamente
a cópia que se quer evitar aqui.

### O que é permitido

- **Ler** o repositório pela interface do GitHub.
- **Citar trechos curtos** com atribuição ao autor e link para este repositório, para
  crítica e estudo (Lei 9.610/98, art. 46, III).
- **Aprender** com as decisões documentadas em [NOTES.md](./NOTES.md) e escrever a sua
  própria solução.

### O que não é permitido

Copiar, modificar, distribuir, publicar ou reaproveitar o código em outra avaliação,
portfólio ou produto — no todo ou em parte — sem permissão expressa e por escrito do
autor.

### Sobre os dados

As tabelas da camada Raw **não pertencem a este projeto**: vêm dos dados abertos de
Viagens a Serviço do Governo Federal e foram cedidos para fins educacionais pela mentora
Amanda Carvalheira Ribeiro. Esta licença cobre o código e a análise — não os dados.

O texto completo está em [LICENSE.txt](./LICENSE.txt).

## Tags sugeridas

Estas tags já estão aplicadas como *topics* do repositório:

```text
python
postgresql
medallion-architecture
data-engineering
etl-pipeline
dados-abertos
loop-engineering
```
