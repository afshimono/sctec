"""Testes unitários das funções da Fase 1 (`modules/fase_1.py`)."""

import numpy as np
import pandas as pd
import pytest

from modules import fase_1
from modules.fase_1 import descrever_dataset, ler_scada


# --------------------------------------------------------------------------
# ler_scada
# --------------------------------------------------------------------------
def escrever(tmp_path, texto, nome="dados.csv"):
    """Grava `texto` em um CSV temporário e devolve o caminho do arquivo."""
    caminho = tmp_path / nome
    caminho.write_text(texto, encoding="utf-8")
    return caminho


def test_ler_scada_remove_rodape_e_retorna_o_texto(tmp_path):
    """O rodapé 'N row(s) affected' não vira linha de dados e é devolvido à parte."""
    caminho = escrever(tmp_path, "a,b\n1,2\n3,4\n2 row(s) affected\n")
    df, rodape = ler_scada(caminho)
    assert df.shape == (2, 2)
    assert rodape == "2 row(s) affected"


def test_ler_scada_sem_rodape_nao_descarta_nenhuma_linha(tmp_path):
    """Arquivo sem rodapé mantém todas as linhas (com skipfooter=1 a última seria perdida)."""
    caminho = escrever(tmp_path, "a,b\n1,2\n3,4\n")
    df, rodape = ler_scada(caminho)
    assert len(df) == 2
    assert df["a"].tolist() == [1, 3]
    assert rodape is None


def test_ler_scada_espaco_em_branco_vira_nan_e_mantem_coluna_numerica(tmp_path):
    """Um espaço em branco vira NaN, e a coluna numérica continua float64 (não vira texto)."""
    caminho = escrever(tmp_path, "a,b,c\n1, ,x\n2,5.5, \n")
    df, _ = ler_scada(caminho)
    assert pd.isna(df.loc[0, "b"])
    assert pd.isna(df.loc[1, "c"])
    assert df["b"].dtype == "float64"


def test_ler_scada_coluna_totalmente_vazia_e_float_nan(tmp_path):
    """Coluna só com espaços em branco é lida como float64 inteiramente NaN."""
    caminho = escrever(tmp_path, "a,vazia\n1, \n2, \n")
    df, _ = ler_scada(caminho)
    assert df["vazia"].isna().all()
    assert df["vazia"].dtype == "float64"


def test_ler_scada_usa_ponto_como_separador_decimal(tmp_path):
    """O ponto é o separador decimal, como no export do SCADA."""
    caminho = escrever(tmp_path, "a\n1.5\n2.25\n")
    df, _ = ler_scada(caminho)
    assert df["a"].tolist() == [1.5, 2.25]


def test_ler_scada_ignora_linhas_em_branco(tmp_path):
    """Linhas totalmente em branco no meio ou no fim do arquivo não geram registros."""
    caminho = escrever(tmp_path, "a,b\n1,2\n\n3,4\n\n")
    df, _ = ler_scada(caminho)
    assert len(df) == 2


def test_ler_scada_preserva_a_ordem_original_das_linhas(tmp_path):
    """A carga não reordena: a ordenação cronológica é responsabilidade da Fase 2."""
    caminho = escrever(tmp_path, "t\n2026-10-31\n2026-10-30\n2026-10-29\n")
    df, _ = ler_scada(caminho)
    assert df["t"].tolist() == ["2026-10-31", "2026-10-30", "2026-10-29"]


def test_ler_scada_aceita_caminho_como_str(tmp_path):
    """O caminho pode ser passado como str, e não só como Path."""
    caminho = escrever(tmp_path, "a\n1\n")
    df, _ = ler_scada(str(caminho))
    assert len(df) == 1


def test_ler_scada_arquivo_inexistente_levanta_erro(tmp_path):
    """Arquivo que não existe levanta FileNotFoundError, em vez de devolver um DataFrame vazio."""
    with pytest.raises(FileNotFoundError):
        ler_scada(tmp_path / "nao_existe.csv")


