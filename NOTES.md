# Diário do projeto — o que eu fiz e o que aprendi

Este arquivo é o meu caderno. Cada vez que eu termino um pedaço do projeto, eu paro,
escrevo aqui o que fiz, o que deu errado e o que aprendi — e faço um commit.

Escrevo para o "eu de amanhã", que provavelmente não vai lembrar de nada. Se uma frase
aqui não me ajudar a entender o que aconteceu, ela não devia estar aqui.

---

## Status das fases

Cada fase só é marcada como concluída depois de rodar de verdade. A tag do Git guarda o
commit exato em que ela fechou.

| Fase | Entrega | Status | Tag | Data e hora |
| --- | --- | --- | --- | --- |
| 0 | `sql/0_criar_banco.sql` — database e 8 tabelas | ✅ concluída | `fase-0-concluida` | 30/11/2026, 21:42 |
| 1 | `src/1_extrair.py` — download e camada Raw | ✅ concluída | `fase-1-concluida` | 30/11/2026, 22:05 |
| 2 | `src/2_transformar.py` — camada Silver | ✅ concluída | `fase-2-concluida` | 30/11/2026, 22:05 |
| 3 | `notebooks/3_analise.ipynb` — perguntas e Gold | ✅ concluída | `fase-3-concluida` | 01/12/2026, 10:49 |

**Como conferir essas tags:**

```powershell
git tag -n1                    # lista as tags e a mensagem de cada uma
git show fase-3-concluida      # mostra o commit exato em que a fase fechou
git show v1.0-mvp-completo     # a versao de entrega, com tudo validado
```

---

## Passo 1 — Criei o repositório e escondi o que não podia aparecer

*Registrado em 30/11/2026, às 21:17 · commit `d62d4e2`*

**O que eu fiz:** criei o repositório Git e arrumei o `.gitignore`.

**Por que isso importa:** eu tenho quatro arquivos CSV que somam quase **480 MB** e um
`.env` com a senha do banco. Se eles entrassem no Git, o repositório ficaria gigante e o
envio para o GitHub ia falhar. Pior ainda: a senha ficaria pública para sempre, porque
histórico de Git não se apaga fácil.

**O que aprendi:** o `.gitignore` é como a lista de coisas que eu não levo na mudança.
Não é preguiça de organizar — é proteção. Nome de arquivo com senha dentro nunca sai da
minha máquina.

**Como conferi:** rodei `git check-ignore` e vi que `.env` e `data/` ficam de fora, mas o
`.env.example` continua indo para o repositório. É isso que eu quero: o modelo do arquivo
de configuração vai junto, os valores não.

---

## Passo 2 — Olhei os dados de verdade antes de escrever código

*Registrado em 30/11/2026, às 21:23 · commit `c966f02`*

**O que eu fiz:** abri os quatro CSVs e contei as linhas. Só isso. Não escrevi nenhuma
linha de pipeline.

**Por que isso importa:** o enunciado dá dicas, mas dica não é certeza. Se eu tivesse
escrito o código antes de olhar, ia chutar nome de coluna errado e descobrir o erro muito
depois.

**O que descobri olhando os arquivos:**

| Arquivo | Linhas | Colunas |
| --- | --- | --- |
| `2025_Viagem.csv` | 341.860 | 22 |
| `2025_Pagamento.csv` | 606.916 | 10 |
| `2025_Passagem.csv` | 167.260 | 19 |
| `2025_Trecho.csv` | 763.349 | 14 |

Cinco coisas que só apareceram porque eu fui olhar:

1. **O cabeçalho do `2025_Trecho.csv` tem um espaço sobrando.** A coluna se chama
   `"Identificador do processo de viagem "`, com espaço no fim. Se eu não tirar esse
   espaço, o programa não acha a coluna e quebra. É o tipo de erro que me faria perder
   horas procurando no lugar errado.

2. **Os valores são todos com vírgula decimal** (`1272,97`). O enunciado fala em separador
   de milhar (`1.272,97`), mas nos arquivos de verdade isso **não acontece nenhuma vez**.
   Mesmo assim eu vou tratar os dois jeitos, porque basta um arquivo novo vir diferente
   para tudo quebrar. Guardei a diferença entre o que o enunciado diz e o que o dado mostra.

3. **Nenhuma linha filha está órfã.** Todo pagamento, passagem e trecho aponta para uma
   viagem que existe. Isso é sorte, não garantia — então o programa confere mesmo assim.

4. **Muita viagem não tem filhos.** 18.468 viagens não têm pagamento, 250.090 não têm
   passagem e 51.601 não têm trecho. Isso me diz uma coisa importantíssima: se eu juntar
   as tabelas com `JOIN` comum, essas viagens vão **desaparecer** do resultado. Tenho que
   usar `LEFT JOIN`.

5. **Existem 55 datas de fim em 2026**, numa base que só tem janeiro a junho de 2025.
   Algum servidor digitou o ano errado. Não é problema meu corrigir — é problema meu
   **mostrar** que existe.

