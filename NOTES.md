# Diário do projeto — o que eu fiz e o que aprendi

Este arquivo é o meu caderno. Cada vez que eu termino um pedaço do projeto, eu paro,
escrevo aqui o que fiz, o que deu errado e o que aprendi — e faço um commit.

Escrevo para o "eu de amanhã", que provavelmente não vai lembrar de nada. Se uma frase
aqui não me ajudar a entender o que aconteceu, ela não devia estar aqui.

---

## Status das fases

Cada fase só é marcada como concluída depois de rodar de verdade. A tag do Git guarda o
commit exato em que ela fechou.

| Fase | Entrega | Status | Tag | Data |
| --- | --- | --- | --- | --- |
| 0 | `sql/0_criar_banco.sql` — database e 8 tabelas | ✅ concluída | `fase-0-concluida` | 30/11/2026 |
| 1 | `src/1_extrair.py` — download e camada Raw | ✅ concluída | `fase-1-concluida` | 30/11/2026 |
| 2 | `src/2_transformar.py` — camada Silver | ✅ concluída | `fase-2-concluida` | 30/11/2026 |
| 3 | `notebooks/3_analise.ipynb` — perguntas e Gold | ✅ concluída | `fase-3-concluida` | 01/12/2026 |

**Como conferir essas tags:**

```powershell
git tag -n1                    # lista as tags e a mensagem de cada uma
git show fase-3-concluida      # mostra o commit exato em que a fase fechou
git show v1.0-mvp-completo     # a versao de entrega, com tudo validado
```

---

## Passo 1 — Criei o repositório e escondi o que não podia aparecer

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

**O que eu fiz:** criei o arquivo `LICENSE` com uma licença própria de uso restrito.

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

## O que ainda falta

1. **Confirmar três regras com o docente**, porque o próprio enunciado manda confirmar:
   - `duracao_dias` conta o dia de ida e o de volta?
   - `valor_total` desconta a devolução?
   - O custo médio por destino usa o primeiro destino da viagem?

2. **Fazer a revisão final** antes da entrega: revisar o README, conferir os gráficos e
   enviar o link no AVA. O pipeline já rodou do zero no ambiente real, com o download
   feito direto do Drive.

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

## O que eu levaria deste projeto

- **Olhar o dado antes de escrever código.** Foi o passo que mais me poupou retrabalho.
- **Erro bom é erro que ensina.** Mensagem de erro é parte do produto, não lixo.
- **Não escrever conclusão antes do resultado.** Eu errei três vezes por pressa.
- **Contar as linhas sempre.** Se a contagem não fecha, alguma coisa se perdeu no caminho.
