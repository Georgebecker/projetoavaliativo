# Telas e gráficos do projeto

Complemento do [`README.md`](../README.md). O README mostra os cinco gráficos que contam a
história principal; aqui ficam os demais, com a legenda de cada um.

Todos foram gerados pelo `3_analise.ipynb` a partir do banco de dados, não são desenhos
feitos à mão. As cores e os eixos vêm do próprio código; se o dado mudar, a imagem muda.

---

## 3. Viagem de maior duração e seu custo total

![Barras horizontais com as cinco viagens mais longas e a quantidade de dias de cada uma](img/03-duracao-viagens.png)

*As cinco viagens mais longas da base. A primeira tem 384 dias — e custo total de R$ 0,00,
sinal claro de erro na data de fim. Três das cinco terminam em 2026, fora do período
analisado (jan–jun/2025). O dado entra na Silver como está; o alerta fica na leitura.*

## 6. UF de destino com mais trechos

![Barras horizontais com as dez UFs de destino que mais aparecem nos trechos](img/06-trechos-uf-destino.png)

*São Paulo lidera com 82.722 trechos e o Distrito Federal vem logo atrás com 79.962. A
diferença interessante está nas viagens: o DF aparece em 72.297 viagens contra 46.392 de
São Paulo — ou seja, muitas idas e voltas curtas para a capital, contra menos viagens com
mais paradas em São Paulo.*

---

## Como estas imagens foram feitas

O notebook foi executado de ponta a ponta sobre o banco carregado. A função
`grafico_barras` recebe o parâmetro `salvar_em` e grava a figura em `docs/img/` antes de
exibir na tela — o mesmo gráfico que aparece no notebook é o arquivo versionado aqui.

Nenhuma imagem mostra credencial, caminho de usuário ou dado pessoal de terceiro. Os nomes
de viajante que aparecem na base não foram usados em nenhum gráfico.
