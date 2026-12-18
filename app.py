from pathlib import Path
import os

from flask import Flask, jsonify, redirect, request
from flasgger import Swagger

from db import get_db, init_app

app = Flask(__name__)
app.config["DATABASE"] = os.environ.get(
    "CHAMADOS_DATABASE", str(Path(app.instance_path) / "chamados.sqlite")
)

init_app(app)

# Esquemas compartilhados pelas operações documentadas abaixo.
Swagger(
    app,
    config={"specs_route": "/docs/"},
    merge=True,
    template={
        "swagger": "2.0",
        "info": {
            "title": "API de Chamados de Suporte",
            "description": "CRUD de chamados com persistência em SQLite.",
            "version": "1.0.0",
        },
        "definitions": {
            "Cadastro": {
                "type": "object",
                "required": ["titulo", "descricao", "solicitante", "prioridade"],
                "properties": {
                    "titulo": {"type": "string", "minLength": 1, "example": "Sem conexão"},
                    "descricao": {"type": "string", "minLength": 1, "example": "A internet não funciona"},
                    "solicitante": {"type": "string", "minLength": 1, "example": "Maria"},
                    "prioridade": {"type": "string", "minLength": 1, "example": "media"},
                },
            },
            "Atualizacao": {
                "type": "object",
                "required": ["titulo", "descricao", "solicitante", "prioridade", "status"],
                "properties": {
                    "titulo": {"type": "string", "minLength": 1, "example": "Conexão restabelecida"},
                    "descricao": {"type": "string", "minLength": 1, "example": "Roteador configurado"},
                    "solicitante": {"type": "string", "minLength": 1, "example": "Maria"},
                    "prioridade": {"type": "string", "minLength": 1, "example": "baixa"},
                    "status": {"type": "string", "minLength": 1, "example": "resolvido"},
                },
            },
            "Chamado": {
                "type": "object",
                "required": ["id", "titulo", "descricao", "solicitante", "prioridade", "status"],
                "properties": {
                    "id": {"type": "integer", "example": 7},
                    "titulo": {"type": "string", "example": "Sem conexão"},
                    "descricao": {"type": "string", "example": "A internet não funciona"},
                    "solicitante": {"type": "string", "example": "Maria"},
                    "prioridade": {"type": "string", "example": "media"},
                    "status": {"type": "string", "example": "aberto"},
                },
            },
            "Mensagem": {
                "type": "object",
                "required": ["mensagem"],
                "properties": {"mensagem": {"type": "string"}},
            },
        },
    },
)

CAMPOS_CADASTRO = ("titulo", "descricao", "solicitante", "prioridade")
CAMPOS_ATUALIZACAO = (*CAMPOS_CADASTRO, "status")


def validar_dados(dados, campos):
    """Valida o objeto JSON e os campos de texto, como na aula."""
    if not isinstance(dados, dict):
        return "Envie um objeto JSON."

    for campo in campos:
        valor = dados.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            return f"O campo {campo} deve ser preenchido com um texto não vazio."

    return None


def buscar_chamado(db, chamado_id):
    return db.execute(
        "SELECT id, titulo, descricao, solicitante, prioridade, status "
        "FROM chamados WHERE id = ?",
        (chamado_id,),
    ).fetchone()


def chamado_nao_encontrado():
    return jsonify({"mensagem": "Chamado não encontrado"}), 404


@app.get("/")
def inicio():
    """Verificar se a API está em funcionamento.
    ---
    tags:
      - API
    produces:
      - application/json
    responses:
      200:
        description: API disponível
        schema:
          $ref: '#/definitions/Mensagem'
    """
    return jsonify({"mensagem": "API de chamados em funcionamento"}), 200


@app.get("/apidocs/")
def documentacao():
    return redirect("/docs/")


