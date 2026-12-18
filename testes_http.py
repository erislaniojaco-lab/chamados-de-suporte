"""Testa a API via HTTP real, com reinicializações e banco temporário."""

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def porta_livre():
    with socket.socket() as servidor:
        servidor.bind(("127.0.0.1", 0))
        return servidor.getsockname()[1]


def requisicao(base, metodo, rota, dados=None, bruto=None):
    corpo = bruto if bruto is not None else (
        json.dumps(dados).encode("utf-8") if dados is not None else None
    )
    cabecalhos = {"Content-Type": "application/json"} if corpo is not None else {}
    req = Request(base + rota, data=corpo, method=metodo, headers=cabecalhos)
    try:
        resposta = urlopen(req, timeout=5)
    except HTTPError as erro:
        resposta = erro

    with resposta:
        resultado = resposta.read()
        if resultado and resposta.headers.get_content_type() == "application/json":
            resultado = json.loads(resultado)
        return resposta.status, resultado


def verificar(condicao, descricao):
    if not condicao:
        raise AssertionError(descricao)
    print(f"OK | {descricao}")


@contextmanager
def api(env):
    porta = porta_livre()
    base = f"http://127.0.0.1:{porta}"
    with tempfile.TemporaryFile(mode="w+t") as log:
        processo = subprocess.Popen(
            [sys.executable, "-m", "flask", "--app", "app", "run",
             "--host=127.0.0.1", f"--port={porta}", "--no-reload"],
            env=env, stdout=log, stderr=log,
        )
        try:
            for _ in range(100):
                if processo.poll() is not None:
                    raise RuntimeError("O servidor não iniciou.")
                try:
                    if requisicao(base, "GET", "/")[0] == 200:
                        break
                except (URLError, TimeoutError, OSError):
                    time.sleep(0.1)
            else:
                raise RuntimeError("Tempo limite ao iniciar o servidor.")
            yield base
        except Exception:
            log.seek(0)
            print(log.read(), file=sys.stderr)
            raise
        finally:
            if processo.poll() is None:
                processo.terminate()
                try:
                    processo.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    processo.kill()
                    processo.wait()


def inicializar(env):
    subprocess.run(
        [sys.executable, "-m", "flask", "--app", "app", "init-db"],
        env=env, check=True,
    )