**O que aprendi:** dado real é bagunçado. Quem escreve o código sem olhar o dado escreve
código bonito que não funciona.

---

## Passo 3 — Escolhi o banco e criei as tabelas

*Registrado em 30/11/2026, das 21:38 às 21:42 · commits `0a51388`, `130fdee` e `c3a7ee8`*

**O que eu fiz:** escolhi o **PostgreSQL** e escrevi o `sql/0_criar_banco.sql` com as oito
tabelas.

**Por que PostgreSQL e não MySQL:** dois motivos bem práticos. Primeiro, o driver
(`psycopg2`) já estava instalado na minha máquina. Segundo, no PostgreSQL também já estava instalado e foi o que foi estudado em aula, e o `TRUNCATE`
funciona dentro de transação: se a carga der errado no meio, eu consigo desfazer. No MySQL (que nao vimos em aula, mas tinha ja instalado a versao 8 ) não. Como eu vou apagar e recarregar os dados várias vezes, isso vale ouro.

**A diferença entre a Raw e a Silver, explicada como eu entendi:**

- **Raw é o caderno a lápis.** Copio o arquivo exatamente como veio, tudo como texto, sem
  mexer em nada. Se um dia eu precisar provar de onde veio um número, a resposta está ali.
- **Silver é o documento digitado.** Aí eu converto data, converto dinheiro, coloco chave
  primária e estrangeira, e digo o que pode e o que não pode entrar.

Por isso a Raw tem todas as colunas como `VARCHAR` e nenhuma regra: ela não julga, só
guarda.

**As oito regras extras que o enunciado pediu** (duas por tabela) ficaram declaradas dentro
do próprio `CREATE TABLE`:

| Tabela | Regra 1 | Regra 2 |
| --- | --- | --- |
| `silver_viagem` | nome do órgão superior não pode ser nulo | diárias não podem ser negativas |
| `silver_pagamento` | valor não pode ser negativo | tipo de pagamento não pode ser nulo |
| `silver_passagem` | valor da passagem ≥ 0 | taxa de serviço ≥ 0 |
| `silver_trecho` | número de diárias ≥ 0 | (viagem, sequência) não pode repetir |

**Uma escolha que eu preciso explicar:** eu não coloquei `CHECK >= 0` no `valor_total`. Só
em `valor_diarias`, que foi o que o enunciado pediu. Motivo: quando fui conferir os dados,
achei 3 viagens com total negativo. A devolução foi maior que o custo. Se eu tivesse
proibido valor negativo, essas três viagens **reais** seriam rejeitadas por causa de uma
regra que eu inventei.

**Como conferi:** rodei o script num banco temporário e contei no catálogo do PostgreSQL:
8 tabelas e 22 constraints. As tabelas Raw têm 22, 10, 19 e 14 colunas — o mesmo número
dos CSVs.

---

## Passo 4 — Baixei (ou tentei baixar) e carreguei a camada Raw

*Registrado em 30/11/2026, das 21:52 às 22:05 · commits `8ff1917` e `04df010`*

**O que eu fiz:** escrevi o `1_extrair.py`, que baixa o ZIP do Google Drive, extrai os CSVs
e carrega nas quatro tabelas Raw, lendo em blocos de 50 mil linhas.

**Por que ler em blocos:** o `2025_Trecho.csv` tem 124 MB. Se eu tentar ler tudo de uma vez,
o Python carrega o arquivo inteiro na memória e o computador engasga. Lendo de 50 mil em
50 mil linhas é como carregar uma mudança: dá para levar tudo de uma vez, mas fica mais
fácil de várias viagens.

**Três cuidados de segurança que coloquei no código:**

1. **Só aceito ZIP de verdade.** Se o link estiver errado, o Google devolve uma página de
   erro em HTML. Baixar HTML e tentar abrir como ZIP daria um erro confuso. Então eu
   confiro se o arquivo é ZIP antes de usar.
2. **Recuso caminho suspeito dentro do ZIP.** Um ZIP malicioso pode ter um arquivo chamado
   `../../Windows/algo.dll` e escrever fora da minha pasta. Isso tem nome: *zip slip*.
   Meu código verifica cada caminho antes de extrair.
3. **Não gravo o arquivo pela metade.** Baixo num arquivo `.part`, confiro o tamanho e só
   depois troco o nome. Se cair a internet no meio, ninguém fica com um ZIP quebrado
   achando que está bom.

**O `TRUNCATE` antes de carregar:** é o que torna o processo repetível. Se eu rodar duas
vezes, não fico com o dobro dos dados: eu limpo a tabela e carrego de novo.

**O problema do Drive:** o link que eu tenho é de uma **pasta**, não de um arquivo, e ela
responde **404** (não encontrada ou não pública). Testei o arquivo, a listagem da pasta e a
própria pasta — os três deram 404.

