"""Conexão e inicialização do banco SQLite."""

import sqlite3
from pathlib import Path

import click
from flask import current_app, g


def get_db():
    """Reutiliza uma conexão SQLite durante cada contexto da aplicação."""
    if "db" not in g:
        caminho = Path(current_app.config["DATABASE"])
        caminho.parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(caminho)
        g.db.row_factory = sqlite3.Row

    return g.db


def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with current_app.open_resource("schema.sql") as arquivo:
        db.executescript(arquivo.read().decode("utf-8"))
    db.commit()


@click.command("init-db")
def init_db_command():
    """Cria a tabela de chamados sem apagar registros existentes."""
    init_db()
    click.echo("Banco de dados inicializado.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
