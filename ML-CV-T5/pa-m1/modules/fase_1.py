"""Funções da Fase 1 (carga e análise exploratória) do projeto da usina solar."""

import io
import re
from pathlib import Path

import pandas as pd
from IPython.display import display

PADRAO_RODAPE = re.compile(r"row\(s\) affected")


def ler_scada(caminho: str | Path) -> tuple[pd.DataFrame, str | None]:
    """Lê um CSV exportado do SCADA.

    Campos sem valor foram gravados como um espaço em branco, por isso viram
    ``NaN`` na leitura. Alguns arquivos terminam com o rodapé ``N row(s)
    affected`` do cliente SQL, que não é um registro e é removido por regex
    (e não com ``skipfooter``, que descartaria uma linha válida nos arquivos
    sem rodapé).

    Retorna ``(DataFrame, rodape)``. O rodapé é o texto da linha removida, ou
    ``None`` se o arquivo não a tiver.
    """
    linhas = Path(caminho).read_text(encoding="utf-8").splitlines()
    rodape = next((l.strip() for l in linhas if PADRAO_RODAPE.search(l)), None)
    corpo = [l for l in linhas if l.strip() and not PADRAO_RODAPE.search(l)]
    df = pd.read_csv(
        io.StringIO("\n".join(corpo)),
        sep=",",
        decimal=".",
        na_values=[" "],
        skipinitialspace=True,
    )
    return df, rodape


def descrever_dataset(df: pd.DataFrame, nome: str, n_head: int = 3) -> None:
    """Imprime as tabelas descritivas de um dataset.

    Mostra tamanho, tipos, nulos por coluna, colunas vazias/constantes, as
    primeiras ``n_head`` linhas e o sumário estatístico (``describe``).
    """
    print("=" * 80)
    print(f"{nome}: {df.shape[0]:,} linhas x {df.shape[1]} colunas")
    print("=" * 80)

    tipos = df.dtypes.astype(str).rename("tipo").to_frame()
    tipos["nulos"] = df.isna().sum()
    tipos["pct_nulos"] = df.isna().mean() * 100
    tipos["distintos"] = df.nunique(dropna=True)
    print("\nTipos de dados e nulos por coluna:")
    display(tipos.style.format({"nulos": "{:,.0f}", "pct_nulos": "{:.2f}%", "distintos": "{:,.0f}"}))

    vazias = df.columns[df.isna().all()].tolist()
    constantes = [c for c in df.columns if c not in vazias and df[c].nunique(dropna=True) == 1]
    print(f"Colunas com nulos     : {(df.isna().sum() > 0).sum()} de {df.shape[1]}")
    print("Colunas 100% vazias   :", vazias)
    print("Colunas constantes    :", constantes)

    print(f"\nPrimeiras {n_head} linhas:")
    display(df.head(n_head))

    print("\nSumário estatístico (colunas numéricas):")
    display(df.describe().T)
