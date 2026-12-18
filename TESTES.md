# Registro dos testes — Semana 04

**Data:** 18/12/2026  
**Cliente HTTP:** biblioteca `urllib.request` do Python, com requisições reais ao servidor Flask.  
**Ambiente:** Python 3.14.11, Flask 3.1.3, SQLite 3.55.0, Flasgger 0.9.7.1.  
**Banco:** arquivo SQLite temporário dedicado aos testes, sem interferir no banco do usuário.

## Reprodução

Na pasta do projeto, execute:

```bash
uv sync --locked
uv run python testes_http.py
```

O script inicializa um banco temporário, inicia e encerra o servidor Flask quatro vezes, reaproveitando o mesmo arquivo SQLite durante o teste. Os IDs são capturados das respostas do cadastro e utilizados nas requisições seguintes; não se pressupõe valor inicial de ID.

## Dados e resultados

No teste executado, os IDs retornados foram **A = 1** e **B = 2**. Esses valores são apenas os observados nesta execução, não valores fixados no script.

Chamado A (após cadastro e remoção dos espaços do título):

```json
{
  "id": 1,
  "titulo": "Sem conexão",
  "descricao": "Internet indisponível",
  "solicitante": "Maria",
  "prioridade": "media",
  "status": "aberto"
}
```

Chamado B:

```json
{
  "id": 2,
  "titulo": "Impressora",
  "descricao": "Papel preso",
  "solicitante": "João",
  "prioridade": "baixa",
  "status": "aberto"
}
```

Chamado A após PUT:

```json
{
  "id": 1,
  "titulo": "Conexão restabelecida",
  "descricao": "Roteador configurado",
  "solicitante": "Ana",
  "prioridade": "baixa",
  "status": "resolvido"
}
```

| Teste | Resultado esperado | Resultado observado |
| --- | --- | --- |
| GET da lista vazia | HTTP 200, array vazio | 200, `[]` |
| POST de A | HTTP 201, ID automático, status aberto | 201, ID 1, aberto; título sem espaços excedentes |
| POST de B | HTTP 201, ID distinto | 201, ID 2, aberto |
| GET da lista | HTTP 200, A e B | 200, ambos completos |
| GET de A | HTTP 200, A | 200, dados de A |
| POST inválido (campos ausentes, array, texto em branco, tipo incorreto, JSON malformado) | HTTP 400 com mensagem JSON | 400 em cada caso |
| Swagger UI e especificação | HTTP 200, UI e documentação das cinco operações | 200 em /docs/ e /apispec_1.json; esquemas e rotas presentes |
| Reinício 1, consulta de A e B | HTTP 200, dados originais | 200 em ambos, sem alterações |
| PUT inválido de A | HTTP 400, A intacto | 400; consulta de A confirmou dados originais |
| PUT válido de A | HTTP 200, dados atualizados e mesmo ID | 200, ID 1, todos os cinco campos atualizados |
| GET de B após PUT de A | HTTP 200, B intacto | 200, dados originais |
| Novo init-db e reinício 2 | Registros mantidos | 200 em A e B, atualização de A mantida |
| DELETE de A | HTTP 204, corpo vazio | 204, zero bytes de corpo |
| GET de B após DELETE de A | HTTP 200, B intacto | 200, dados originais |
| Reinício 3, consulta de A | HTTP 404 com mensagem JSON | 404, `{"mensagem":"Chamado não encontrado"}` |
| Reinício 3, consulta de B | HTTP 200, B intacto | 200, dados originais |
| GET de ID inexistente (102 nesta execução) | HTTP 404 com mensagem JSON | 404, mensagem esperada |
| PUT de ID inexistente | HTTP 404 com mensagem JSON | 404, mensagem esperada |
| DELETE de ID inexistente | HTTP 404 com mensagem JSON | 404, mensagem esperada |
| DELETE repetido de A | HTTP 404 | 404, mensagem esperada |
| GET da lista após exclusão e erros | HTTP 200, somente B | 200, B intacto |
| POST com apóstrofo no título | HTTP 201, texto preservado e B intacto | 201, texto preservado; B intacto |
| Limpeza e GET final | HTTP 204 nas exclusões e 200 com lista vazia | 204 em ambas e 200, `[]` |

## Conclusão

**32 verificações automatizadas aprovadas.** Os testes demonstraram que o SQLite mantém os registros após reiniciar o servidor, mantém as alterações, não restaura os chamados excluídos e não modifica outros registros em uma atualização ou exclusão específica. A inicialização repetida também preservou os dados existentes.

O banco temporário é removido ao término dos testes. O banco local de execução não foi incluído no repositório.
