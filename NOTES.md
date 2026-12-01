# NOTES — decisões e aprendizados do projeto

Registro cronológico do que foi feito, do que foi medido e do que foi decidido.
Cada entrada corresponde a um commit no repositório.

---

## 30/11/2026 — Passo 1: repositório criado e dados protegidos

**O que aprendi:** `.gitignore` não é burocracia. Os quatro CSVs somam cerca de 480 MB;
se entrassem no Git, o repositório ficaria inutilizável e o push falharia. O `.env` com a
senha do banco também nunca pode ser versionado.

**O que foi feito:** `git init` na branch `main`; `.gitignore` passou a ignorar `.env`,
`data/`, `*.zip`, `*.csv` e lixo de Python. Conferido com `git check-ignore`: `.env` e
`data/` ficam de fora, `.env.example` continua versionado.

---

## 30/11/2026 — Passo 2: diagnóstico do material disponível

Este passo não escreveu código de pipeline: só leu e mediu. Nada aqui é suposição do
enunciado — os números abaixo saíram da leitura real dos arquivos.

### Ambiente confirmado

| Item | Situação |
| --- | --- |
| Python | 3.14.6 |
| Bibliotecas já instaladas | pandas 3.0.3, matplotlib 3.11.2, psycopg2-binary 2.9.13, requests 2.34.2, SQLAlchemy 2.1.4, python-dotenv 1.2.2, tqdm 4.68.3 |
| Biblioteca ausente | `mysql-connector-python` (necessária apenas se o banco escolhido for MySQL) |
| MySQL | serviço `MySQL80` em execução, porta 3306 aberta |
| PostgreSQL | serviço `postgresql-x64-18` em execução, porta 5432 aberta |
| Git | 2.54.0; identidade configurada (Georgebecker) |

### Arquivos encontrados

- Já existem: `config.py` e `banco.py` em **duas versões** (`_MySQL/` e `_PostgreSQL/`),
  `.env.example` na raiz e um em cada pasta de banco, `.gitignore`, `README.md`.
- Ainda **não existem**: `requirements.txt`, `0_criar_banco.sql`, `1_extrair.py`,
  `2_transformar.py`, `3_analise.ipynb`.
- Os quatro CSVs já estão baixados em `data/viagens_2025_6meses/`, mas o download
  automático continua sendo requisito e continua sem `DRIVE_FILE_ID`.

### Medições nos CSVs (leitura integral, sem alterar nada)

| Arquivo | Linhas | Colunas | Viagens distintas |
| --- | --- | --- | --- |
| `2025_Viagem.csv` | 341.860 | 22 | 341.860 (uma linha por viagem) |
| `2025_Pagamento.csv` | 606.916 | 10 | 323.392 |
| `2025_Passagem.csv` | 167.260 | 19 | 91.770 |
| `2025_Trecho.csv` | 763.349 | 14 | 290.259 |

Fatos que mudam decisões de implementação:

1. **Formato dos valores**: todos os campos monetários vêm como `1234,56` (decimal com
   vírgula). Nenhum caso com separador de milhar, nenhum negativo, nenhum vazio. O parser
   ainda precisa tratar milhar — o enunciado pede — mas hoje não há ocorrência real.
2. **Datas**: todas em `DD/MM/AAAA`; nenhuma data de início/fim nula na viagem e nenhum
   caso de fim anterior ao início.
3. **Recorte temporal**: inícios de janeiro a junho de 2025 (26.866 + 44.808 + 63.949 +
   61.391 + 73.372 + 71.474). Existem **55 datas de fim em 2026**, o que sugere erro de
   digitação na fonte — precisa ser medido na Silver e tratado de forma explícita.
4. **Integridade referencial**: nenhuma linha filha órfã. Mas há viagens sem filhos:
   18.468 sem pagamento, 250.090 sem passagem e 51.601 sem trecho. Conclusão prática:
   a Gold **tem** que usar `LEFT JOIN` e nunca somar linhas de tabelas filhas sem
   pré-agregar por `id_viagem`.
