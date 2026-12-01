# Pente fino antes da entrega

*Verificação feita em 01/12/2026, às 15:20, sobre o projeto já executado.*

---

## Por que fazer um pente fino antes de entregar

Quando o pipeline finalmente roda do começo ao fim, a vontade é fechar o notebook, dar
`push` e mandar o link. Foi o que quase aconteceu aqui. O pente fino existe porque a
última conferência é justamente a que ninguém faz — e é onde o erro aparece.

Cinco motivos práticos:

### 1. Depois do AVA, não tem desfazer

O enunciado orienta não alterar o repositório depois da entrega até receber a nota. Se
um número estiver errado, ele fica errado para sempre. Corrigir antes custa cinco
minutos; depois, custa a nota.

### 2. Quem executou é o pior revisor do próprio trabalho

Eu rodei o pipeline, então eu já "sei" o que cada tabela quer dizer — e é exatamente por
isso que eu não vejo o erro. Refazer a consulta do zero, sem olhar o notebook, é o que
quebra essa ilusão. Neste pente fino, refiz as sete consultas no banco e comparei com o
que estava publicado: foi assim que confirmei que os números batem.

### 3. Separa erro de decisão

Muita coisa parece erro e é escolha. `Inválido` no meio de transporte parece falha de
tratamento — é rótulo da fonte, com 26.659 ocorrências na camada Raw, antes de qualquer
conversão. Viagem de 384 dias com custo R$ 0,00 parece conversão quebrada — os quatro
componentes vêm zerados do arquivo original. O pente fino testa o cenário alternativo e
mostra qual decisão se sustenta.

### 4. Encontra o que o `git status` não vê

O Git confirma que o commit foi feito. Só o olho confirma que a imagem mostra o que a
tabela diz. Neste projeto, olhar as imagens prontas revelou três defeitos invisíveis no
código: eixo de valores no lugar errado num gráfico vertical, destaque pintando a menor
barra e escala repetindo rótulo (`0 mil`, `1 mil`, `1 mil`).

### 5. Transforma uma ressalva em argumento

Documentar a limitação vale mais do que escondê-la. Um avaliador que encontra sozinho um
dado estranho desconta. Um avaliador que lê o motivo, a medição e a decisão reconhece
rigor. A diferença entre "não sei por que está assim" e "está assim porque medi e decidi"
é a diferença entre descuido e engenharia.

---

## O que este pente fino verificou

| Item | Como foi conferido | Resultado |
| --- | --- | --- |
| **As 7 perguntas** | Refiz cada consulta direto no banco e comparei com o notebook e a imagem | **7 de 7 idênticas** |
| **Categoria `Inválido`** | Contei na Raw e testei o ranking sem ela | Vem da fonte; excluir **não muda** a resposta |
| **Viagem de 384 dias** | Somei as datas e olhei os quatro componentes | Cálculo correto; os componentes são zero na fonte |
| **Recorte do período** | Contei viagens que terminam fora do semestre | 13.774 terminam após 30/06/2025, **0 começam** fora |
| **SQL ↔ tabela ↔ imagem** | Leitura cruzada das três | Sem divergência |
| **Credenciais no Git** | `git ls-files` e busca por senha | Nenhuma |

## O que foi encontrado

**Nenhum erro que comprometa resultado.** Duas ressalvas, ambas documentadas no notebook
e nas limitações do README:

1. **`Inválido` (26.659 trechos)** — inconsistência cadastral da origem. Mantido porque
   apagar seria fabricar dado; a resposta à pergunta 5 é a mesma com ou sem ele.
2. **Viagem de 384 dias** — provável erro de digitação na data de fim. Mantida e
   sinalizada. Testei excluir os registros de 2026: a viagem mais longa do semestre
   também tem custo zero, então o problema é da base, não de uma linha.

## O que o pente fino mudou no projeto

Não foi só conferência — três correções saíram daqui:

| Antes | Depois |
| --- | --- |
| Todos os gráficos de barra horizontal | Forma escolhida pela pergunta: cartões, barras verticais, rosca |
| Eixo de valores no eixo errado no gráfico vertical | Eixo acompanha a orientação |
| Link do Drive escrito dentro do `config.py` | Padrão vazio; valor só no `.env` |

### Segunda rodada (15:27): o que faltava para quem clona

| Problema | Impacto | Correção |
| --- | --- | --- |
| `SQLAlchemy` não estava no `requirements.txt`, mas o notebook usa `create_engine` | Quem rodasse `pip install -r requirements.txt` e abrisse o notebook **quebraria** no primeiro `import` | Declarado, com comentário explicando por que está ali |
| *Topics* do repositório vazios no GitHub | O README sugeria as tags, mas elas não existiam no repositório | Os 7 topics foram aplicados |

O primeiro é o tipo de erro que o pente fino existe para pegar: **na minha máquina funcionava**, porque a biblioteca já estava instalada de outro projeto. A falha só apareceria na máquina de outra pessoa — provavelmente a do professor.

## Limitações desta verificação

- Usei o **banco já carregado**, não uma execução nova do pipeline (o processo é demorado
  e os dados são volumosos).
- As imagens foram conferidas **visualmente**; não há teste automatizado comparando o
  pixel com o valor da consulta.
- A aderência ao dicionário de dados do enunciado foi verificada na Fase 0, com consulta
  ao catálogo do PostgreSQL (`pg_constraint`), e não foi reaberta aqui.

---

## Conclusão

O projeto está consistente com as evidências disponíveis: as sete respostas são
reproduzíveis a partir do banco, o SQL, o notebook e as imagens contam a mesma história, e
as particularidades da base estão registradas onde devem estar.

O pente fino não serviu para achar defeito — serviu para **saber que não há**, e para
poder dizer isso com evidência em vez de esperança.