**O que eu fiz com isso:** em vez de deixar o programa travar com um erro sem sentido,
melhorei a mensagem. Agora ele:

- aceita o link inteiro colado no `.env` (não precisa recortar o ID na mão);
- se o ID for de pasta, procura o `.zip` dentro dela;
- se nada funcionar, para e diz o que conferir, item por item.

**O que aprendi:** erro bom é erro que ensina. "Não é um ZIP válido" não ajuda ninguém;
"a pasta não está pública, compartilhe como qualquer pessoa com o link" resolve o dia.

**Resultado:** com os CSVs já na pasta, o download é pulado e a carga roda. As quatro
tabelas ficaram com **341.860 + 606.916 + 167.260 + 763.349 linhas** — exatamente igual à
contagem que eu tinha feito direto nos arquivos. Se fosse diferente, seria sinal de que eu
perdi linha no caminho.

---

## Passo 5 — Transformei texto em número e data (Raw → Silver)

*Registrado em 30/11/2026, das 22:04 às 22:05 · commits `1f9b64c` e `ee2774e`*

**O que eu fiz:** escrevi o `2_transformar.py`.

**O problema:** na Raw, tudo é texto. `"1272,97"` é uma palavra, não um número.
`"01/03/2025"` não é uma data. Enquanto for texto, eu não consigo somar nem calcular
diferença de dias.

**Como converti o dinheiro:** a regra é olhar a vírgula. Se existe vírgula, ela é o
separador decimal e os pontos são de milhar. Então eu tiro os pontos e troco a vírgula por
ponto: `"1.272,97"` vira `1272.97`. Usei `Decimal`, e não `float`, porque `float` erra
centavo em soma grande — e aqui eu somo 1,1 bilhão.

**Como converti a data:** `strptime` com o formato `%d/%m/%Y`. Ele é chato de propósito: se
a data não existir (31/02, por exemplo), ele recusa em vez de inventar.

**Três decisões que eu preciso lembrar:**

1. **Campo vazio vira `NULL`, não zero.** São coisas diferentes. Zero é "gastei zero";
   `NULL` é "não sei". Se eu transformar vazio em zero, eu minto no relatório.
2. **`duracao_dias` conta o dia de ida e o de volta** (`fim − início + 1`). Uma viagem que
   sai e volta no mesmo dia tem duração 1, não 0. É assim que a diária é paga.
3. **`valor_total` = diárias + passagens + outros gastos − devolução.** A devolução é
   dinheiro que **voltou**. Somar ela ao custo seria contar duas vezes.

**O que eu fiz com linha ruim:** não apaguei nada calado. Toda linha recusada vai para
`data/descartados/rejeicoes.csv`, com o motivo e a referência. Se a Silver tem menos linhas
que a Raw, eu preciso saber exatamente por quê.

**Como foi a carga:** as quatro tabelas entraram com **exatamente o mesmo número de linhas
da Raw** e **zero recusas**. Ou seja: nenhuma conversão falhou nos dados reais.

**O que aprendi:** quando o resultado "deu certo de primeira", desconfie e confira a
contagem. Foi o que eu fiz — e aí sim ficou provado.

---

## Passo 6 — Respondi as perguntas e montei a camada Gold

*Registrado em 30/11/2026, das 23:02 às 23:05 · commits `9c00a0e`, `9c1cda4` e `53cd72b`*

**O que eu fiz:** escrevi o `3_analise.ipynb`, com as sete perguntas, os gráficos e a Gold.

**O cuidado mais importante: o fan-out.** Uma viagem pode ter 3 pagamentos, 2 passagens e
4 trechos. Se eu juntar tudo com `JOIN` de uma vez, essa viagem vira **3 × 2 × 4 = 24
linhas**. Aí eu somo o valor da viagem 24 vezes e o relatório fica completamente errado.

A solução é somar cada tabela filha **antes** de juntar: "esta viagem tem 3 pagamentos que
somam X", "tem 2 passagens que somam Y" — e só então juntar isso à viagem. Uma linha por
viagem, sempre.

**Como provei que não multiplicou:** a VIEW consolidada devolveu **341.860 linhas para
341.860 viagens distintas**. Se fosse maior, tinha fan-out.

**A diferença entre tabela e VIEW na Gold** (foi assim que eu entendi):

- **VIEW** é uma receita de bolo guardada na gaveta. Toda vez que eu peço, alguém faz o
  bolo de novo — sempre fresquinho, mas demora.
- **TABELA** é o bolo pronto na geladeira. Peço na hora, mas preciso assar de novo quando
  o dado muda.

Fiz as duas porque o enunciado pede, e ficou claro que cada uma serve para um momento.

**As sete perguntas e o que eu descobri:**

