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

## Executando o notebook

Os dados ficam em `resources/` (não versionados). Para abrir o notebook da Fase 1:

```bash
uv run jupyter lab jupyter/fase_1.ipynb
```

## Testes

Os testes unitários usam [pytest](https://docs.pytest.org/) e ficam em `tests/`. Na raiz do projeto:

```bash
uv run pytest          # todos os testes
uv run pytest -v       # lista cada teste
uv run pytest tests/test_fase_1.py -k ler_scada   # só os testes de ler_scada
```

O `pyproject.toml` já configura o `pytest` (`pythonpath` na raiz e `testpaths = ["tests"]`), então não é preciso ajustar nada.

## Estrutura do projeto

```
.
├── jupyter/
│   └── fase_1.ipynb        # notebook da Fase 1 (importa as funções de modules/)
├── modules/                # funções reutilizáveis, uma por fase
│   ├── __init__.py
│   └── fase_1.py
├── tests/                  # testes unitários (pytest)
│   └── test_fase_1.py
├── resources/              # CSVs de entrada (não versionados)
├── outputs/                # saídas de cada fase
├── enunciado.md
└── pyproject.toml
```

### Módulos

| Módulo | Função | O que faz |
|---|---|---|
| `modules/fase_1.py` | `ler_scada(caminho)` | Lê um CSV do SCADA: trata campos em branco como `NaN`, remove o rodapé `N row(s) affected` (quando existe) e devolve `(DataFrame, rodape)`. |
| `modules/fase_1.py` | `descrever_dataset(df, nome, n_head=3)` | Imprime as tabelas descritivas de um dataset: tamanho, tipos, nulos, colunas vazias/constantes, amostra e `describe()`. |

Para adicionar uma nova dependência:

```bash
uv add <pacote>
```
