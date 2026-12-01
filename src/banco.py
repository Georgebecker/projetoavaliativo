"""
banco.py
--------
Pequeno atalho para conversar com o PostgreSQL: abrir a conexao, rodar um
comando solto (CREATE, TRUNCATE...) e inserir muitas linhas de uma vez.

A ideia e esconder o "encanamento" do banco aqui, para os scripts de extracao e
transformacao ficarem legiveis.
"""

import psycopg2
from psycopg2 import Error

from config import POSTGRES_CONFIG


def conectar():
    """
    Abre uma conexao com o PostgreSQL (no database configurado no .env).

    Em caso de falha, lanca um RuntimeError com mensagem em portugues dizendo o
    que conferir. Quem chama decide o que fazer com o erro.
    """
    try:
        # Eu entendi: o ** espalha o dicionario como argumentos nomeados
        # (host=, port=, user=, password=, dbname=) de uma vez so.
        return psycopg2.connect(**POSTGRES_CONFIG)
    except Error as erro:
        raise RuntimeError(
            f"Nao foi possivel conectar ao PostgreSQL em "
            f"{POSTGRES_CONFIG['host']}:{POSTGRES_CONFIG['port']} / database "
            f"'{POSTGRES_CONFIG['dbname']}'. Verifique o .env e se voce ja rodou "
            f"o script '0_criar_banco.sql'. Detalhe: {erro}"
        )


def executar(conexao, sql):
    """Executa um comando SQL simples (CREATE, DROP, INSERT...SELECT, etc.)."""
    cursor = conexao.cursor()
    # Eu entendi: o cursor e o "lapis" que escreve no banco. Sem o commit
    # logo abaixo, o que foi escrito nao fica gravado de verdade.
    cursor.execute(sql)
    conexao.commit()
    cursor.close()


def inserir_em_lote(conexao, sql_insert, linhas):
    """
    Insere varias linhas de uma vez (mais rapido que uma a uma).

    'linhas' e uma lista de tuplas e 'sql_insert' usa %s no lugar dos valores.
    O commit acontece a cada bloco: se o processo cair no meio, o que ja foi
    confirmado fica gravado e o TRUNCATE da proxima execucao limpa a tabela.
    """
    if not linhas:
        return
    cursor = conexao.cursor()
    # Eu entendi: executemany manda varias linhas numa viagem so. E por isso
    # que carregar 50 mil linhas por bloco e rapido.
    cursor.executemany(sql_insert, linhas)
    conexao.commit()
    cursor.close()