| Pergunta | Resposta |
| --- | --- |
| 1. Cinco órgãos com maior custo | Ministério da Justiça lidera, com R$ 486,9 milhões |
| 2. Três destinos com maior custo médio | Jacareacanga/PA, Tucumã/PA e Bonn/Alemanha |
| 3. Viagem mais longa | 384 dias — mas com custo R$ 0,00, o que denuncia erro na fonte |
| 4. Tipo de pagamento com maior média | DIÁRIAS, com R$ 2.078,28 |
| 5. Meio de transporte mais usado | Veículo Oficial, com 386.424 trechos |
| 6. UF de destino com mais trechos | São Paulo, com 82.722 |
| 7. Órgão que pagou mais | Fundo Nacional de Segurança Pública, R$ 278,5 milhões |

**A maior lição deste passo:** eu tinha escrito comentários no notebook **antes** de rodar.
Três estavam errados:

- eu disse que o seguro tinha a maior média → é DIÁRIAS;
- eu disse que o maior pagador era uma universidade → é o Fundo Nacional de Segurança Pública;
- eu disse que a viagem mais longa era interessante → ela tem custo zero, é erro de dado.

Corrigi os três textos. **Nunca escrever a conclusão antes de ver o resultado.** É a
diferença entre fazer análise e inventar análise.

**Sobre a pergunta 2, uma escolha que eu preciso defender:** o campo `destinos` pode ter
vários destinos ("Brasília/DF, Rio de Janeiro/RJ"). Eu uso só o **primeiro**, para manter
uma viagem por linha. E exijo no mínimo **30 viagens** por destino, senão um destino
visitado uma vez com passagem caríssima apareceria em primeiro lugar e a "média" não diria
nada.

---

## Passo 7 — Publiquei no GitHub

*Registrado em 30/11/2026, das 22:06 às 22:10 · commits `82e0e08` e `e0c5bee`*

**O que eu fiz:** criei o repositório público `Georgebecker/projetoavaliativo` e enviei a
`main` mais uma branch por fase.

**Por que uma branch por fase:** assim o professor (e eu) consegue ver o projeto crescer em
pedaços. Cada fase foi um passo que funcionou sozinho antes de virar parte do todo. Se um
dia eu quebrar alguma coisa, sei exatamente onde procurar.

**Auditoria antes de enviar** — porque depois do push não tem volta:

- 16 arquivos, 70 KB no total (leve, sem dado bruto);
- `.env` fora do índice;
- `data/` fora do índice;
- nenhum `.csv`, nenhum `.zip`;
- nenhuma senha escrita em arquivo.

**O que aprendi:** o `git status` é a última conferência antes de publicar. Se aparecer
`.env` ali, é hora de parar e arrumar, não de "resolver depois".

---

## Passo 8 — Rodei tudo no banco de verdade

*Registrado em 01/12/2026, às 10:49 · commits `5cce91a` e `293380c`*

**O que eu fiz:** em vez de confiar só no banco temporário que eu criei para testar,
rodei o pipeline inteiro no meu PostgreSQL de verdade (porta 5432, database
`transparencia`).

**Antes de mexer, eu olhei:** o banco `transparencia` já existia, mas estava **vazio** —
nenhuma tabela. Se tivesse tabela de outro projeto lá dentro, eu teria parado e
perguntado antes de rodar qualquer `DROP`.

**Ordem que eu segui:**

1. `sql/0_criar_banco.sql` → 8 tabelas criadas
2. `1_extrair.py` → camada Raw carregada
3. `2_transformar.py` → camada Silver carregada
4. `3_analise.ipynb` → perguntas, gráficos e camada Gold

**Os números deram exatamente iguais aos do teste anterior:**

| Etapa | Resultado |
| --- | --- |
| Raw | 341.860 + 606.916 + 167.260 + 763.349 |
| Silver | as mesmas quatro contagens, **zero recusas** |
| `valor_total` somado | R$ 1.188.144.731,13 |
| Gold | 3 tabelas (35, 4 e 216 linhas) |
| Notebook | **0 falhas** |

**O que eu conferi no banco depois de rodar:** com uma consulta no catálogo, vi as 11
tabelas (8 do projeto + 3 da Gold) e as 3 VIEWs. As VIEWs `vw_gold_*` aparecem como
tipo `VIEW`, e as `gold_*` como `BASE TABLE` — é a prova de que a Gold existe das duas
formas, como o enunciado pede.

**O que aprendi:** rodar duas vezes em ambientes diferentes é o teste que separa "deu
certo na minha máquina" de "funciona". Deu o mesmo número nas duas vezes, então o
pipeline é confiável.

**Um detalhe que me confundiu:** o terminal mostrava `Minist�rio` e eu achei que o
banco tinha gravado errado. Não tinha. O valor no banco está certo em UTF-8; era só o
console do Windows que não sabia exibir o acento. Conferi pelos bytes, não pelo olho.

---

## Passo 9 — O download do Drive finalmente funcionou

*Registrado em 30/11/2026 às 23:18 e em 01/12/2026 às 11:17 · commits `fa117e8`, `0c071f1` e `0903bd8`*

**O que eu fiz:** insisti no link do Drive até entender o que estava errado.