5. **`id_viagem`**: sempre 19 caracteres, sem repetição em `2025_Viagem.csv`.
6. **Cabeçalho com espaço sobrando**: `"Identificador do processo de viagem "` no
   `2025_Trecho.csv`. Precisa de `strip()` no nome da coluna, senão o mapeamento falha.
7. **Campos vazios que precisam de regra explícita**: `Cargo` (127.931), `CPF viajante`
   (2.566), `Motivo` (1); códigos de órgão no pagamento (20); UFs de origem/destino na
   passagem (5.196 / 6.243) e no trecho (14.770 / 14.742); `Data da emissão/compra` (664).
8. **Vocabulário real**: `Tipo de pagamento` tem 4 valores (DIÁRIAS, PASSAGEM,
   RESTITUIÇÃO, Serviço correlato: seguro); `Meio de transporte` do trecho tem 8, e um
   deles é literalmente `Inválido` (26.659 linhas); o da passagem tem 3.
9. **Órgãos**: 35 órgãos superiores e 207 órgãos solicitantes na viagem; 216 órgãos
   pagadores no pagamento. São campos diferentes — a pergunta 1 e a pergunta 7 não são
   a mesma coisa.

### Decisões tomadas (o enunciado mandava confirmar; o dono não estava disponível)

| Decisão | Escolha | Motivo |
| --- | --- | --- |
| Banco | PostgreSQL | driver `psycopg2` já instalado e `TRUNCATE` é transacional |
| `duracao_dias` | inclusiva: `data_fim - data_inicio + 1` | conta o dia de ida e o de volta, como se conta diária de viagem |
| `valor_total` | diárias + passagens + outros gastos − devolução | devolução é dinheiro que voltou; somar inflaria o custo |
| Destino da pergunta 2 | primeiro destino do campo `Destinos` da viagem | mantém o grão "uma linha por viagem", sem fan-out |
| Deduplicação | `silver_viagem` por `id_viagem`; `silver_trecho` por `(id_viagem, sequencia_trecho)`; pagamento e passagem **sem** deduplicação artificial | essas duas tabelas não têm chave natural; remover por semelhança apagaria registro legítimo |

### Pendências que continuam abertas

- `DRIVE_FILE_ID` do ZIP no Google Drive (sem ele, `1_extrair.py` só roda se os
  CSVs já estiverem extraídos em `data/viagens_2025_6meses/`).
- Senha do PostgreSQL local (o `psql` responde `no password supplied`): a criação
  do banco no servidor do dono fica pendente até a credencial ir para o `.env`.

---

## 30/11/2026 — Passo 3: primeiro envio para o GitHub

**O que aprendi:** versionar não é só guardar arquivo — é deixar o caminho visível.
Com o histórico publicado, qualquer pessoa consegue ver a ordem em que as coisas
foram construídas, e eu consigo voltar a qualquer ponto se a fase seguinte quebrar
algo. E o `git status` é a última auditoria antes do push: se ele mostrar `.env` ou
`data/`, o envio para.

**O que foi feito:** repositório público `Georgebecker/projetoavaliativo` criado com
`gh repo create`, branch `main` enviada como padrão e as três branches de fase
(`fase-0-banco`, `fase-1-extracao`, `fase-2-silver`) publicadas junto, cada uma com
merge `--no-ff` na `main`.

**Auditoria antes do push:** 16 arquivos rastreados, 69,8 KB no total. `.env` fora do
índice, `data/` fora do índice, nenhum CSV, nenhum ZIP, nenhuma senha.

**O que ficou fora de propósito:** os ~480 MB de CSV e o `.env` com a senha do banco.
Quem clonar o repositório baixa os dados pelo próprio `1_extrair.py`.

---

## 30/11/2026 — Passo 4: pipeline validado de ponta a ponta

**O que aprendi:** rodar de verdade muda tudo. Três afirmações que eu tinha escrito antes
de executar estavam erradas, e só a execução mostrou:

