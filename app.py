from flask import Flask, jsonify

app = Flask(__name__)


@app.get("/")
def inicio():
    return jsonify({
        "mensagem": "API de chamados em funcionamento"
    }), 200

@app.post("/chamados")
def create_chamado():
    """Salva o chamado"""
    global chamados
    global proximo_id

    data = request.get_json()

    chamado = {
        "id": proximo_id,
        "titulo": data["titulo"],
        "descricao": data["descricao"],
        "solicitante": data["solicitante"],
        "prioridade": data["prioridade"],
        "status": "aberto"
    }

    chamados.append(chamado)
    proximo_id += 1

    return jsonify(chamado), 201


@app.get("/chamados")
def get_chamados():
    global chamados
    return jsonify(chamados), 200


@app.get("/chamados/<int:chamado_id>")
def get_chamado_by_id(chamado_id):
    """Retorna o chamado que tem id == chamado_id"""
    global chamados

    for chamado in chamados:
        if chamado["id"] == chamado_id:
            return jsonify(chamado), 200

    return jsonify({
        "mensagem": "Chamado não encontrado"
    }), 404
