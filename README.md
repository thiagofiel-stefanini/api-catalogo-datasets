# API Catálogo de Datasets

API REST simples para cadastrar e consultar os metadados dos datasets de uma equipe, feita em Python com FastAPI.

## Sobre

Em empresas grandes, os dados ficam espalhados em bancos, arquivos e data lakes, e muitas vezes ninguém sabe o que existe, onde está e quem é o responsável por cada base. Um catálogo de dados resolve esse problema guardando os metadados de cada dataset, ou seja, informações sobre os dados: nome, descrição, fonte, formato, camada e responsável.

Esta API é uma versão mínima desse catálogo, com as operações de cadastro, consulta, edição e remoção.

## Arquitetura

```mermaid
flowchart TD
    Cliente[Cliente] -->|requisição HTTP| Uvicorn[Uvicorn]
    Uvicorn --> Rotas[Rotas FastAPI]
    Rotas --> ComCorpo{Rota tem corpo?<br/>POST ou PUT}
    ComCorpo -->|sim| Pydantic[Validação Pydantic<br/>DatasetEntrada]
    ComCorpo -->|não| Lista[Lista em memória]
    Pydantic -->|dados válidos| Lista
    Pydantic -->|dados inválidos| Erro422[Erro 422]
    Lista --> Resposta[Resposta JSON]
    Erro422 --> Cliente
    Resposta --> Cliente
```

O cliente envia a requisição HTTP, que o Uvicorn recebe e passa para a rota correspondente do FastAPI. Rotas com corpo (`POST` e `PUT`) passam primeiro pela validação do Pydantic: se os dados forem inválidos, a API responde `422` direto, sem tocar na lista em memória; se forem válidos (ou se a rota não tem corpo, como `GET` e `DELETE`), a requisição chega até a lista em memória, que guarda os datasets, e a API devolve a resposta em JSON.

## Modelo de dados

| Campo | Tipo | Quem preenche | Exemplo |
|---|---|---|---|
| id | inteiro | servidor (automático) | 1 |
| nome | texto | cliente | `vendas_2026` |
| descricao | texto | cliente | "Vendas diárias por loja" |
| fonte | texto | cliente | "Oracle" |
| formato | texto | cliente | "csv", "parquet" ou "json" |
| camada | texto | cliente | "bronze", "prata" ou "ouro" |
| responsavel | texto | cliente | "Time de Vendas" |

O campo `camada` segue o conceito de arquitetura medalhão (Lakehouse): **bronze** são os dados crus, como chegaram da fonte; **prata**, os dados já limpos e padronizados; **ouro**, os dados prontos para o negócio, como relatórios e dashboards.

## Endpoints

| Método | Rota | O que faz | Status de sucesso | Erro |
|---|---|---|---|---|
| GET | `/health` | Verifica se a API está no ar | 200 | - |
| GET | `/datasets` | Lista todos os datasets | 200 | - |
| GET | `/datasets?camada=ouro` | Lista só os datasets de uma camada, sem diferenciar maiúsculas de minúsculas | 200 | - |
| GET | `/datasets/{id}` | Busca um dataset pelo id | 200 | 404, 422 |
| POST | `/datasets` | Cadastra um novo dataset | 201 | 409, 422 |
| PUT | `/datasets/{id}` | Edita um dataset existente | 200 | 404, 422 |
| DELETE | `/datasets/{id}` | Remove um dataset | 204 | 404, 422 |
| GET | `/resumo` | Mostra o total de datasets e a contagem por camada e por formato | 200 | - |

Os erros seguem o padrão HTTP: `404` quando o id não existe, `409` quando o nome do dataset já está cadastrado e `422` quando os dados enviados são inválidos (campo faltando no corpo ou id que não é número).

## Como executar

Pré-requisitos: Python 3.11 ou mais novo e Git.

1. Clone o repositório e entre na pasta:

   ```bash
   git clone https://github.com/thiagofiel-stefanini/api-catalogo-datasets.git
   cd api-catalogo-datasets
   ```

2. Crie e ative o ambiente virtual:

   ```bash
   python -m venv .venv
   source .venv/Scripts/activate
   ```

   No PowerShell, o comando de ativação é `.venv\Scripts\Activate.ps1`. No Linux e no macOS, é `source .venv/bin/activate`.

3. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

4. Inicie o servidor:

   ```bash
   uvicorn main:app --reload
   ```

5. Acesse a documentação interativa em http://127.0.0.1:8000/docs.

6. Para rodar os testes automatizados, com o ambiente virtual ativo:

   ```bash
   python -m pytest -v
   ```

   Os testes usam o `TestClient` do FastAPI, que chama a API direto, sem precisar do servidor rodando.

## Exemplos

Requisição `POST /datasets`:

```json
{
  "nome": "estoque_lojas",
  "descricao": "Posição diária de estoque por loja e produto",
  "fonte": "SAP",
  "formato": "parquet",
  "camada": "prata",
  "responsavel": "Time de Supply Chain"
}
```

Resposta (`201 Created`):

```json
{
  "nome": "estoque_lojas",
  "descricao": "Posição diária de estoque por loja e produto",
  "fonte": "SAP",
  "formato": "parquet",
  "camada": "prata",
  "responsavel": "Time de Supply Chain",
  "id": 4
}
```

O `id` é gerado pelo servidor: os três datasets de exemplo usam os ids 1 a 3, então o primeiro cadastro recebe o 4. Cadastrar um nome que já existe (como `vendas_2026`, que está entre os exemplos) responde `409 Conflict`.

## Git Flow

```mermaid
%%{init: {'gitGraph': {'mainBranchName': 'master'}}}%%
gitGraph
    commit id: "README inicial"
    branch develop
    checkout develop

    branch "feature/estrutura-inicial"
    commit id: "estrutura inicial"
    checkout develop
    merge "feature/estrutura-inicial"

    branch "feature/modelo-dataset"
    commit id: "modelo e lista em memória"
    checkout develop
    merge "feature/modelo-dataset"

    branch "feature/listar-datasets"
    commit id: "rotas de leitura (GET)"
    checkout develop
    merge "feature/listar-datasets"

    branch "feature/cadastrar-dataset"
    commit id: "rota de cadastro (POST)"
    checkout develop
    merge "feature/cadastrar-dataset"

    branch "feature/editar-dataset"
    commit id: "rota de edição (PUT)"
    checkout develop
    merge "feature/editar-dataset"

    branch "feature/remover-dataset"
    commit id: "rota de remoção (DELETE)"
    checkout develop
    merge "feature/remover-dataset"

    branch "feature/testes"
    commit id: "testes com pytest"
    checkout develop
    merge "feature/testes"

    branch "feature/documentacao"
    commit id: "documentação"
    checkout develop
    merge "feature/documentacao"

    branch "feature/filtro-camada"
    commit id: "filtro por camada"

    checkout master
    merge develop tag: "v1.0.0"

    branch "hotfix/nome-duplicado"
    commit id: "409 para nome duplicado"
    checkout master
    merge "hotfix/nome-duplicado" tag: "v1.0.1"
    checkout develop
    merge "hotfix/nome-duplicado"

    branch "feature/resumo-catalogo"
    commit id: "rota de resumo"

    checkout "feature/filtro-camada"
    merge develop id: "conflito resolvido no filtro"
    branch "revisao-testes"
    commit id: "testes unitários"
    checkout "feature/filtro-camada"
    commit id: "README restaurado"
    checkout develop
    merge "feature/filtro-camada"

    checkout "feature/resumo-catalogo"
    merge develop id: "conflito resolvido no resumo"
    checkout develop
    merge "feature/resumo-catalogo"

    branch "feature/docs-final"
    commit id: "documentação final"
    checkout develop
    merge "revisao-testes"
    checkout "feature/docs-final"
    merge develop id: "integra a develop"
    commit id: "versão 1.1.0"
    checkout develop
    merge "feature/docs-final"

    checkout master
    merge develop tag: "v1.1.0"
```

O projeto segue o Git Flow: a `master` guarda só as versões estáveis (marcadas com tags), a `develop` integra as funcionalidades, cada `feature/*` nasce da `develop` e volta a ela por Pull Request, e correções urgentes saem de um `hotfix/*` direto da `master` e voltam para a `master` e para a `develop`. A branch `revisao-testes` foi criada pelo Gabriel num fork (uma cópia do repositório na conta dele) e entrou na `develop` por Pull Request, como as demais.

## Changelog

### Não lançado

- Adiciona o filtro de datasets por camada: `GET /datasets?camada=ouro`
- Adiciona a rota de resumo do catálogo: `GET /resumo`

### 1.0.1

- Corrige o `POST /datasets`: passa a responder `409 Conflict` quando já existe um dataset com o mesmo nome, sem diferenciar maiúsculas de minúsculas

### 1.0.0

- Primeira versão: cadastro, consulta, edição e remoção de datasets, com testes automatizados e documentação no README

## Colaboradores

| Pessoa | Contribuição |
|---|---|
| [Thiago Fiel de Oliveira](https://github.com/thiagofiel-stefanini) | Autor do projeto: API, testes, documentação e revisão dos Pull Requests |
| [Gabriel de Oliveira Silva](https://github.com/gabriel-oliveira-sil) | Filtro de datasets por camada (PR #12), testes unitários e isolamento dos testes (PR #14) |
| [Marcos Vinicius Rantigueri Verissimo](https://github.com/mvverisimo) | Rota de resumo do catálogo (PR #13) |

## Licença

Este projeto está sob a licença MIT. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.
