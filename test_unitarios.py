import pytest
from fastapi import HTTPException

import main


@pytest.fixture(autouse=True)
def resetar_datasets():
    """Garante que cada teste comece com a lista original de datasets."""
    copia_original = [d.model_copy() for d in main.datasets]
    yield
    main.datasets.clear()
    main.datasets.extend(copia_original)


# --- Testes de gerar_novo_id ---

def test_gerar_novo_id_com_datasets_iniciais() -> None:

    novo_id = main.gerar_novo_id()

    assert novo_id == 4


def test_gerar_novo_id_com_lista_vazia() -> None:
    main.datasets.clear()

    novo_id = main.gerar_novo_id()

    assert novo_id == 1


# --- Testes de localizar_indice_ou_404 ---

def test_localizar_indice_ou_404_retorna_indice_quando_existe() -> None:
    id_existente = 2

    indice = main.localizar_indice_ou_404(id_existente)

    assert indice == 1
    assert main.datasets[indice].nome == "clientes_ativos"


def test_localizar_indice_ou_404_lanca_404_quando_nao_existe() -> None:
    id_inexistente = 999

    with pytest.raises(HTTPException) as erro:
        main.localizar_indice_ou_404(id_inexistente)

    assert erro.value.status_code == 404


# --- Testes de nome_ja_cadastrado ---

def test_nome_ja_cadastrado_retorna_true_para_nome_existente() -> None:
    nome_existente = "vendas_2026"

    resultado = main.nome_ja_cadastrado(nome_existente)

    assert resultado is True


def test_nome_ja_cadastrado_ignora_maiusculas_e_minusculas() -> None:
    nome_em_maiusculas = "VENDAS_2026"

    resultado = main.nome_ja_cadastrado(nome_em_maiusculas)

    assert resultado is True


def test_nome_ja_cadastrado_retorna_false_para_nome_novo() -> None:
    nome_novo = "tabela_inexistente"

    resultado = main.nome_ja_cadastrado(nome_novo)

    assert resultado is False