| O que eu suporia | O que os dados disseram |
| --- | --- |
| O seguro é o pagamento de maior valor médio | DIÁRIAS lidera, com R$ 2.078,28 |
| O maior pagador é uma universidade federal | É o Fundo Nacional de Segurança Pública |
| A viagem mais longa é um caso interessante | Tem 384 dias e custo de R$ 0,00 |

**Números medidos nesta execução:**

| Etapa | Resultado |
| --- | --- |
| Raw (as quatro cargas) | 341.860 + 606.916 + 167.260 + 763.349 linhas |
| Silver | as mesmas quatro contagens, **zero linhas recusadas** |
| `valor_total` somado | R$ 1.188.144.731,13 |
| `duracao_dias` | mínimo 1, máximo 384 |
| Gold | 3 tabelas (`gold_custo_por_orgao` 35, `gold_pagamento_por_tipo` 4, `gold_custo_por_orgao_pagador` 216) e 3 VIEWs |
| Notebook | 33 células, 0 falhas na execução |

**Como a validação foi feita:** um cluster PostgreSQL 18 temporário, criado com `initdb`
na pasta de temporários e ouvindo numa porta separada. O `sql/0_criar_banco.sql` rodou
inteiro (8 tabelas, 22 constraints conferidas no catálogo `pg_constraint`), depois o
`1_extrair.py` e o `2_transformar.py`, e por fim o notebook executado pelo `nbclient`.

**Achados que viraram decisão:**

1. **3 viagens têm `valor_total` negativo** (pior caso −R$ 30,27), todas com situação
   "Realizada". Devolução maior que o custo é possível; por isso não existe `CHECK >= 0`
   em `valor_total` — só em `valor_diarias`, como o enunciado pede.
2. **55 viagens têm `data_fim` em 2026**, e a mais longa tem 384 dias com custo R$ 0,00.
   São erros da fonte, não da transformação. A linha entra na Silver; o notebook explica.
3. **O fan-out foi medido, não temido:** `vw_gold_viagem_consolidada` devolve
   341.860 linhas para 341.860 viagens distintas — o JOIN não multiplicou nada.
4. **Acentos estão corretos no banco.** O que aparecia como `Minist�rio` no terminal era
   só o console; o valor gravado é UTF-8 válido (`4d696e697374c3a972696f` = "Ministério").

**Capturas de tela:** a validação rodou sem interface gráfica (headless), então não há
print da tela do notebook. No lugar disso, o próprio notebook exporta os sete gráficos
reais para `docs/img/` — são saídas do código, não reconstruções.

---

## 30/11/2026 — Passo 5: o link do Drive não abre

**O que aconteceu:** o `DRIVE_FILE_ID` do `.env` tem 33 caracteres, o que corresponde ao
**ID da pasta** (`1J_0kDNI_2p3wHtmgbiwTpGD744beMvd`), e não ao ID de um arquivo. Testei
três endereços e todos responderam **404**: o arquivo, a listagem da pasta em
`embeddedfolderview` e a própria pasta em `/drive/folders/`. Ou seja, a pasta **não está
pública** (ou não existe mais com esse ID).

**O que aprendi:** um ID válido em formato não é um ID válido em acesso. O formato de um
ID do Drive é sempre 33 caracteres — pasta e arquivo são indistinguíveis sem consultar.

**O que mudou no código:** o `1_extrair.py` agora

1. aceita o **link inteiro** colado no `.env` e extrai o ID sozinho;
2. se o ID não devolver um ZIP, tenta **procurar o `.zip` dentro daquela pasta**;
3. se nada funcionar, para com uma mensagem que diz o que conferir, em vez de um
   "não é um ZIP válido" sem saída.

**Caminho testado:** o erro real (404) produz a mensagem didática e sai com código 1; e,
com os CSVs já na pasta, o script pula o download e segue para o banco.

**O que falta do dono:** compartilhar a pasta (ou o ZIP) como "qualquer pessoa com o
link". Sem isso, o download automático não tem como funcionar — e o resto do pipeline
continua rodando com os CSVs locais.
