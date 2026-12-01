"""
config.py
---------
Este arquivo e o "painel de controle" do pipeline: guarda os caminhos das pastas,
as credenciais do PostgreSQL e os nomes dos arquivos que vamos ler.

Regra de ouro: nenhuma senha fica escrita aqui. Tudo vem do arquivo .env (que
esta no .gitignore) ou de uma variavel de ambiente do Windows. Assim o codigo
pode ir para o GitHub sem vazar credencial.
"""

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Caminhos do projeto
# ---------------------------------------------------------------------------
# PASTA_SRC = .../projetoavaliativo/src (a pasta deste arquivo)
# PASTA_RAIZ = .../projetoavaliativo (a pasta do projeto, um nivel acima)
PASTA_SRC = Path(__file__).resolve().parent
PASTA_RAIZ = PASTA_SRC.parent

# Tudo o que o pipeline cria fica dentro de data/, que o .gitignore ignora:
# sao centenas de MB de CSV e nao faz sentido versionar isso.
PASTA_DADOS = PASTA_RAIZ / "data"
PASTA_CSV = PASTA_DADOS / "viagens_2025_6meses"
ARQUIVO_ZIP = PASTA_DADOS / "viagens_2025_6meses.zip"
PASTA_DESCARTADOS = PASTA_DADOS / "descartados"


# ---------------------------------------------------------------------------
# Leitura simples do arquivo .env (sem biblioteca externa)
# ---------------------------------------------------------------------------
def carregar_env():
    """
    Le o arquivo .env da raiz do projeto e joga as variaveis para os.environ.

    Por que setdefault e nao os.environ[chave] = valor: se a variavel ja existir
    no ambiente do Windows, ela vence. Isso permite trocar a senha sem editar
    arquivo nenhum, e segue a regra do projeto de que o .env nunca guarda a
    unica copia de um segredo.
    """
    arquivo_env = PASTA_RAIZ / ".env"
    if not arquivo_env.exists():
        # Sem .env o programa ainda roda usando os valores padrao abaixo;
        # a conexao so vai falhar se o servidor exigir senha.
        return
    for linha in arquivo_env.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        # ignora linhas vazias e comentarios
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        os.environ.setdefault(chave.strip(), valor.strip())


carregar_env()


# ---------------------------------------------------------------------------
# Credenciais do PostgreSQL (vem do .env)
# ---------------------------------------------------------------------------
# Nenhuma senha esta escrita aqui: todas vem do .env ou da variavel de ambiente.
# O padrao de `password` e vazio de proposito - se faltar, a conexao falha com
# mensagem clara, em vez de usar uma senha que ficou esquecida no codigo.
#
# Isso e o que separa um projeto que pode ser publicado de um que vaza credencial:
# o codigo vai para o GitHub, o .env nao. Senha escrita no codigo entra no
# historico do Git e nao sai mais - e o historico e publico.
#
# O banco escolhido foi o PostgreSQL: o driver psycopg2 ja estava instalado e,
# nele, o TRUNCATE e transacional (da para desfazer uma carga que deu errado).
POSTGRES_CONFIG = {
    "host": os.environ.get("POSTGRES_HOST", "localhost"),
    "port": int(os.environ.get("POSTGRES_PORT", "5432")),
    "user": os.environ.get("POSTGRES_USER", "postgres"),
    "password": os.environ.get("POSTGRES_PASSWORD", ""),
    "dbname": os.environ.get("POSTGRES_DATABASE", "transparencia"),
}


# ---------------------------------------------------------------------------
# O que vamos baixar e processar
# ---------------------------------------------------------------------------
ANO = "2025"