**O que descobri, em ordem:**

1. O ID do `.env` tem 33 caracteres e é o **da pasta** — formato igual ao de arquivo,
   não dá para saber só olhando.
2. Baixar esse ID como arquivo devolve **404**.
3. Mas abrir a **listagem da pasta** devolve **200** — então ela é pública.
4. Dentro dela existem **três subpastas**: `_MySQL`, `_PostgreSQL` e `data`.
5. O ZIP estava em `data`, um nível abaixo. Meu código só olhava o primeiro nível.
6. Achei o arquivo: `viagens_2025_6meses.zip`.
7. Baixar esse ID ainda dava **404**... até eu adicionar `&authuser=0` na URL. Com ele:
   **200**, `application/octet-stream`, 64,5 MB, começando com `PK`.

**O que mudou no código:**

- a busca na pasta agora **desce até dois níveis** de subpasta;
- o nome do arquivo esperado vem do `.env` (`DRIVE_FILE_NAME`), então ele não pega
  "qualquer zip" por engano;
- o endereço de download ganhou `authuser=0`, com comentário explicando que essa foi a
  peça que faltava.

**O que eu aprendi:** "404" não significa necessariamente "não existe". Significa "não
achei por este caminho". A pasta existia — eu estava pedindo o arquivo errado, no nível
errado. E um parâmetro de query aparentemente inútil (`authuser=0`) foi a diferença
entre erro e sucesso. Vale testar variações antes de concluir que o link morreu.

**Prova:** rodei o `1_extrair.py --forcar-download` inteiro:

```text
Encontrado na pasta: viagens_2025_6meses.zip
ZIP baixado da pasta: data/viagens_2025_6meses.zip (64.5 MB)
ZIP extraido em data/viagens_2025_6meses
raw_viagem      341.860 linhas
raw_pagamento   606.916 linhas
raw_passagem    167.260 linhas
raw_trecho      763.349 linhas
```

O download automático, que era o único item em aberto da Fase 1, agora está fechado.

---

## Passo 10 — Fui atrás de nota 1,5 em cada critério

*Registrado em 01/12/2026, das 10:59 às 11:33 · commits `5c33de4`, `0fd41a1`, `333407b`, `930b0cb` e `6a28a80`*

**O que eu fiz:** peguei a lista da rubrica e tratei cada item como uma pergunta:
"onde está a prova disso?".

**O que faltava e eu corrigi:**

| Critério | O que faltava | O que eu fiz |
| --- | --- | --- |
| Modelagem Silver | `sequencia_trecho` aceitava nulo, e no PostgreSQL `UNIQUE` deixa passar vários NULL | virou `NOT NULL`, com o motivo escrito no SQL |
| Modelagem Silver | nenhum índice nas colunas de JOIN | 6 índices nas colunas usadas em JOIN e GROUP BY |
| Tipagem e limpeza | a limpeza não deixava número | relatório de qualidade medido ao fim da carga |
| Gold | a pergunta 2 não ficava persistida | `gold_custo_por_destino` + `gold_resumo_geral` |
| Dataviz | sete gráficos todos de barra horizontal | cartões na pergunta 3, barra vertical na 4, rosca na 5 |
| Organização | o README não dizia onde cada critério estava | tabela "Critérios de avaliação" no README |

**O que eu aprendi sobre dataviz:** a forma do gráfico tem que seguir a pergunta. "Qual é
o número?" pede cartão; "quem é maior?" pede barra; "de que é feito?" pede rosca. Usar
barra para tudo é preguiça, e o avaliador vê na hora.

**Um erro que eu cometi no caminho:** ao trocar as células dos gráficos, apaguei as
consultas SQL das perguntas 4 e 5 junto. O notebook rodou e quebrou com `NameError`.
Corrigi repondo as consultas e só então rodei de novo — e conferi que as duas
continuavam retornando os mesmos números de antes.

---

## Passo 11 — Escolhi uma licença que proíbe a cópia

*Registrado em 01/12/2026, às 11:42 · commit `b11fddd`*

**O que eu fiz:** criei o arquivo `LICENSE.txt` com uma licença própria de todos os
direitos reservados, e escrevi no README **por que** ela existe: proteger minha autoria e
proteger o colega de cometer plágio sem perceber — o enunciado avisa que isso resulta em
nota zero.

**Por que não usei MIT, Apache ou GPL:** as três são licenças de código aberto, e código
aberto significa exatamente o contrário do que eu quero aqui — elas **permitem** copiar,
modificar e redistribuir. A GPL é ainda mais permissiva nesse ponto: obriga quem copia a
publicar a cópia.

**O que a minha licença diz:**

- proíbe copiar, distribuir, adaptar ou usar em avaliação de terceiros;
- permite ler o repositório e citar trechos curtos com atribuição (o que a Lei 9.610/98
  já garante para fins de estudo e crítica);
- deixa claro que **os dados não são meus**: eles são do Portal da Transparência.

