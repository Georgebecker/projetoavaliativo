"""
2_transformar.py
----------------
Segunda etapa do pipeline: le a camada Raw (texto cru, tudo VARCHAR) e grava a
camada Silver (dados tipados, com chave primaria, chave estrangeira e regras de
qualidade).

Analogia: a Raw e o caderno de anotacoes a lapis; a Silver e o documento
digitado e conferido. Se uma linha nao puder ser aproveitada, ela nao some sem
deixar rastro: vai para data/descartados/rejeicoes.csv com o motivo.

Como rodar (de dentro da pasta src):

    python 2_transformar.py
"""

import csv
import logging
import sys
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

import config
from banco import conectar, executar, inserir_em_lote

registrador = logging.getLogger("transformar")

CENTAVO = Decimal("0.01")
ZERO = Decimal("0.00")
LIMITE_REJEICOES_NA_PLANILHA = 5000

# ---------------------------------------------------------------------------
# Nomes das colunas na Raw. Sao os mesmos cabecalhos dos CSVs, por isso tem
# acento e espaco - e por isso todo SELECT aqui usa aspas duplas.
# ---------------------------------------------------------------------------
COLUNAS_VIAGEM = (
    "Identificador do processo de viagem",
    "Número da Proposta (PCDP)",
    "Situação",
    "Viagem Urgente",
    "Código do órgão superior",
    "Nome do órgão superior",
    "Nome",
    "Cargo",
    "Período - Data de início",
    "Período - Data de fim",
    "Destinos",
    "Motivo",
    "Valor diárias",
    "Valor passagens",
    "Valor devolução",
    "Valor outros gastos",
)

COLUNAS_PAGAMENTO = (
    "Identificador do processo de viagem",
    "Número da Proposta (PCDP)",
    "Nome do órgao pagador",
    "Nome da unidade gestora pagadora",
    "Tipo de pagamento",
    "Valor",
)

COLUNAS_PASSAGEM = (
    "Identificador do processo de viagem",
    "Meio de transporte",
    "País - Origem ida",
    "UF - Origem ida",
    "Cidade - Origem ida",
    "País - Destino ida",
    "UF - Destino ida",
    "Cidade - Destino ida",
    "Valor da passagem",
    "Taxa de serviço",
    "Data da emissão/compra",
)

COLUNAS_TRECHO = (
    "Identificador do processo de viagem",
    "Sequência Trecho",
    "Origem - Data",
    "Origem - UF",
    "Origem - Cidade",
    "Destino - Data",
    "Destino - UF",
    "Destino - Cidade",
    "Meio de transporte",
    "Número Diárias",
)


# ---------------------------------------------------------------------------
# Funcoes de conversao (o coracao da transformacao)
# ---------------------------------------------------------------------------
def texto_ou_none(valor):
    """
    Tira espaco das pontas e transforma campo vazio em None.

    Por que None e nao ""? No banco, NULL significa "nao informado" e string
    vazia significa "informado, mas vazio". Sao coisas diferentes, e o enunciado
    pede para nao tratar ausencia como zero.
    """
    if valor is None:
        return None
    limpo = valor.strip()
    return limpo if limpo else None


def converter_moeda(valor):
    """
    Converte texto no padrao brasileiro ('1.272,97') em Decimal('1272.97').

    Regra: se existe virgula, ela e o separador decimal e os pontos sao de
    milhar - por isso os pontos saem antes. Texto vazio vira None; texto que
    nao e numero levanta ValueError, e quem chama registra a rejeicao.
    """
    if valor is None:
        return None
    limpo = valor.replace("R$", "").replace("\xa0", "").replace(" ", "").strip()
    if limpo == "":
        return None
    # Eu entendi a regra: se existe virgula, ela e o separador decimal; os
    # pontos, entao, sao de milhar e precisam sair antes da conversao.
    if "," in limpo:
        limpo = limpo.replace(".", "").replace(",", ".")
    try:
        return Decimal(limpo).quantize(CENTAVO, rounding=ROUND_HALF_UP)
    except InvalidOperation as erro:
        raise ValueError(f"valor monetario invalido: {valor!r}") from erro