# ---- De onde baixar o .zip ----
# O arquivo (enxuto, so com jan-jun de 2025) fica no Google Drive da escola.
# Como obter: no Drive clique em "Compartilhar" -> "Qualquer pessoa com o link";
# o link fica .../file/d/ESTE_TRECHO_E_O_ID/view -> copie o ID e cole no .env.
#
# POR QUE NAO DEIXAR ENDERECO, ACESSO OU CHAVE ESCRITO NO CODIGO
# ---------------------------------------------------------------
# A tentacao e grande: escrever o link direto aqui "funciona" e o programa roda
# sem configurar nada. Mas isso e uma ma pratica de seguranca, por quatro
# motivos concretos:
#
# 1. CODIGO VAI PARA O GITHUB, E GITHUB TEM MEMORIA.
#    Um valor colado no codigo entra no commit e fica no historico para sempre.
#    Apagar depois nao resolve: o commit antigo continua la, e o valor e
#    recuperavel por qualquer pessoa. Chave exposta e chave queimada - a unica
#    saida e revogar na origem.
#
# 2. O MESMO ARQUIVO VAI PARA MAQUINAS DIFERENTES.
#    Meu computador e a maquina do professor nao tem os mesmos caminhos nem as
#    mesmas credenciais. Se o valor esta no codigo, cada pessoa precisa EDITA-LO
#    para rodar - e ai o arquivo modificado vira conflito no Git, alem de risco
#    de alguem commitar a propria senha sem perceber.
#
# 3. NAO DA PARA SEPARAR O QUE E SEGREDO DO QUE NAO E.
#    O ID desta pasta e publico, mas a senha do banco no mesmo projeto NAO e.
#    Se o padrao aceito e "escreve direto no codigo", uma senha acaba entrando
#    junto, porque a linha fica igual as outras e ninguem repara na revisao.
#
# 4. QUEM LE O CODIGO NAO SABE DE ONDE VEM O VALOR.
#    Com o .env, o valor tem um lugar unico e visivel: o arquivo de configuracao.
#    Ao ver `os.environ.get("DRIVE_FILE_ID")`, qualquer pessoa entende que existe
#    uma configuracao externa - e vai procurar o .env.example para saber o que
#    precisa preencher.
#
# POR ISSO O VALOR MORA NO .env
# -----------------------------
# - O .env esta no .gitignore: o valor nunca entra no repositorio.
# - O .env.example fica versionado, SEM valores secretos, servindo de modelo.
# - O valor pode ser trocado sem tocar em uma linha de codigo.
# - Cada maquina tem o seu .env, com as credenciais dela.
# - Quem clona o projeto sabe que existe algo a configurar.
#
# Regra pratica: se o valor muda de maquina para maquina, ou se expor ele causa
# dano, ele nao pertence ao codigo. Aqui o padrao fica VAZIO de proposito: se o
# .env nao for preenchido, o 1_extrair.py para e explica o que fazer, em vez de
# baixar o arquivo errado em silencio.
DRIVE_FILE_ID = os.environ.get("DRIVE_FILE_ID", "").strip()

# Endereco usado para baixar arquivos grandes do Drive. O "confirm=t" pula a
# tela de aviso de virus que o Google mostra para arquivos com mais de 100 MB.
# O "authuser=0" foi necessario na pratica: sem ele, o mesmo ID respondia 404
# mesmo com a pasta publica; com ele, o download devolve o ZIP.
URL_DOWNLOAD_DRIVE = (
    "https://drive.usercontent.google.com/download"
    "?id={id}&export=download&confirm=t&authuser=0"
)

# Se o dono colar o ID da PASTA (o link do enunciado e de uma pasta), o script
# procura o .zip dentro dela por esta pagina, que e HTML simples e nao exige
# login quando a pasta esta compartilhada como "qualquer pessoa com o link".
URL_LISTAR_PASTA_DRIVE = "https://drive.google.com/embeddedfolderview?id={id}#list"

# Nome do arquivo esperado dentro da pasta. Se ficar vazio, o script aceita o
# primeiro .zip que encontrar.
DRIVE_FILE_NAME = os.environ.get("DRIVE_FILE_NAME", "").strip()

# Tamanho do bloco de leitura/insercao. Ler 200 MB de CSV de uma vez estouraria
# a memoria; por isso lemos em "pedacos" de 50 mil linhas.
TAMANHO_BLOCO = int(os.environ.get("TAMANHO_BLOCO", "50000"))

# Nivel do log: INFO mostra o progresso, WARNING so os problemas.
LOG_NIVEL = os.environ.get("LOG_NIVEL", "INFO").upper()


# ---------------------------------------------------------------------------
# Mapeamento: cada arquivo CSV dentro do .zip -> tabela RAW correspondente
# (o nome do CSV usa o ANO como prefixo, ex.: 2025_Viagem.csv)
# ---------------------------------------------------------------------------
ARQUIVOS = {
    "viagem": {"csv": f"{ANO}_Viagem.csv", "tabela_raw": "raw_viagem"},
    "pagamento": {"csv": f"{ANO}_Pagamento.csv", "tabela_raw": "raw_pagamento"},
    "passagem": {"csv": f"{ANO}_Passagem.csv", "tabela_raw": "raw_passagem"},
    "trecho": {"csv": f"{ANO}_Trecho.csv", "tabela_raw": "raw_trecho"},
}

# Caracteristicas dos arquivos CSV do Portal da Transparencia:
CSV_SEPARADOR = ";"
CSV_ENCODING = "latin-1"  # acentuacao no padrao ISO-8859-1