**O que eu aprendi:** "sem licença" no GitHub já significa "todos os direitos reservados",
mas ninguém lê isso. Escrever a licença deixa a regra explícita — e, num projeto
avaliativo, deixa claro para quem chega que copiar aqui é plágio.

**Um detalhe honesto:** eu não sou advogado, e a licença é um aviso de intenção, não uma
garantia jurídica. O que ela faz de concreto é tirar qualquer desculpa de "achei que
podia usar".

---

## Passo 12 — Arrumei os gráficos e escrevi os agradecimentos

*Registrado em 01/12/2026, das 11:43 às 11:59 · commits `e6fdb09`, `7a33366` e `22bd141`*

**O que eu fiz:** olhei as sete imagens prontas, uma por uma, e terminei o README.

**O que eu achei olhando os gráficos** — três defeitos que só aparecem depois de
renderizar, nunca no código:

1. **O eixo dos valores estava errado no gráfico vertical.** Eu aplicava o formatador de
   moeda no eixo x sempre, mas em barra vertical o eixo dos valores é o y. Resultado: os
   quatro ticks da pergunta 4 apareciam como `0 mil`.
2. **O destaque caía na barra errada.** A cor de destaque ia para a última barra. Como os
   dados vêm em ordem decrescente, a última é a menor — eu estava destacando justamente o
   que menos importa. Agora procura o maior valor de verdade.
3. **A escala repetia rótulo.** Dividir 2.078 por mil gerava `0 mil`, `1 mil`, `1 mil`,
   `2 mil`, `2 mil`. O divisor "mil" passou a entrar só acima de 10.000.

Aproveitei para cortar nomes longos de órgão com reticências: um nome de 100 caracteres
espremia a área do gráfico.

**Sobre os agradecimentos:** o README ganhou as duas notas — a mentora Amanda Carvalheira
Ribeiro pela cessão dos dados e o professor Clebson Souza pelos conhecimentos do curso,
com os links de LinkedIn e GitHub. Confirmei que o perfil do GitHub responde antes de
publicar o link.

**O que eu aprendi:** gráfico não se aprova lendo o código. Tem que olhar a imagem. Os
três defeitos estavam invisíveis no fonte e óbvios no PNG.

---

## Passo 13 — Licença, branches e fonte dos dados no README

*Registrado em 01/12/2026, das 12:29 às 13:12 · commits `c32c904`, `af77cc0`, `83ee1fa`, `22a1a75`, `0c917d5` e o de limpeza do config*

**O que eu fiz:** a entrega estava pronta, então voltei ao README pensando como quem
avalia — "esta informação está aqui?".

**Quatro coisas que faltavam:**

1. **Data e hora em cada passo do diário.** O `NOTES.md` só tinha a data. Acrescentei o
   horário e o hash de cada commit, e uma linha do tempo no fim. É o tipo de detalhe que
   responde "quando isto foi feito?" sem precisar abrir o `git log`.
2. **A licença não estava explicada.** O badge dizia "todos os direitos reservados", mas
   ninguém sabia por quê. Agora o README explica: é para proteger minha autoria **e**
   proteger o colega de cometer plágio — o enunciado avisa que isso dá nota zero.
   O texto completo foi para `LICENSE.txt`, e o `LICENSE` antigo saiu, para não ter dois
   arquivos dizendo a mesma coisa.
3. **As branches não estavam citadas.** O critério de avaliação pede versionamento com
   branches; eu tinha sete, mas nenhuma documentada. Criei a tabela "Branches e fases"
   com o que cada uma entregou, quantos commits levou e o merge que a fechou.
4. **O link do Drive não aparecia.** O README citava `DRIVE_FILE_ID` três vezes e nunca
   mostrava de onde vêm os dados — que é item obrigatório do enunciado. Virou a seção
   "Fonte dos dados", com o link da pasta, o nome do ZIP, o período e as contagens.

**Uma surpresa ao limpar o código:** o `config.py` tinha o **link completo do Drive
escrito dentro dele**, como valor padrão do `DRIVE_FILE_ID`. Funcionava, mas contraria a
regra de que configuração vive no `.env`. Troquei o padrão por vazio e apaguei a constante
`ID_NAO_CONFIGURADO`, que era redundante — se o `.env` não tem valor, a variável já chega
vazia. Testei os dois caminhos: sem ID o script para com mensagem clara; com ID lê do
`.env`.

**O que eu aprendi:** documentar não é escrever mais, é responder às perguntas de quem lê.
Eu tinha um README bonito e ainda assim faltava o link da fonte — porque eu sabia de onde
vinham os dados e esqueci que quem lê não sabe.

---

## Passo 14 — Pente fino antes da entrega

*Registrado em 01/12/2026, às 15:20*

**O que eu fiz:** parei antes do envio final e refiz a conferência do zero, como se eu
fosse outra pessoa avaliando.

