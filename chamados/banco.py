"""Conexão com o banco SQLite e criação das tabelas."""

import sqlite3
from pathlib import Path

ARQUIVO_SCHEMA = Path(__file__).with_name("schema.sql")

CATEGORIAS_PADRAO = ["Hardware", "Rede", "Software", "Impressora", "Conta e acesso", "E-mail"]


def conectar(caminho="chamados.db"):
    """Abre o banco e devolve a conexão.

    Use ":memory:" como caminho para um banco temporário (útil nos testes).
    """
    conexao = sqlite3.connect(caminho)
    conexao.row_factory = sqlite3.Row  # permite acessar colunas pelo nome: linha["titulo"]
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


def criar_banco(conexao):
    """Cria as tabelas (apagando as antigas) e cadastra as categorias padrão."""
    conexao.executescript(ARQUIVO_SCHEMA.read_text(encoding="utf-8"))
    conexao.executemany(
        "INSERT INTO categorias (nome) VALUES (?)",
        [(nome,) for nome in CATEGORIAS_PADRAO],
    )
    conexao.commit()


def banco_existe(conexao):
    """Diz se as tabelas já foram criadas."""
    linha = conexao.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'chamados'"
    ).fetchone()
    return linha is not None
