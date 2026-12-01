"""
1_extrair.py
------------
Primeira etapa do pipeline: baixa o ZIP do Google Drive, confere o arquivo e
copia os quatro CSVs para a camada Raw do PostgreSQL.

A camada Raw e o "arquivo do cartorio" do projeto: guarda o texto exatamente
como veio, sem converter data, sem trocar virgula por ponto e sem apagar espaco.
Se a transformacao der errado, sempre da para voltar aqui e refazer.

Como rodar (de dentro da pasta src):

    python 1_extrair.py
    python 1_extrair.py --forcar-download   # baixa o ZIP de novo

Se os quatro CSVs ja estiverem em data/viagens_2025_6meses/, o download e
pulado. Isso permite trabalhar sem o DRIVE_FILE_ID enquanto ele nao chega.
"""

import argparse
import csv
import logging
import sys
import zipfile
from pathlib import Path

import requests

import config
from banco import conectar, executar, inserir_em_lote

registrador = logging.getLogger("extrair")

# Valor que veio no config.py do material base. Se continuar assim, nao ha ID.
ID_NAO_CONFIGURADO = "COLE_AQUI_O_ID_DO_ARQUIVO_NO_DRIVE"


def configurar_log():
    """Deixa o log legivel no terminal: hora, nivel e mensagem."""
    logging.basicConfig(
        level=getattr(logging, config.LOG_NIVEL, logging.INFO),
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%H:%M:%S",
    )


# ---------------------------------------------------------------------------
# Download e extracao
# ---------------------------------------------------------------------------
def baixar_zip(destino: Path) -> Path:
    """
    Baixa o ZIP do Google Drive para 'destino' e devolve o caminho do arquivo.

    Baixa primeiro num arquivo '.part' e so renomeia no fim. Analogia: e como
    assar um bolo e so servir depois de pronto - se faltar ingrediente no meio
    do caminho, ninguem come um bolo pela metade achando que esta bom.
    """
    if not config.DRIVE_FILE_ID or config.DRIVE_FILE_ID == ID_NAO_CONFIGURADO:
        raise RuntimeError(
            "DRIVE_FILE_ID nao configurado. Coloque o ID do ZIP no .env "
            "(DRIVE_FILE_ID=...) ou deixe os quatro CSVs ja extraidos em "
            f"{config.PASTA_CSV}."
        )

    url = config.URL_DOWNLOAD_DRIVE.format(id=config.DRIVE_FILE_ID)
    destino.parent.mkdir(parents=True, exist_ok=True)
    arquivo_parcial = destino.with_name(destino.name + ".part")

    registrador.info("Baixando o ZIP do Google Drive...")
    baixados = 0
    total = 0
    try:
        with requests.get(url, stream=True, timeout=120) as resposta:
            resposta.raise_for_status()
            total = int(resposta.headers.get("Content-Length", 0) or 0)
            with open(arquivo_parcial, "wb") as arquivo:
                for pedaco in resposta.iter_content(chunk_size=1024 * 1024):
                    arquivo.write(pedaco)
                    baixados += len(pedaco)
    except requests.RequestException as erro:
        arquivo_parcial.unlink(missing_ok=True)
        raise RuntimeError(f"Falha ao baixar o ZIP: {erro}") from erro

    if total and baixados != total:
        arquivo_parcial.unlink(missing_ok=True)
        raise RuntimeError(
            f"Download incompleto: chegaram {baixados} de {total} bytes. "
            "Rode o script novamente."
        )

    # Se o ID estiver errado, o Drive devolve uma pagina HTML de erro, nao o ZIP.
    if not zipfile.is_zipfile(arquivo_parcial):
        arquivo_parcial.unlink(missing_ok=True)
        raise RuntimeError(
            "O arquivo baixado nao e um ZIP valido. Confira o DRIVE_FILE_ID e "
            "se o arquivo esta compartilhado como 'qualquer pessoa com o link'."
        )

    arquivo_parcial.replace(destino)
    tamanho_mb = destino.stat().st_size / (1024 * 1024)
    registrador.info("ZIP baixado: %s (%.1f MB)", destino, tamanho_mb)
    return destino


def extrair_zip(arquivo_zip: Path, pasta_destino: Path) -> None:
    """
    Extrai o ZIP dentro de 'pasta_destino'.

    Cada caminho e conferido antes: um ZIP malicioso pode trazer nomes como
    '../../Windows/System32/algo.dll' e escrever fora da pasta. Isso se chama
    'zip slip' e aqui e recusado.
    """
    pasta_destino.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(arquivo_zip) as zip_aberto:
        for membro in zip_aberto.infolist():
            caminho = Path(membro.filename)
            if caminho.is_absolute() or ".." in caminho.parts:
                raise RuntimeError(
                    f"O ZIP tem um caminho suspeito e foi recusado: {membro.filename}"
                )
            if membro.is_dir():
                continue
            zip_aberto.extract(membro, pasta_destino)
    registrador.info("ZIP extraido em %s", pasta_destino)