def main():
    with tempfile.TemporaryDirectory() as pasta:
        env = dict(os.environ, CHAMADOS_DATABASE=str(Path(pasta) / "testes.sqlite"))
        inicializar(env)

        cadastro_a = {
            "titulo": "  Sem conexão  ", "descricao": "Internet indisponível",
            "solicitante": "Maria", "prioridade": "media",
        }
        cadastro_b = {
            "titulo": "Impressora", "descricao": "Papel preso",
            "solicitante": "João", "prioridade": "baixa",
        }
        alteracao = {
            "titulo": "Conexão restabelecida", "descricao": "Roteador configurado",
            "solicitante": "Ana", "prioridade": "baixa", "status": "resolvido",
        }

        with api(env) as base:
            verificar(requisicao(base, "GET", "/chamados") == (200, []),
                      "GET /chamados retorna 200 e [] em banco vazio")
            codigo, a = requisicao(base, "POST", "/chamados",
                                  dict(cadastro_a, status="fechado", id=999))
            verificar(codigo == 201 and a == {
                **cadastro_a, "titulo": "Sem conexão", "id": a["id"], "status": "aberto"
            } and isinstance(a["id"], int) and a["id"] != 999,
                "POST retorna 201, gera ID, aplica strip e usa status aberto")
            codigo, b = requisicao(base, "POST", "/chamados", cadastro_b)
            verificar(codigo == 201 and b == {
                **cadastro_b, "id": b["id"], "status": "aberto"
            } and b["id"] != a["id"], "Segundo POST cria registro independente")
            id_a, id_b = a["id"], b["id"]
            print(f"IDs retornados pela API: A={id_a}, B={id_b}")
            rota_a, rota_b = f"/chamados/{id_a}", f"/chamados/{id_b}"
            verificar(requisicao(base, "GET", "/chamados") == (200, [a, b]),
                      "GET lista os dois chamados completos")
            verificar(requisicao(base, "GET", rota_a) == (200, a),
                      "GET por ID retorna chamado correto")

            for invalido in [{}, [], {**cadastro_b, "titulo": "   "},
                             {**cadastro_b, "prioridade": 1}]:
                codigo, erro = requisicao(base, "POST", "/chamados", invalido)
                verificar(codigo == 400 and isinstance(erro.get("mensagem"), str),
                          f"POST inválido retorna 400 JSON: {invalido!r}")
            codigo, erro = requisicao(base, "POST", "/chamados", bruto=b"{")
            verificar(codigo == 400 and "mensagem" in erro,
                      "POST com JSON malformado retorna 400 JSON")

            codigo, pagina = requisicao(base, "GET", "/docs/")
            verificar(codigo == 200 and b"SwaggerUIBundle" in pagina,
                      "Swagger UI /docs/ disponível")
            codigo, spec = requisicao(base, "GET", "/apispec_1.json")
            verificar(codigo == 200 and {
                "get", "post"
            } <= set(spec["paths"]["/chamados"]) and {
                "get", "put", "delete"
            } <= set(spec["paths"]["/chamados/{chamado_id}"])
                      and set(spec["paths"]["/chamados/{chamado_id}"]["delete"]["responses"]) == {"204", "404"}
                      and "schema" not in spec["paths"]["/chamados/{chamado_id}"]["delete"]["responses"]["204"]
                      and all(nome in spec["definitions"] for nome in ["Cadastro", "Atualizacao", "Chamado", "Mensagem"]),
                      "Especificação Swagger contém as cinco operações e seus esquemas")

        # Processo encerrado: iniciar de novo com o mesmo SQLite.
        with api(env) as base:
            verificar(requisicao(base, "GET", rota_a) == (200, a),
                      "Reinício 1: cadastro A persiste")
            verificar(requisicao(base, "GET", rota_b) == (200, b),
                      "Reinício 1: cadastro B persiste")
            codigo, erro = requisicao(base, "PUT", rota_a, {"titulo": "incompleto"})
            verificar(codigo == 400 and "mensagem" in erro
                      and requisicao(base, "GET", rota_a) == (200, a),
                      "PUT inválido retorna 400 e não altera o registro")
            atualizado = {"id": id_a, **alteracao}
            verificar(requisicao(base, "PUT", rota_a, dict(alteracao, id=999)) == (200, atualizado),
                      "PUT retorna 200, atualiza os cinco campos e preserva o ID")
            verificar(requisicao(base, "GET", rota_b) == (200, b),
                      "PUT A não modifica B")

        # A inicialização repetida não deve remover nem alterar registros.
        inicializar(env)
        with api(env) as base:
            verificar(requisicao(base, "GET", rota_a) == (200, atualizado),
                      "Reinício 2 e novo init-db: atualização persiste")
            verificar(requisicao(base, "GET", rota_b) == (200, b),
                      "Reinício 2 e novo init-db: B preservado")
            verificar(requisicao(base, "DELETE", rota_a) == (204, b""),
                      "DELETE retorna 204 e corpo vazio")
            verificar(requisicao(base, "GET", rota_b) == (200, b),
                      "DELETE A não modifica B")

        with api(env) as base:
            mensagem = {"mensagem": "Chamado não encontrado"}
            verificar(requisicao(base, "GET", rota_a) == (404, mensagem),
                      "Reinício 3: chamado excluído continua inexistente")
            verificar(requisicao(base, "GET", rota_b) == (200, b),
                      "Reinício 3: chamado B continua intacto")
            rota_inexistente = f"/chamados/{max(id_a, id_b) + 100}"
            for metodo in ("GET", "PUT", "DELETE"):
                dados = alteracao if metodo == "PUT" else None
                verificar(requisicao(base, metodo, rota_inexistente, dados) == (404, mensagem),
                          f"{metodo} ID inexistente retorna 404 JSON")
            verificar(requisicao(base, "DELETE", rota_a) == (404, mensagem),
                      "Excluir novamente retorna 404 JSON")
            verificar(requisicao(base, "GET", "/chamados") == (200, [b]),
                      "Após exclusão e erros, lista contém somente B")

            # Apóstrofo em dado textual: o parâmetro SQL preserva o texto.
            literal = {**cadastro_a, "titulo": "Suporte d'água"}
            codigo, c = requisicao(base, "POST", "/chamados", literal)
            verificar(codigo == 201 and c["titulo"] == literal["titulo"]
                      and requisicao(base, "GET", rota_b) == (200, b),
                      "SQL parametrizado preserva apóstrofo e demais registros")
            verificar(requisicao(base, "DELETE", f"/chamados/{c['id']}") == (204, b""),
                      "Limpeza do chamado extra")
            verificar(requisicao(base, "DELETE", rota_b) == (204, b""),
                      "Limpeza de B")
            verificar(requisicao(base, "GET", "/chamados") == (200, []),
                      "Lista retorna [] novamente após exclusões")

    print("Todos os testes passaram.")


if __name__ == "__main__":
    main()
