# pa-m1

## Pré-requisitos

- [uv](https://docs.astral.sh/uv/) instalado localmente.
- Python 3.14 (o `uv` baixa e gerencia a versão correta automaticamente).

## Instalação das dependências

Na raiz do projeto, execute:

```bash
uv sync
```

Esse comando cria o ambiente virtual em `.venv` e instala todas as dependências definidas em `pyproject.toml`.

## Executando

```bash
uv run main.py
```

Para adicionar uma nova dependência:

```bash
uv add <pacote>
```
