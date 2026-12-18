# API de Chamados de Suporte — Semana 04

**Estudante:** Erislânio Jacó da Silva

API REST em Python e Flask para cadastrar, listar, consultar, atualizar e excluir chamados de suporte, com persistência em SQLite e documentação interativa pelo Flasgger.

## Requisitos

- Python 3.14 ou superior (o projeto usa Python 3.14).
- Gerenciador de projetos e dependências `uv`.
- Git para clonar o repositório.

O módulo `sqlite3` faz parte da biblioteca padrão do Python, portanto não é necessário instalar um servidor de banco de dados.

## Instalação e execução

1. Clone o repositório e entre na pasta:

   ```bash
   git clone https://github.com/erislaniojaco-lab/chamados-de-suporte.git
   cd chamados-de-suporte
   git checkout semana-04
   ```

2. Instale as dependências com as versões do arquivo `uv.lock`:

   ```bash
   uv sync --locked
   ```

   Se precisar instalar o Python indicado, use `uv python install 3.14`.

3. Inicialize o banco SQLite:

   ```bash
   uv run flask --app app init-db
   ```

   O comando cria a tabela em `instance/chamados.sqlite` caso ela ainda não exista. Pode ser executado novamente sem apagar os registros existentes. A pasta `instance/` está no `.gitignore`.

4. Inicie a API:

   ```bash
   uv run flask --app app run --host=0.0.0.0 --port=5000
   ```

5. Abra o Swagger UI em **http://localhost:5000/docs/**. Use **Try it out** para testar as rotas. A rota inicial está em http://localhost:5000/.

## Operações disponíveis

| Método | Rota | Resposta de sucesso | Erro |
| --- | --- | --- | --- |
| GET | `/` | 200 — mensagem de funcionamento | — |
| POST | `/chamados` | 201 — chamado cadastrado | 400 — dados inválidos |
| GET | `/chamados` | 200 — lista (ou `[]`) | — |
| GET | `/chamados/<id>` | 200 — chamado consultado | 404 — inexistente |
| PUT | `/chamados/<id>` | 200 — chamado atualizado | 400 — dados inválidos; 404 — inexistente |
| DELETE | `/chamados/<id>` | 204 — sem corpo | 404 — inexistente |

O SQLite gera o ID no cadastro. O status inicial é sempre `aberto`. Campos de entrada devem ser textos não vazios; os espaços no início e no fim são removidos. O PUT exige os cinco campos editáveis e mantém o ID informado na rota.

### Cadastro — POST /chamados

Envie um objeto JSON com `Content-Type: application/json`.

```json
{
  "titulo": "Sem conexão",
  "descricao": "A internet não funciona",
  "solicitante": "Maria",
  "prioridade": "media"
}
```

A resposta contém os quatro campos informados, o ID gerado no banco e o status `aberto`, com HTTP 201.

### Atualização — PUT /chamados/ID

Substitua ID pelo número retornado no cadastro. Envie todos os campos editáveis.

```json
{
  "titulo": "Conexão restabelecida",
  "descricao": "Roteador configurado e testado",
  "solicitante": "Maria",
  "prioridade": "baixa",
  "status": "resolvido"
}
```

A resposta contém o chamado atualizado com o mesmo ID, com HTTP 200. Ao consultar, atualizar ou excluir um ID inexistente, a API devolve HTTP 404:

```json
{
  "mensagem": "Chamado não encontrado"
}
```

## Testes

Consulte [TESTES.md](TESTES.md) para os resultados dos testes por HTTP, incluindo a persistência após reiniciar o servidor.

Para repetir os testes em um banco temporário separado do banco do usuário:

```bash
uv run python testes_http.py
```

O script inicia e encerra processos Flask automaticamente; não exige que a API esteja aberta.

## Arquivos principais

- `app.py`: rotas, validações e documentação Flasgger.
- `db.py`: conexão SQLite e comando de inicialização.
- `schema.sql`: criação não destrutiva da tabela de chamados.
- `pyproject.toml` e `uv.lock`: dependências do projeto.
- `testes_http.py` e `TESTES.md`: testes e resultados.
- `instance/`: banco local, ignorado pelo Git.