def converter_data(valor):
    """
    Converte 'DD/MM/AAAA' em date. Texto vazio vira None.

    Usa strptime de proposito: ele recusa datas impossiveis como 31/02/2025.
    """
    if valor is None:
        return None
    limpo = valor.strip()
    if limpo == "":
        return None
    try:
        return datetime.strptime(limpo, "%d/%m/%Y").date()
    except ValueError as erro:
        raise ValueError(f"data invalida: {valor!r}") from erro


def converter_inteiro(valor):
    """Converte um texto inteiro simples (ex.: sequencia do trecho)."""
    if valor is None:
        return None
    limpo = valor.strip()
    if limpo == "":
        return None
    try:
        return int(limpo)
    except ValueError as erro:
        raise ValueError(f"numero inteiro invalido: {valor!r}") from erro


def calcular_valor_total(diarias, passagens, devolucao, outros):
    """
    Soma o custo da viagem: diarias + passagens + outros gastos - devolucao.

    Componente ausente entra como zero porque, na fonte, ausencia desse campo
    significa "nao houve esse gasto". A devolucao e subtraida porque e dinheiro
    que voltou para o orgao; soma-la inflaria o custo.
    """
    total = ZERO
    for componente in (diarias, passagens, outros):
        if componente is not None:
            total += componente
    if devolucao is not None:
        total -= devolucao
    return total.quantize(CENTAVO)


def calcular_duracao(inicio, fim):
    """
    Duracao em dias, contagem inclusiva: 01/03 a 03/03 = 3 dias.

    Contamos o dia de ida e o de volta porque e assim que a diaria e paga.
    Se faltar uma das datas, devolve None (nao inventa zero).
    """
    if inicio is None or fim is None:
        return None
    dias = (fim - inicio).days
    # Eu entendi: fim antes do inicio e erro de digitacao na fonte. Melhor
    # devolver NULL do que devolver um numero negativo que parece valido.
    if dias < 0:
        return None
    return dias + 1


# ---------------------------------------------------------------------------
# Registro de rejeicoes
# ---------------------------------------------------------------------------
class Rejeicoes:
    """
    Guarda as linhas que nao entraram na Silver, com o motivo.

    O arquivo CSV e um "bilhete de saida" de cada linha recusada: sem ele,
    nao da para explicar por que a Silver tem menos linhas que a Raw.
    """

    def __init__(self):
        self.contagem = Counter()
        self.linhas = []

    def adicionar(self, tabela, motivo, referencia, detalhe=""):
        chave = (tabela, motivo)
        self.contagem[chave] += 1
        if len(self.linhas) < LIMITE_REJEICOES_NA_PLANILHA:
            self.linhas.append(
                {"tabela": tabela, "motivo": motivo, "referencia": referencia, "detalhe": detalhe}
            )

    def total(self):
        return sum(self.contagem.values())

    def salvar(self, pasta):
        pasta.mkdir(parents=True, exist_ok=True)
        caminho = Path(pasta) / "rejeicoes.csv"
        with open(caminho, "w", encoding="utf-8", newline="") as arquivo:
            escritor = csv.DictWriter(
                arquivo, fieldnames=["tabela", "motivo", "referencia", "detalhe"]
            )
            escritor.writeheader()
            escritor.writerows(self.linhas)
        return caminho


# ---------------------------------------------------------------------------
# Leitura da Raw em blocos, sem carregar tudo na memoria
# ---------------------------------------------------------------------------
def ler_em_blocos(conexao, colunas, tabela, tamanho_bloco):
    """
    Le uma tabela Raw e devolve blocos de linhas (listas de tuplas).

    Usa cursor nomeado (server-side): o PostgreSQL manda as linhas aos poucos,
    em vez de montar 763 mil linhas na memoria do Python de uma vez.
    """
    lista_colunas = ", ".join(f'"{nome}"' for nome in colunas)
    sql = f"SELECT {lista_colunas} FROM {tabela}"
    cursor = conexao.cursor(name=f"leitura_{tabela}")
    cursor.itersize = tamanho_bloco
    cursor.execute(sql)

    bloco = []
    for registro in cursor:
        bloco.append(registro)
        if len(bloco) >= tamanho_bloco:
            yield bloco
            bloco = []
    if bloco:
        yield bloco
    cursor.close()