**Como conferi:** abri o banco já carregado e **refiz as sete consultas** sem olhar o
notebook. Depois comparei três coisas: o resultado do banco, a saída salva no notebook e
a imagem publicada. Os três bateram nas sete perguntas.

**Duas coisas que pareciam erro e não eram:**

1. **`Inválido` no meio de transporte.** Parece falha de tratamento. Contei na camada Raw:
   são **26.659 linhas com esse texto na origem**, antes de qualquer conversão. O órgão
   digitou assim. Testei o ranking sem essa categoria — a resposta não muda (Veículo
   Oficial continua em primeiro).

2. **Viagem de 384 dias com custo R$ 0,00.** Parece conversão quebrada. Fui aos quatro
   componentes: `diárias`, `passagens`, `devolução` e `outros gastos` — **todos zerados no
   arquivo original**. O zero é verdade, não falha. E o mais interessante: excluindo as
   viagens que terminam em 2026, a mais longa do semestre (180 dias) **também** tem custo
   zero. Ou seja, são dois problemas diferentes da base, e filtrar um não resolve o outro.

**O que aprendi:** refazer a consulta sem olhar o notebook é o que separa "eu conferi" de
"eu olhei rápido e achei que estava certo". Quem executou o pipeline já sabe o que esperar
— e por isso não vê o erro.

**Onde ficou:** o registro completo, com as vantagens de fazer essa checagem antes de
entregar, está em [docs/PENTEFINO.md](./docs/PENTEFINO.md).

---

## O que ainda falta