@app.post("/chamados")
def create_chamado():
    """Cadastrar um chamado no banco.
    ---
    tags:
      - Chamados
    consumes:
      - application/json
    produces:
      - application/json
    parameters:
      - in: body
        name: dados
        required: true
        description: Campos obrigatórios; ID automático e status inicial aberto.
        schema:
          $ref: '#/definitions/Cadastro'
    responses:
      201:
        description: Chamado criado
        schema:
          $ref: '#/definitions/Chamado'
      400:
        description: JSON inválido ou campo obrigatório ausente, vazio ou não textual
        schema:
          $ref: '#/definitions/Mensagem'
    """
    dados = request.get_json(silent=True)
    erro = validar_dados(dados, CAMPOS_CADASTRO)
    if erro:
        return jsonify({"mensagem": erro}), 400

    db = get_db()
    with db:
        cursor = db.execute(
            "INSERT INTO chamados (titulo, descricao, solicitante, prioridade) "
            "VALUES (?, ?, ?, ?)",
            tuple(dados[campo].strip() for campo in CAMPOS_CADASTRO),
        )
        chamado = buscar_chamado(db, cursor.lastrowid)

    return jsonify(dict(chamado)), 201


@app.get("/chamados")
def get_chamados():
    """Listar todos os chamados.
    ---
    tags:
      - Chamados
    produces:
      - application/json
    responses:
      200:
        description: Lista de chamados; array vazio quando não há registros
        schema:
          type: array
          items:
            $ref: '#/definitions/Chamado'
    """
    db = get_db()
    chamados = db.execute(
        "SELECT id, titulo, descricao, solicitante, prioridade, status "
        "FROM chamados ORDER BY id"
    ).fetchall()

    return jsonify([dict(chamado) for chamado in chamados]), 200


@app.get("/chamados/<int:chamado_id>")
def get_chamado_by_id(chamado_id):
    """Consultar um chamado pelo ID.
    ---
    tags:
      - Chamados
    produces:
      - application/json
    parameters:
      - in: path
        name: chamado_id
        type: integer
        required: true
        description: ID retornado no cadastro.
    responses:
      200:
        description: Chamado encontrado
        schema:
          $ref: '#/definitions/Chamado'
      404:
        description: Chamado não encontrado
        schema:
          $ref: '#/definitions/Mensagem'
    """
    chamado = buscar_chamado(get_db(), chamado_id)
    if chamado is None:
        return chamado_nao_encontrado()

    return jsonify(dict(chamado)), 200


@app.put("/chamados/<int:chamado_id>")
def update_chamado(chamado_id):
    """Atualizar um chamado, preservando o ID.
    ---
    tags:
      - Chamados
    consumes:
      - application/json
    produces:
      - application/json
    parameters:
      - in: path
        name: chamado_id
        type: integer
        required: true
        description: ID retornado no cadastro.
      - in: body
        name: dados
        required: true
        description: Todos os cinco campos editáveis são obrigatórios.
        schema:
          $ref: '#/definitions/Atualizacao'
    responses:
      200:
        description: Chamado atualizado
        schema:
          $ref: '#/definitions/Chamado'
      400:
        description: JSON inválido ou campo obrigatório ausente, vazio ou não textual
        schema:
          $ref: '#/definitions/Mensagem'
      404:
        description: Chamado não encontrado
        schema:
          $ref: '#/definitions/Mensagem'
    """
    dados = request.get_json(silent=True)
    db = get_db()
    if buscar_chamado(db, chamado_id) is None:
        return chamado_nao_encontrado()

    erro = validar_dados(dados, CAMPOS_ATUALIZACAO)
    if erro:
        return jsonify({"mensagem": erro}), 400

    with db:
        cursor = db.execute(
            "UPDATE chamados SET titulo = ?, descricao = ?, solicitante = ?, "
            "prioridade = ?, status = ? WHERE id = ?",
            (*tuple(dados[campo].strip() for campo in CAMPOS_ATUALIZACAO), chamado_id),
        )
        if cursor.rowcount == 0:
            return chamado_nao_encontrado()

        chamado = buscar_chamado(db, chamado_id)

    return jsonify(dict(chamado)), 200


@app.delete("/chamados/<int:chamado_id>")
def delete_chamado(chamado_id):
    """Excluir um chamado pelo ID.
    ---
    tags:
      - Chamados
    produces:
      - application/json
    parameters:
      - in: path
        name: chamado_id
        type: integer
        required: true
        description: ID retornado no cadastro.
    responses:
      204:
        description: Chamado excluído; sem corpo de resposta
      404:
        description: Chamado não encontrado
        schema:
          $ref: '#/definitions/Mensagem'
    """
    db = get_db()
    with db:
        cursor = db.execute("DELETE FROM chamados WHERE id = ?", (chamado_id,))

    if cursor.rowcount == 0:
        return chamado_nao_encontrado()

    return "", 204
