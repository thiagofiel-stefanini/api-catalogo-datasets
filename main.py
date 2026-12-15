from collections import Counter
from typing import Annotated

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, StringConstraints


TextoObrigatorio = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class DatasetEntrada(BaseModel):
    """Dados que o cliente envia para cadastrar ou editar um dataset."""

    nome: TextoObrigatorio
    descricao: TextoObrigatorio
    fonte: TextoObrigatorio
    formato: TextoObrigatorio
    camada: TextoObrigatorio
    responsavel: TextoObrigatorio


class DatasetSaida(DatasetEntrada):
    """Dados que a API devolve: os mesmos campos de entrada, mais o id gerado pelo servidor."""

    id: int


class ResumoCatalogo(BaseModel):
    """Resumo da quantidade de datasets por camada e formato."""

    total: int
    por_camada: dict[str, int]
    por_formato: dict[str, int]


datasets: list[DatasetSaida] = [
    DatasetSaida(
        id=1,
        nome="vendas_2026",
        descricao="Vendas diárias por loja, usadas no dashboard de faturamento",
        fonte="Oracle",
        formato="csv",
        camada="bronze",
        responsavel="Time de Vendas",
    ),
    DatasetSaida(
        id=2,
        nome="clientes_ativos",
        descricao="Base de clientes com ao menos uma compra nos últimos 12 meses",
        fonte="PostgreSQL",
        formato="parquet",
        camada="prata",
        responsavel="Time de Marketing",
    ),
    DatasetSaida(
        id=3,
        nome="indicadores_financeiros",
        descricao="Indicadores consolidados para o relatório mensal da diretoria",
        fonte="S3",
        formato="json",
        camada="ouro",
        responsavel="Time Financeiro",
    ),
]


def gerar_novo_id() -> int:
    """Gera o próximo id disponível, com base no maior id já usado na lista."""
    if not datasets:
        return 1
    return max(dataset.id for dataset in datasets) + 1


def localizar_indice_ou_404(dataset_id: int) -> int:
    """Retorna a posição do dataset na lista, ou lança 404 se o id não existir."""
    for indice, dataset in enumerate(datasets):
        if dataset.id == dataset_id:
            return indice
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Dataset não encontrado"
    )


def nome_ja_cadastrado(nome: str, ignorar_id: int | None = None) -> bool:
    """Informa se outro dataset já usa esse nome, ignorando maiúsculas e minúsculas.

    O ignorar_id permite que um dataset mantenha o próprio nome durante uma edição.
    """
    return any(
        dataset.nome.casefold() == nome.casefold() and dataset.id != ignorar_id
        for dataset in datasets
    )


app = FastAPI(
    title="API Catálogo de Datasets",
    description="API REST simples para cadastrar e consultar metadados de datasets.",
    version="1.0.1",
)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/datasets")
def listar_datasets(camada: str | None = None) -> list[DatasetSaida]:
    """Lista todos os datasets cadastrados ou filtra os dados pela camada."""
    if camada is None:
        return datasets
    return [
        dataset
        for dataset in datasets
        if dataset.camada.casefold() == camada.casefold()
    ]


@app.get("/datasets/{dataset_id}")
def buscar_dataset(dataset_id: int) -> DatasetSaida:
    """Busca um dataset pelo id."""
    indice = localizar_indice_ou_404(dataset_id)
    return datasets[indice]


@app.post("/datasets", status_code=status.HTTP_201_CREATED)
def cadastrar_dataset(dataset: DatasetEntrada) -> DatasetSaida:
    """Cadastra um novo dataset no catálogo. Recusa nomes já cadastrados com 409."""
    if nome_ja_cadastrado(dataset.nome):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um dataset com esse nome",
        )
    novo_id = gerar_novo_id()
    novo_dataset = DatasetSaida(id=novo_id, **dataset.model_dump())
    datasets.append(novo_dataset)
    return novo_dataset


@app.put("/datasets/{dataset_id}")
def editar_dataset(dataset_id: int, dataset: DatasetEntrada) -> DatasetSaida:
    """Edita um dataset existente, substituindo todos os seus campos. Recusa nomes já usados por outro dataset com 409."""
    indice = localizar_indice_ou_404(dataset_id)
    if nome_ja_cadastrado(dataset.nome, ignorar_id=dataset_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um dataset com esse nome",
        )
    dataset_atualizado = DatasetSaida(id=dataset_id, **dataset.model_dump())
    datasets[indice] = dataset_atualizado
    return dataset_atualizado


@app.delete("/datasets/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def remover_dataset(dataset_id: int):
    """Remove um dataset do catálogo."""
    indice = localizar_indice_ou_404(dataset_id)
    datasets.pop(indice)


@app.get("/resumo")
def resumir_catalogo() -> ResumoCatalogo:
    """Retorna o total de datasets e a contagem por camada e formato."""
    contagem_camadas = Counter(dataset.camada for dataset in datasets)
    contagem_formatos = Counter(dataset.formato for dataset in datasets)

    return ResumoCatalogo(
        total=len(datasets),
        por_camada=dict(contagem_camadas),
        por_formato=dict(contagem_formatos),
    )