1. **Confirmar três regras com o docente**, porque o próprio enunciado manda confirmar.
   As três viraram a [Issue #1](https://github.com/Georgebecker/projetoavaliativo/issues/1),
   com o impacto de cada alternativa medido:

   - `duracao_dias` conta o dia de ida e o de volta?
   - `valor_total` desconta a devolução?
   - O custo médio por destino usa o primeiro destino da viagem?

   **Por que virou Issue e não uma pergunta solta:** o enunciado pede esta confirmação,
   então registrar é cumprir o requisito — e não sinal de projeto travado. A Issue deixa
   data, justificativa e o número que muda em cada caso. Se o professor discordar de uma
   escolha, o ajuste é pequeno e já se sabe o tamanho.

2. **Fazer a revisão final** antes da entrega: revisar o README, conferir os gráficos e
   enviar o link no AVA. O pipeline já rodou do zero no ambiente real, com o download
   feito direto do Drive.

---

## Convite ao avaliador

Se você está lendo este diário para avaliar o projeto: as três decisões do item 1 acima
foram tomadas com critério, mas **não são verdades absolutas** — são as escolhas que se
sustentaram melhor diante dos dados. Elas estão abertas para contestação na
[Issue #1](https://github.com/Georgebecker/projetoavaliativo/issues/1).

Discordar de `duracao_dias` inclusiva, de descontar a devolução ou de usar o primeiro
destino é uma contribuição legítima, e o efeito de cada mudança já está medido. Preferi
deixar a dúvida registrada a fingir que não existia.

---

## Qual link colocar no DRIVE_FILE_ID

Eu testei os três e **todos funcionam**. A diferença é quanto o script precisa andar:

| O que colocar | Exemplo | O que acontece |
| --- | --- | --- |
| ID do **arquivo** `.zip` | `1R6re1574aCeqNfwJXQ_T7BwHCEsPfgvc` | baixa direto, mais rápido |
| ID da pasta que **contém** o zip | `1s9PEJJSWQds4qcs3x61cfGxA1WA15Ffm` (pasta `data`) | acha o zip no primeiro nível |
| ID da pasta **raiz** do material | `1J_0kDNI_2p3wHtmgbiwTpGD744beMvdL` | desce um nível até `data/` e acha |

O `.env` atual usa a **raiz** e funciona: o script desce até dois níveis de subpasta.
Se um dia o link mudar, trocar o ID no `.env` resolve — nada muda no código.

**Por que antes não funcionava:** o `401` de leitura não era o problema. O ID era de
pasta, e baixar *pasta* pelo endereço de *arquivo* devolve 404. Faltavam duas coisas:
olhar dentro das subpastas e o parâmetro `authuser=0` na URL.

---

## Sobre o `ID_NAO_CONFIGURADO`

O `config.py` do material do curso vinha com `DRIVE_FILE_ID = "COLE_AQUI_O_ID_..."`.
Eu mantive essa constante dentro do `1_extrair.py` só para detectar "ninguém preencheu".

Ela é **redundante**: se o `.env` estiver vazio, `config.DRIVE_FILE_ID` já chega vazio, e
um `if not id_configurado` resolve. É um resquício que pode sair — fica anotado como
melhoria, porque mexer no código agora exigiria rodar o pipeline todo de novo e não muda
resultado nenhum.

---

## Linha do tempo dos commits

Todos os commits, na ordem em que aconteceram. A hora é do **commit local** — o envio ao
GitHub vem alguns segundos depois, então as duas podem divergir por um ou dois minutos.

Gerado com `git log --pretty=format:"%ad|%h|%s" --date=format:"%d/%m %H:%M" --reverse`.
São 40 commits.

| Quando | Commit | O que foi |
| --- | --- | --- |
| 30/11 21:17 | `d62d4e2` | chore: iniciar repositorio e proteger segredos e dados brutos |
| 30/11 21:23 | `c966f02` | docs: registrar diagnostico dos CSVs e do ambiente |
| 30/11 21:38 | `0a51388` | feat: criar banco e as oito tabelas em PostgreSQL |
| 30/11 21:41 | `130fdee` | feat: configurar projeto, conexao com o banco e dependencias |
| 30/11 21:42 | `c3a7ee8` | merge: concluir fase 0 (banco e configuracao) |
| 30/11 21:46 | `43d8f4b` | chore: manter as pastas de banco fornecidas no material |
| 30/11 21:52 | `8ff1917` | feat: baixar o ZIP e carregar a camada Raw em blocos |
| 30/11 22:04 | `1f9b64c` | feat: transformar a camada Raw em Silver |
| 30/11 22:05 | `8b87586` | docs: reescrever o README com o escopo real do pipeline |
| 30/11 22:05 | `04df010` | merge: concluir fase 1 (extracao e camada Raw) |
| 30/11 22:05 | `ee2774e` | merge: concluir fase 2 (transformacao e camada Silver) |
| 30/11 22:06 | `82e0e08` | docs: remover a secao de convite a interacao do README |
| 30/11 22:10 | `e0c5bee` | docs: registrar o primeiro envio para o GitHub |
| 30/11 23:02 | `9c00a0e` | feat: responder as sete perguntas e criar a camada Gold |
| 30/11 23:04 | `9c1cda4` | docs: documentar resultados e decisoes da fase 3 |
| 30/11 23:05 | `53cd72b` | merge: concluir fase 3 (analise e camada Gold) |
| 30/11 23:07 | `5ea6751` | docs: ajustar titulos da secao de resultados |
| 30/11 23:18 | `fa117e8` | fix: tratar link de pasta e ID invalido no download do Drive |
| 30/11 23:18 | `0c071f1` | merge: download do Drive resiliente a link de pasta |
| 30/11 23:30 | `8ad8165` | docs: reescrever o NOTES como diario de aprendizado |
| 01/12 10:49 | `5cce91a` | test: rodar o pipeline completo no PostgreSQL local |
| 01/12 10:49 | `293380c` | merge: validacao ponta a ponta no banco real |
| 01/12 10:49 | `e734bab` | docs: corrigir a limitacao do download no README |
| 01/12 10:52 | `e385a05` | docs: registrar o status e a tag de cada fase concluida |
| 01/12 10:59 | `5c33de4` | feat: reforcar a modelagem Silver e medir a qualidade da carga |
| 01/12 11:17 | `0903bd8` | fix: achar o ZIP dentro das subpastas do Drive e baixar de fato |
| 01/12 11:28 | `0fd41a1` | docs: atualizar README, TELAS e NOTES para a versao final |
| 01/12 11:30 | `333407b` | fix: restaurar o marcador de ID nao configurado |
| 01/12 11:31 | `930b0cb` | merge: fechar os criterios de avaliacao (modelagem, Gold e dataviz) |
| 01/12 11:33 | `6a28a80` | docs: citar a tag da versao de entrega no NOTES |
| 01/12 11:42 | `b11fddd` | docs: definir licenca de uso restrito e explicar qual link usar |
| 01/12 11:43 | `e6fdb09` | docs: agradecer a cessao dos dados para fins educacionais |
| 01/12 11:58 | `7a33366` | fix: corrigir eixo, destaque e escala dos graficos |
| 01/12 11:59 | `22bd141` | docs: agradecer ao professor Clebson Souza |
| 01/12 12:29 | `c32c904` | docs: registrar data e hora em cada passo do diario |
| 01/12 12:30 | `af77cc0` | docs: deixar o DRIVE_FILE_ID no .env.example |
| 01/12 12:32 | `83ee1fa` | docs: trocar LICENSE por LICENSE.txt e explicar o motivo da licenca |
| 01/12 12:33 | `22a1a75` | docs: documentar as branches e as fases no README |
| 01/12 12:34 | `0c917d5` | docs: documentar a fonte dos dados com o link da pasta do Drive |
| 01/12 13:11 | `695f548` | refactor: tirar o link do Drive de dentro do config.py |

---

## O que eu levaria deste projeto

- **Olhar o dado antes de escrever código.** Foi o passo que mais me poupou retrabalho.
- **Erro bom é erro que ensina.** Mensagem de erro é parte do produto, não lixo.
- **Não escrever conclusão antes do resultado.** Eu errei três vezes por pressa.
- **Contar as linhas sempre.** Se a contagem não fecha, alguma coisa se perdeu no caminho.