# ---------------------------------------------------------------------------
# Transformacao de cada tabela
# ---------------------------------------------------------------------------
def transformar_viagens(conexao_leitura, conexao_escrita, rejeicoes):
    """Raw -> silver_viagem. Devolve o conjunto de ids que entraram."""
    sql_insert = """
        INSERT INTO silver_viagem (
            id_viagem, num_proposta, situacao, viagem_urgente, cod_orgao_superior,
            nome_orgao_superior, nome_viajante, cargo, data_inicio, data_fim,
            destinos, motivo, valor_diarias, valor_passagens, valor_devolucao,
            valor_outros_gastos, valor_total, duracao_dias
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    ids_validos = set()
    inseridas = 0

    for bloco in ler_em_blocos(
        conexao_leitura, COLUNAS_VIAGEM, "raw_viagem", config.TAMANHO_BLOCO
    ):
        linhas = []
        for registro in bloco:
            dados = dict(zip(COLUNAS_VIAGEM, registro))
            id_viagem = texto_ou_none(dados["Identificador do processo de viagem"])

            if id_viagem is None:
                rejeicoes.adicionar("silver_viagem", "id_viagem vazio", "(sem id)")
                continue
            if id_viagem in ids_validos:
                rejeicoes.adicionar("silver_viagem", "id_viagem repetido", id_viagem)
                continue

            orgao = texto_ou_none(dados["Nome do órgão superior"])
            if orgao is None:
                # nome_orgao_superior e NOT NULL na Silver.
                rejeicoes.adicionar(
                    "silver_viagem", "nome_orgao_superior vazio", id_viagem
                )
                continue

            try:
                data_inicio = converter_data(dados["Período - Data de início"])
                data_fim = converter_data(dados["Período - Data de fim"])
                diarias = converter_moeda(dados["Valor diárias"])
                passagens = converter_moeda(dados["Valor passagens"])
                devolucao = converter_moeda(dados["Valor devolução"])
                outros = converter_moeda(dados["Valor outros gastos"])
            except ValueError as erro:
                rejeicoes.adicionar("silver_viagem", str(erro), id_viagem)
                continue

            if data_inicio and data_fim and data_fim < data_inicio:
                # A linha fica (as tabelas filhas dependem dela), mas a duracao
                # fica NULL e o problema aparece no log.
                registrador.warning(
                    "Viagem %s com data_fim anterior a data_inicio (%s > %s).",
                    id_viagem, data_fim, data_inicio,
                )

            duracao = calcular_duracao(data_inicio, data_fim)
            total = calcular_valor_total(diarias, passagens, devolucao, outros)

            linhas.append(
                (
                    id_viagem,
                    texto_ou_none(dados["Número da Proposta (PCDP)"]),
                    texto_ou_none(dados["Situação"]),
                    texto_ou_none(dados["Viagem Urgente"]),
                    texto_ou_none(dados["Código do órgão superior"]),
                    orgao,
                    texto_ou_none(dados["Nome"]),
                    texto_ou_none(dados["Cargo"]),
                    data_inicio,
                    data_fim,
                    texto_ou_none(dados["Destinos"]),
                    texto_ou_none(dados["Motivo"]),
                    diarias,
                    passagens,
                    devolucao,
                    outros,
                    total,
                    duracao,
                )
            )
            ids_validos.add(id_viagem)

        inserir_em_lote(conexao_escrita, sql_insert, linhas)
        inseridas += len(linhas)
        registrador.debug("silver_viagem: %s linhas", inseridas)

    return ids_validos, inseridas


def transformar_pagamentos(conexao_leitura, conexao_escrita, ids_viagem, rejeicoes):
    """Raw -> silver_pagamento. Nao deduplica: nao existe chave natural aqui."""
    sql_insert = """
        INSERT INTO silver_pagamento (
            id_viagem, num_proposta, nome_orgao_pagador, nome_ug_pagadora,
            tipo_pagamento, valor
        ) VALUES (%s, %s, %s, %s, %s, %s)
    """
    inseridas = 0
    for bloco in ler_em_blocos(
        conexao_leitura, COLUNAS_PAGAMENTO, "raw_pagamento", config.TAMANHO_BLOCO
    ):
        linhas = []
        for registro in bloco:
            dados = dict(zip(COLUNAS_PAGAMENTO, registro))
            id_viagem = texto_ou_none(dados["Identificador do processo de viagem"])

            if id_viagem not in ids_viagem:
                rejeicoes.adicionar(
                    "silver_pagamento",
                    "id_viagem sem correspondencia em silver_viagem",
                    id_viagem or "(sem id)",
                )
                continue

            tipo = texto_ou_none(dados["Tipo de pagamento"])
            if tipo is None:
                # tipo_pagamento e NOT NULL na Silver.
                rejeicoes.adicionar("silver_pagamento", "tipo_pagamento vazio", id_viagem)
                continue

            try:
                valor = converter_moeda(dados["Valor"])
            except ValueError as erro:
                rejeicoes.adicionar("silver_pagamento", str(erro), id_viagem)
                continue

            linhas.append(
                (
                    id_viagem,
                    texto_ou_none(dados["Número da Proposta (PCDP)"]),
                    texto_ou_none(dados["Nome do órgao pagador"]),
                    texto_ou_none(dados["Nome da unidade gestora pagadora"]),
                    tipo,
                    valor,
                )
            )

        inserir_em_lote(conexao_escrita, sql_insert, linhas)
        inseridas += len(linhas)
        registrador.debug("silver_pagamento: %s linhas", inseridas)

    return inseridas


def transformar_passagens(conexao_leitura, conexao_escrita, ids_viagem, rejeicoes):
    """Raw -> silver_passagem. Nao deduplica: nao existe chave natural aqui."""
    sql_insert = """
        INSERT INTO silver_passagem (
            id_viagem, meio_transporte, pais_origem_ida, uf_origem_ida,
            cidade_origem_ida, pais_destino_ida, uf_destino_ida,
            cidade_destino_ida, valor_passagem, taxa_servico, data_emissao
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    inseridas = 0
    for bloco in ler_em_blocos(
        conexao_leitura, COLUNAS_PASSAGEM, "raw_passagem", config.TAMANHO_BLOCO
    ):
        linhas = []
        for registro in bloco:
            dados = dict(zip(COLUNAS_PASSAGEM, registro))
            id_viagem = texto_ou_none(dados["Identificador do processo de viagem"])

            if id_viagem not in ids_viagem:
                rejeicoes.adicionar(
                    "silver_passagem",
                    "id_viagem sem correspondencia em silver_viagem",
                    id_viagem or "(sem id)",
                )
                continue

            try:
                valor = converter_moeda(dados["Valor da passagem"])
                taxa = converter_moeda(dados["Taxa de serviço"])
                data_emissao = converter_data(dados["Data da emissão/compra"])
            except ValueError as erro:
                rejeicoes.adicionar("silver_passagem", str(erro), id_viagem)
                continue

            linhas.append(
                (
                    id_viagem,
                    texto_ou_none(dados["Meio de transporte"]),
                    texto_ou_none(dados["País - Origem ida"]),
                    texto_ou_none(dados["UF - Origem ida"]),
                    texto_ou_none(dados["Cidade - Origem ida"]),
                    texto_ou_none(dados["País - Destino ida"]),
                    texto_ou_none(dados["UF - Destino ida"]),
                    texto_ou_none(dados["Cidade - Destino ida"]),
                    valor,
                    taxa,
                    data_emissao,
                )
            )

        inserir_em_lote(conexao_escrita, sql_insert, linhas)
        inseridas += len(linhas)
        registrador.debug("silver_passagem: %s linhas", inseridas)

    return inseridas


def transformar_trechos(conexao_leitura, conexao_escrita, ids_viagem, rejeicoes):
    """
    Raw -> silver_trecho.

    Deduplicacao: a chave natural do trecho e (id_viagem, sequencia_trecho),
    que tambem e UNIQUE na Silver. Se a sequencia repetir dentro da mesma
    viagem, a segunda ocorrencia e recusada e registrada.
    """
    sql_insert = """
        INSERT INTO silver_trecho (
            id_viagem, sequencia_trecho, origem_data, origem_uf, origem_cidade,
            destino_data, destino_uf, destino_cidade, meio_transporte, numero_diarias
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    vistos = set()
    inseridas = 0
    for bloco in ler_em_blocos(
        conexao_leitura, COLUNAS_TRECHO, "raw_trecho", config.TAMANHO_BLOCO
    ):
        linhas = []
        for registro in bloco:
            dados = dict(zip(COLUNAS_TRECHO, registro))
            id_viagem = texto_ou_none(dados["Identificador do processo de viagem"])

            if id_viagem not in ids_viagem:
                rejeicoes.adicionar(
                    "silver_trecho",
                    "id_viagem sem correspondencia em silver_viagem",
                    id_viagem or "(sem id)",
                )
                continue

            try:
                sequencia = converter_inteiro(dados["Sequência Trecho"])
                origem_data = converter_data(dados["Origem - Data"])
                destino_data = converter_data(dados["Destino - Data"])
                diarias = converter_moeda(dados["Número Diárias"])
            except ValueError as erro:
                rejeicoes.adicionar("silver_trecho", str(erro), id_viagem)
                continue

                if sequencia is None:
                    # sequencia_trecho e NOT NULL na Silver: sem ela a constraint
                    # UNIQUE nao garante nada, porque NULL nao se compara com NULL.
                    rejeicoes.adicionar(
                        "silver_trecho", "sequencia_trecho vazia", id_viagem
                    )
                    continue

            chave = (id_viagem, sequencia)
            if chave in vistos:
                rejeicoes.adicionar(
                    "silver_trecho",
                    "sequencia_trecho repetida na mesma viagem",
                    f"{id_viagem}/seq {sequencia}",
                )
                continue
            vistos.add(chave)

            linhas.append(
                (
                    id_viagem,
                    sequencia,
                    origem_data,
                    texto_ou_none(dados["Origem - UF"]),
                    texto_ou_none(dados["Origem - Cidade"]),
                    destino_data,
                    texto_ou_none(dados["Destino - UF"]),
                    texto_ou_none(dados["Destino - Cidade"]),
                    texto_ou_none(dados["Meio de transporte"]),
                    diarias,
                )
            )

        inserir_em_lote(conexao_escrita, sql_insert, linhas)
        inseridas += len(linhas)
        registrador.debug("silver_trecho: %s linhas", inseridas)

    return inseridas


# ---------------------------------------------------------------------------
# Relatorio de qualidade da carga
# ---------------------------------------------------------------------------
def relatorio_qualidade(conexao, rejeicoes: Rejeicoes) -> None:
    """
    Mostra, no fim da carga, o que ficou nulo, qual o periodo coberto e quais
    valores fogem do esperado.

    Serve para responder a pergunta "a limpeza funcionou?" com numero, e nao com
    impressao. Se um dia a fonte mudar, este relatorio mostra a diferenca.
    """
    consultas = {
        "viagens sem data de inicio": "SELECT COUNT(*) FROM silver_viagem WHERE data_inicio IS NULL",
        "viagens com fim anterior ao inicio": "SELECT COUNT(*) FROM silver_viagem WHERE data_fim < data_inicio",
        "viagens com data de fim fora de 2025": "SELECT COUNT(*) FROM silver_viagem WHERE data_fim > DATE '2025-12-31'",
        "viagens com valor_total negativo": "SELECT COUNT(*) FROM silver_viagem WHERE valor_total < 0",
        "viagens sem cargo informado": "SELECT COUNT(*) FROM silver_viagem WHERE cargo IS NULL",
        "pagamentos sem orgao pagador": "SELECT COUNT(*) FROM silver_pagamento WHERE nome_orgao_pagador IS NULL",
        "passagens sem data de emissao": "SELECT COUNT(*) FROM silver_passagem WHERE data_emissao IS NULL",
        "trechos sem UF de destino": "SELECT COUNT(*) FROM silver_trecho WHERE destino_uf IS NULL",
        "trechos com meio de transporte 'Invalido'": "SELECT COUNT(*) FROM silver_trecho WHERE meio_transporte = 'Inválido'",
    }
    registrador.info("Relatorio de qualidade da camada Silver:")
    with conexao.cursor() as cursor:
        for rotulo, sql in consultas.items():
            cursor.execute(sql)
            registrador.info("  %-45s %s", rotulo, f"{cursor.fetchone()[0]:,}".replace(",", "."))

        cursor.execute("SELECT MIN(data_inicio), MAX(data_fim) FROM silver_viagem")
        inicio, fim = cursor.fetchone()
        registrador.info("  %-45s %s a %s", "periodo coberto", inicio, fim)

        cursor.execute("SELECT MIN(duracao_dias), MAX(duracao_dias) FROM silver_viagem")
        minimo, maximo = cursor.fetchone()
        registrador.info("  %-45s %s a %s dias", "duracao", minimo, maximo)

    registrador.info("  %-45s %s", "linhas recusadas nesta carga", rejeicoes.total())


# ---------------------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------------------
def main() -> int:
    logging.basicConfig(
        level=getattr(logging, config.LOG_NIVEL, logging.INFO),
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%H:%M:%S",
    )

    rejeicoes = Rejeicoes()
    conexao_leitura = None
    conexao_escrita = None

    try:
        conexao_leitura = conectar()
        conexao_escrita = conectar()

        registrador.info("Limpando as quatro tabelas Silver...")
        executar(
            conexao_escrita,
            "TRUNCATE TABLE silver_trecho, silver_passagem, silver_pagamento, "
            "silver_viagem RESTART IDENTITY CASCADE",
        )

        registrador.info("Transformando raw_viagem -> silver_viagem...")
        ids_viagem, total_viagens = transformar_viagens(
            conexao_leitura, conexao_escrita, rejeicoes
        )

        registrador.info("Transformando raw_pagamento -> silver_pagamento...")
        total_pagamentos = transformar_pagamentos(
            conexao_leitura, conexao_escrita, ids_viagem, rejeicoes
        )

        registrador.info("Transformando raw_passagem -> silver_passagem...")
        total_passagens = transformar_passagens(
            conexao_leitura, conexao_escrita, ids_viagem, rejeicoes
        )

        registrador.info("Transformando raw_trecho -> silver_trecho...")
        total_trechos = transformar_trechos(
            conexao_leitura, conexao_escrita, ids_viagem, rejeicoes
        )

    except RuntimeError as erro:
        registrador.error("%s", erro)
        return 1
    except Exception:
        registrador.exception("Erro inesperado durante a transformacao.")
        return 1
    finally:
        for conexao in (conexao_leitura, conexao_escrita):
            if conexao is not None:
                conexao.close()

    caminho_rejeicoes = rejeicoes.salvar(config.PASTA_DESCARTADOS)

    registrador.info("Carga da camada Silver concluida:")
    registrador.info("  silver_viagem    %10s linhas", f"{total_viagens:,}".replace(",", "."))
    registrador.info("  silver_pagamento %10s linhas", f"{total_pagamentos:,}".replace(",", "."))
    registrador.info("  silver_passagem  %10s linhas", f"{total_passagens:,}".replace(",", "."))
    registrador.info("  silver_trecho    %10s linhas", f"{total_trechos:,}".replace(",", "."))

    if rejeicoes.total():
        registrador.warning(
            "%s linhas foram recusadas. Motivos registrados em %s",
            rejeicoes.total(),
            caminho_rejeicoes,
        )
        for (tabela, motivo), quantidade in sorted(rejeicoes.contagem.items()):
            registrador.warning("  %-18s %-45s %s", tabela, motivo, quantidade)
    else:
        registrador.info("Nenhuma linha recusada.")

    try:
        conexao_conferencia = conectar()
        try:
            relatorio_qualidade(conexao_conferencia, rejeicoes)
        finally:
            conexao_conferencia.close()
    except RuntimeError as erro:
        registrador.warning("Nao foi possivel gerar o relatorio de qualidade: %s", erro)

    if min(total_viagens, total_pagamentos, total_passagens, total_trechos) == 0:
        registrador.error("Alguma tabela Silver ficou vazia - a carga nao esta completa.")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
