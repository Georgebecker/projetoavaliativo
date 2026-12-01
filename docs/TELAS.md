# Telas e gráficos do projeto

Complemento do [`README.md`](../README.md). O README mostra os cinco gráficos que contam a
história principal; aqui ficam os demais, com a legenda de cada um.

Todos foram gerados pelo `3_analise.ipynb` a partir do banco de dados, não são desenhos
feitos à mão. As cores e os eixos vêm do próprio código; se o dado mudar, a imagem muda.

---

## 3. Viagem de maior duração e seu custo total

![Quatro cartões com duração, custo total, custo médio das cinco mais longas e quantidade de viagens acima de 300 dias](img/03-indicadores-viagem-longa.png)

*A viagem mais longa tem 384 dias — e custo total de R$ 0,00, sinal claro de erro na
data de fim. O enunciado pede "card de indicadores + tabela detalhada" para esta
pergunta, e é o que está aqui: quatro números grandes em vez de um gráfico de barras,
porque a resposta é um valor único, não uma comparação. A tabela com as cinco viagens
mais longas aparece logo abaixo, no notebook.*

## 6. UF de destino com mais trechos

![Barras horizontais com as dez UFs de destino que mais aparecem nos trechos](img/06-trechos-uf-destino.png)

*São Paulo lidera com 82.722 trechos e o Distrito Federal vem logo atrás com 79.962. A
diferença interessante está nas viagens: o DF aparece em 72.297 viagens contra 46.392 de
São Paulo — ou seja, muitas idas e voltas curtas para a capital, contra menos viagens com
mais paradas em São Paulo.*

---

## O que mudou na versão final da dataviz

Três escolhas foram trocadas depois de olhar o resultado renderizado:

| Onde | Antes | Agora | Por quê |
| --- | --- | --- | --- |
| Pergunta 3 | barras com dias | **cartões de indicadores** | a resposta é um número, não uma comparação |
| Pergunta 4 | barras horizontais | **barras verticais** | quatro categorias de nome curto cabem no eixo |
| Pergunta 5 | barras horizontais | **rosca com legenda** | a pergunta é "de que é feito o total?" |

Na rosca, os nomes saíram de cima da fatia e foram para uma legenda ao lado: com oito
categorias, os rótulos se sobrepunham e não dava para ler. Nos gráficos de barra, a maior
barra ganha uma cor diferente — não é enfeite, é o olho indo direto ao ponto.

---

## Como estas imagens foram feitas

O notebook foi executado de ponta a ponta sobre o banco carregado. A função
`grafico_barras` recebe o parâmetro `salvar_em` e grava a figura em `docs/img/` antes de
exibir na tela — o mesmo gráfico que aparece no notebook é o arquivo versionado aqui.

Nenhuma imagem mostra credencial, caminho de usuário ou dado pessoal de terceiro. Os nomes
de viajante que aparecem na base não foram usados em nenhum gráfico.
