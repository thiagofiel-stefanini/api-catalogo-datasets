from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture(autouse=True)
def resetar_datasets():
    copia_original = [d.model_copy() for d in main.datasets]
    yield
    main.datasets.clear()
    main.datasets.extend(copia_original)


cliente = TestClient(main.app)


@pytest.fixture
def dataset_de_teste() -> dict:
    """Cadastra um dataset novo exclusivo para o teste e devolve o JSON cadastrado."""
    corpo = {
        "nome": f"dataset_temporario_{uuid4().hex}",
        "descricao": "Dataset criado só para um teste automatizado",
        "fonte": "Teste",
        "formato": "csv",
        "camada": "bronze",
        "responsavel": "Suite de testes",
    }
    resposta = cliente.post("/datasets", json=corpo)
    return resposta.json()


def test_health_check_retorna_ok() -> None:
    """GET /health deve responder 200 com o status da API."""
    resposta = cliente.get("/health")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}


def test_listar_datasets_retorna_os_exemplos() -> None:
    """GET /datasets deve responder 200 com os 3 datasets de exemplo."""
    resposta = cliente.get("/datasets")
    assert resposta.status_code == 200
    assert len(resposta.json()) == 3


def test_buscar_dataset_existente_retorna_200() -> None:
    """GET /datasets/{id} com um id existente deve responder 200 com o dataset certo."""
    resposta = cliente.get("/datasets/1")
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "vendas_2026"


def test_buscar_dataset_inexistente_retorna_404() -> None:
    """GET /datasets/{id} com um id inexistente deve responder 404."""
    resposta = cliente.get("/datasets/999")
    assert resposta.status_code == 404


def test_cadastrar_dataset_retorna_201() -> None:
    """POST /datasets com dados válidos deve responder 201 e devolver o dataset com id."""
    corpo = {
        "nome": "dataset_novo",
        "descricao": "Dataset criado no teste de cadastro",
        "fonte": "Teste",
        "formato": "json",
        "camada": "ouro",
        "responsavel": "Suite de testes",
    }
    resposta = cliente.post("/datasets", json=corpo)
    assert resposta.status_code == 201
    assert resposta.json()["nome"] == "dataset_novo"
    assert "id" in resposta.json()


def test_cadastrar_dataset_sem_campo_obrigatorio_retorna_422() -> None:
    """POST /datasets sem um campo obrigatório deve responder 422."""
    corpo = {
        "nome": "dataset_incompleto",
        "fonte": "Teste",
        "formato": "csv",
        "camada": "bronze",
        "responsavel": "Suite de testes",
    }
    resposta = cliente.post("/datasets", json=corpo)
    assert resposta.status_code == 422


def test_editar_dataset_existente_retorna_200(dataset_de_teste: dict) -> None:
    """PUT /datasets/{id} em um id existente deve responder 200 com os dados atualizados."""
    dataset_id = dataset_de_teste["id"]
    corpo_atualizado = {
        "nome": "dataset_atualizado",
        "descricao": "Descrição atualizada pelo teste",
        "fonte": "Teste",
        "formato": "parquet",
        "camada": "prata",
        "responsavel": "Suite de testes",
    }
    resposta = cliente.put(f"/datasets/{dataset_id}", json=corpo_atualizado)
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "dataset_atualizado"
    assert resposta.json()["id"] == dataset_id


def test_editar_dataset_inexistente_retorna_404() -> None:
    """PUT /datasets/{id} com um id inexistente deve responder 404."""
    corpo = {
        "nome": "nao_importa",
        "descricao": "nao_importa",
        "fonte": "nao_importa",
        "formato": "csv",
        "camada": "bronze",
        "responsavel": "nao_importa",
    }
    resposta = cliente.put("/datasets/999", json=corpo)
    assert resposta.status_code == 404


def test_remover_dataset_existente_retorna_204(dataset_de_teste: dict) -> None:
    """DELETE /datasets/{id} em um id existente deve responder 204 e remover o dataset."""
    dataset_id = dataset_de_teste["id"]
    resposta = cliente.delete(f"/datasets/{dataset_id}")
    assert resposta.status_code == 204
    resposta_busca = cliente.get(f"/datasets/{dataset_id}")
    assert resposta_busca.status_code == 404


def test_remover_dataset_inexistente_retorna_404() -> None:
    """DELETE /datasets/{id} com um id inexistente deve responder 404."""
    resposta = cliente.delete("/datasets/999")
    assert resposta.status_code == 404


def test_listar_datasets_filtra_por_camada() -> None:
    """O filtro por camada não deve diferenciar maiúsculas de minúsculas."""
    resposta_minuscula = cliente.get("/datasets?camada=ouro")
    resposta_maiuscula = cliente.get("/datasets?camada=Ouro")

    assert resposta_minuscula.status_code == 200
    assert resposta_maiuscula.status_code == 200
    assert resposta_maiuscula.json() == resposta_minuscula.json()

    itens = resposta_minuscula.json()
    assert len(itens) > 0
    assert any(item["nome"] == "indicadores_financeiros" for item in itens)
    assert all(item["camada"] == "ouro" for item in itens)