# --------------------------------------------------------------------------
# descrever_dataset
# --------------------------------------------------------------------------
@pytest.fixture
def exibidos(monkeypatch):
    """Substitui o display() do módulo e devolve a lista do que foi exibido.

    Assim os testes inspecionam as tabelas sem precisar de um notebook aberto.
    """
    capturados = []
    monkeypatch.setattr(fase_1, "display", capturados.append)
    return capturados


@pytest.fixture
def df_exemplo():
    """DataFrame pequeno com uma coluna com nulo, uma constante, uma vazia e uma de texto."""
    return pd.DataFrame(
        {
            "potencia": [1.0, 2.0, np.nan, 4.0],
            "const": [7, 7, 7, 7],
            "vazia": [np.nan] * 4,
            "texto": ["a", "b", "c", "d"],
        }
    )


def test_descrever_dataset_imprime_nome_e_tamanho(df_exemplo, exibidos, capsys):
    """O cabeçalho impresso traz o nome do dataset e o tamanho (linhas x colunas)."""
    descrever_dataset(df_exemplo, "meu_arquivo.csv")
    saida = capsys.readouterr().out
    assert "meu_arquivo.csv: 4 linhas x 4 colunas" in saida


def test_descrever_dataset_lista_colunas_vazias_e_constantes(df_exemplo, exibidos, capsys):
    """As colunas 100% vazias e as constantes são listadas, junto com a contagem de colunas com nulos."""
    descrever_dataset(df_exemplo, "x")
    saida = capsys.readouterr().out
    assert "Colunas 100% vazias   : ['vazia']" in saida
    assert "Colunas constantes    : ['const']" in saida
    assert "Colunas com nulos     : 2 de 4" in saida


def test_descrever_dataset_exibe_tres_tabelas_na_ordem(df_exemplo, exibidos):
    """São exibidas três tabelas: tipos/nulos, amostra das primeiras linhas e describe()."""
    descrever_dataset(df_exemplo, "x")
    assert len(exibidos) == 3


def test_descrever_dataset_tabela_de_nulos_tem_contagem_e_percentual(df_exemplo, exibidos):
    """A tabela de tipos traz nulos, % de nulos, valores distintos e tipo de cada coluna."""
    descrever_dataset(df_exemplo, "x")
    tabela = exibidos[0].data  # o Styler guarda o DataFrame original em .data
    assert tabela.loc["potencia", "nulos"] == 1
    assert tabela.loc["potencia", "pct_nulos"] == pytest.approx(25.0)
    assert tabela.loc["vazia", "pct_nulos"] == pytest.approx(100.0)
    assert tabela.loc["const", "distintos"] == 1
    assert tabela.loc["texto", "tipo"] in ("object", "str", "string")


def test_descrever_dataset_amostra_respeita_n_head(df_exemplo, exibidos):
    """O parâmetro n_head controla quantas linhas aparecem na amostra."""
    descrever_dataset(df_exemplo, "x", n_head=2)
    assert len(exibidos[1]) == 2


def test_descrever_dataset_describe_so_cobre_colunas_numericas(df_exemplo, exibidos):
    """O describe() padrão do pandas ignora colunas de texto e traz as estatísticas das numéricas."""
    descrever_dataset(df_exemplo, "x")
    sumario = exibidos[2]
    assert set(sumario.index) == {"potencia", "const", "vazia"}
    assert sumario.loc["potencia", "count"] == 3
    assert sumario.loc["potencia", "max"] == 4.0


def test_descrever_dataset_nao_altera_o_dataframe(df_exemplo, exibidos):
    """A função é só de leitura: o DataFrame recebido sai idêntico ao que entrou."""
    antes = df_exemplo.copy()
    descrever_dataset(df_exemplo, "x")
    pd.testing.assert_frame_equal(df_exemplo, antes)


def test_descrever_dataset_funciona_com_dataframe_vazio(exibidos, capsys):
    """Um DataFrame sem linhas não quebra a função e aparece como '0 linhas'."""
    descrever_dataset(pd.DataFrame({"a": pd.Series(dtype="float64")}), "vazio")
    assert "vazio: 0 linhas x 1 colunas" in capsys.readouterr().out