def localizar_csvs(pasta: Path) -> dict:
    """
    Procura os quatro CSVs dentro de 'pasta' (inclusive em subpastas).

    O ZIP pode vir com os arquivos soltos ou dentro de uma pasta; por isso a
    busca e recursiva. Se faltar algum, o erro diz exatamente qual.
    """
    encontrados = {}
    for chave, info in config.ARQUIVOS.items():
        nome = info["csv"]
        achados = sorted(pasta.rglob(nome))
        if not achados:
            raise RuntimeError(
                f"O arquivo {nome} nao foi encontrado em {pasta}. "
                "Confira o conteudo do ZIP."
            )
        encontrados[nome] = achados[0]
    return encontrados


def csvs_disponiveis() -> bool:
    """Diz se os quatro CSVs ja estao extraidos na pasta de dados."""
    if not config.PASTA_CSV.exists():
        return False
    try:
        localizar_csvs(config.PASTA_CSV)
    except RuntimeError:
        return False
    return True


# ---------------------------------------------------------------------------
# Carga da camada Raw
# ---------------------------------------------------------------------------
def carregar_tabela(conexao, caminho_csv: Path, tabela: str) -> int:
    """
    Copia um CSV para a tabela Raw correspondente e devolve quantas linhas entrou.

    O CSV e lido com o modulo csv do Python, e nao com pandas, de proposito: ele
    entrega cada campo exatamente como esta no arquivo, sem tentar adivinhar
    numero ou data. E a Raw precisa ser copia fiel.
    """
    with open(caminho_csv, encoding=config.CSV_ENCODING, newline="") as arquivo:
        leitor = csv.reader(arquivo, delimiter=config.CSV_SEPARADOR)
        cabecalho = next(leitor)
        # O cabecalho do 2025_Trecho.csv tem um espaco sobrando no primeiro nome.
        colunas = [nome.strip() for nome in cabecalho]

        lista_colunas = ", ".join(f'"{nome}"' for nome in colunas)
        marcadores = ", ".join(["%s"] * len(colunas))
        sql_insert = f"INSERT INTO {tabela} ({lista_colunas}) VALUES ({marcadores})"

        registrador.info("Limpando a tabela %s (TRUNCATE)...", tabela)
        executar(conexao, f"TRUNCATE TABLE {tabela}")

        total = 0
        bloco = []
        for numero_linha, linha in enumerate(leitor, start=2):
            if len(linha) != len(colunas):
                raise RuntimeError(
                    f"{caminho_csv.name}, linha {numero_linha}: o cabecalho tem "
                    f"{len(colunas)} colunas e a linha tem {len(linha)}. "
                    "Arquivo com problema de formato."
                )
            bloco.append(linha)
            if len(bloco) >= config.TAMANHO_BLOCO:
                inserir_em_lote(conexao, sql_insert, bloco)
                total += len(bloco)
                bloco = []
                registrador.debug("%s: %s linhas carregadas", tabela, total)
        if bloco:
            inserir_em_lote(conexao, sql_insert, bloco)
            total += len(bloco)

    return total


# ---------------------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------------------
def main() -> int:
    configurar_log()

    parser = argparse.ArgumentParser(
        description="Baixa o ZIP e carrega os quatro CSVs na camada Raw."
    )
    parser.add_argument(
        "--forcar-download",
        action="store_true",
        help="baixa o ZIP de novo mesmo que os CSVs ja estejam extraidos",
    )
    argumentos = parser.parse_args()

    try:
        if csvs_disponiveis() and not argumentos.forcar_download:
            registrador.info(
                "Os quatro CSVs ja estao em %s; download pulado.", config.PASTA_CSV
            )
        else:
            if argumentos.forcar_download or not config.ARQUIVO_ZIP.exists():
                baixar_zip(config.ARQUIVO_ZIP)
            else:
                registrador.info("Usando o ZIP que ja esta em %s.", config.ARQUIVO_ZIP)
            extrair_zip(config.ARQUIVO_ZIP, config.PASTA_CSV)

        mapa_csv = localizar_csvs(config.PASTA_CSV)

        conexao = conectar()
        try:
            resumo = {}
            for info in config.ARQUIVOS.values():
                caminho = mapa_csv[info["csv"]]
                registrador.info(
                    "Carregando %s em %s...", caminho.name, info["tabela_raw"]
                )
                resumo[info["tabela_raw"]] = carregar_tabela(
                    conexao, caminho, info["tabela_raw"]
                )
        finally:
            conexao.close()

    except RuntimeError as erro:
        registrador.error("%s", erro)
        return 1
    except Exception:
        registrador.exception("Erro inesperado durante a extracao.")
        return 1

    registrador.info("Carga da camada Raw concluida:")
    for tabela, quantidade in resumo.items():
        registrador.info("  %-15s %10s linhas", tabela, f"{quantidade:,}".replace(",", "."))

    vazias = [tabela for tabela, quantidade in resumo.items() if quantidade == 0]
    if vazias:
        registrador.error("Estas tabelas ficaram vazias: %s", ", ".join(vazias))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