def test_cadastrar_dataset_com_nome_duplicado_retorna_409(dataset_de_teste: dict) -> None:
    """POST /datasets com um nome já cadastrado deve responder 409 e não cadastrar nada."""
    corpo = {
        "nome": dataset_de_teste["nome"],
        "descricao": "Tentativa de cadastrar um nome repetido",
        "fonte": "Teste",
        "formato": "csv",
        "camada": "bronze",
        "responsavel": "Suite de testes",
    }
    total_antes = len(cliente.get("/datasets").json())
    resposta = cliente.post("/datasets", json=corpo)
    total_depois = len(cliente.get("/datasets").json())
    assert resposta.status_code == 409
    assert total_depois == total_antes


def test_cadastrar_dataset_com_nome_duplicado_em_maiusculas_retorna_409(
    dataset_de_teste: dict,
) -> None:
    """POST /datasets com o mesmo nome em maiúsculas também deve responder 409."""
    corpo = {
        "nome": dataset_de_teste["nome"].upper(),
        "descricao": "Tentativa de cadastrar o mesmo nome em maiúsculas",
        "fonte": "Teste",
        "formato": "csv",
        "camada": "bronze",
        "responsavel": "Suite de testes",
    }
    resposta = cliente.post("/datasets", json=corpo)
    assert resposta.status_code == 409


def test_resumo_conta_datasets_por_camada_e_formato() -> None:
    """Verifica o total de datasets e as contagens por camada e formato."""
    resposta = cliente.get("/resumo")
    assert resposta.status_code == 200

    resumo = resposta.json()
    resposta_datasets = cliente.get("/datasets")

    assert resposta_datasets.status_code == 200
    assert resumo["total"] == len(resposta_datasets.json())
    assert sum(resumo["por_camada"].values()) == resumo["total"]
    assert sum(resumo["por_formato"].values()) == resumo["total"]


def test_editar_dataset_com_nome_de_outro_dataset_retorna_409(dataset_de_teste: dict) -> None:
    """PUT /datasets/{id} com o nome de outro dataset deve responder 409 e não alterar nada."""
    corpo = {
        "nome": "VENDAS_2026",
        "descricao": "Tentativa de usar o nome de outro dataset",
        "fonte": "Teste",
        "formato": "csv",
        "camada": "bronze",
        "responsavel": "Suite de testes",
    }
    resposta = cliente.put(f"/datasets/{dataset_de_teste['id']}", json=corpo)
    assert resposta.status_code == 409

    atual = cliente.get(f"/datasets/{dataset_de_teste['id']}").json()
    assert atual["nome"] == dataset_de_teste["nome"]


def test_editar_dataset_mantendo_o_proprio_nome_retorna_200(dataset_de_teste: dict) -> None:
    """PUT /datasets/{id} mantendo o próprio nome deve continuar funcionando."""
    corpo = {**dataset_de_teste, "descricao": "Descrição atualizada"}
    corpo.pop("id")
    resposta = cliente.put(f"/datasets/{dataset_de_teste['id']}", json=corpo)
    assert resposta.status_code == 200
    assert resposta.json()["descricao"] == "Descrição atualizada"


@pytest.mark.parametrize("nome", ["", "   "])
def test_cadastrar_dataset_com_nome_vazio_retorna_422(nome: str) -> None:
    """POST /datasets com nome vazio ou só com espaços deve responder 422."""
    corpo = {
        "nome": nome,
        "descricao": "Dataset sem nome",
        "fonte": "Teste",
        "formato": "csv",
        "camada": "bronze",
        "responsavel": "Suite de testes",
    }
    resposta = cliente.post("/datasets", json=corpo)
    assert resposta.status_code == 422


def test_editar_dataset_com_campo_vazio_retorna_422(dataset_de_teste: dict) -> None:
    """PUT /datasets/{id} com um campo só com espaços deve responder 422 e não alterar nada."""
    corpo = {**dataset_de_teste, "descricao": "   "}
    corpo.pop("id")
    resposta = cliente.put(f"/datasets/{dataset_de_teste['id']}", json=corpo)
    assert resposta.status_code == 422

    atual = cliente.get(f"/datasets/{dataset_de_teste['id']}").json()
    assert atual["descricao"] == dataset_de_teste["descricao"]


def test_cadastrar_dataset_remove_espacos_das_pontas() -> None:
    """POST /datasets deve salvar os textos sem os espaços do começo e do fim."""
    corpo = {
        "nome": "  dataset_com_espacos  ",
        "descricao": "Dataset com espaços nas pontas",
        "fonte": "Teste",
        "formato": "csv",
        "camada": "bronze",
        "responsavel": "Suite de testes",
    }
    resposta = cliente.post("/datasets", json=corpo)
    assert resposta.status_code == 201
    assert resposta.json()["nome"] == "dataset_com_espacos"
