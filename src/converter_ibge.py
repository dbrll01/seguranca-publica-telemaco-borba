"""Arquivos do IBGE -> CSV (dados/csv/ibge/).

Os arquivos nacionais são recortados para o Paraná (UF 41). Geometrias viram texto WKT na coluna `geometria_wkt`.
"""
import os
import re
import tempfile
import zipfile

import geopandas as gpd
import pandas as pd

from config import COD_TELEMACO, CSV, ORIGINAIS
from utils import salvar_csv

IN = ORIGINAIS / "ibge"
OUT = CSV / "ibge"


def _com_wkt(gdf):
    df = pd.DataFrame(gdf.drop(columns="geometry"))
    df["geometria_wkt"] = gdf.geometry.to_wkt()
    return df


def converter_populacao():
    for arq in sorted((IN / "populacao").glob("*.xls")):
        ano = int(re.search(r"(20\d\d)", arq.name).group(1))
        planilhas = pd.read_excel(arq, sheet_name=None, header=None)
        df = planilhas[[k for k in planilhas if "UNIC" in k.upper()][0]]
        ini = df.index[df.iloc[:, 0].astype(str).str.strip() == "UF"][0]
        df = df.iloc[ini + 1:, :5]
        df.columns = ["uf", "cod_uf", "cod_mun", "municipio", "populacao"]
        df = df[df.uf == "PR"].copy()
        df["cd_mun"] = df.cod_uf.astype(int).astype(str) + df.cod_mun.astype(str).str.replace(r"\D", "", regex=True).str.zfill(5)
        df["populacao"] = pd.to_numeric(df.populacao.astype(str).str.replace(r"\(.*\)|\D", "", regex=True))
        df["ano"] = ano
        salvar_csv(df[["ano", "cd_mun", "municipio", "populacao"]], OUT / f"ibge_populacao_estimada_municipios_pr_{ano}.csv")


def converter_censo_municipios():
    for arq in sorted((IN / "censo_municipios").glob("*.zip")):
        with zipfile.ZipFile(arq) as z:
            nome = [n for n in z.namelist() if n.endswith(".csv")][0]
            df = pd.read_csv(z.open(nome), sep=";", dtype=str, encoding="latin1")
        df = df[df.CD_MUN.str.startswith("41")]
        tema = arq.stem.replace("ibge_censo2022_municipios_br_", "")
        salvar_csv(df, OUT / "censo2022" / f"ibge_censo2022_municipios_pr_{tema}.csv")


def converter_censo_setores_telemaco():
    for arq in sorted((IN / "censo_setores_telemaco").glob("*.csv")):
        df = pd.read_csv(arq, sep=";", dtype=str)
        df = df.rename(columns={df.columns[0]: "CD_SETOR"})
        salvar_csv(df, OUT / "censo2022" / arq.name)


def converter_dicionarios():
    d = pd.read_excel(IN / "ibge_censo2022_dicionario_agregados.xlsx", sheet_name="Dicionário não PCT", header=None, skiprows=1)
    d.columns = ["tema", "subtema", "variavel", "descricao"]
    salvar_csv(d.dropna(subset=["variavel"]), OUT / "censo2022" / "ibge_censo2022_dicionario_variaveis.csv")
    b = pd.read_excel(IN / "ibge_censo2022_dicionario_agregados.xlsx", sheet_name="Dicionário Básico", header=0)
    salvar_csv(b, OUT / "censo2022" / "ibge_censo2022_dicionario_variaveis_basico.csv")


def converter_pib():
    """Arquivo de largura fixa (layout no PDF dentro do zip). Valores em R$ 1.000; per capita em R$."""
    colunas = [(0, 4, "ano"), (46, 53, "cd_mun"), (54, 94, "municipio"),
               (820, 838, "vab_agropecuaria"), (839, 857, "vab_industria"), (858, 876, "vab_servicos"),
               (877, 895, "vab_administracao_publica"), (896, 914, "vab_total"), (915, 933, "impostos"),
               (934, 952, "pib"), (953, 971, "pib_per_capita")]
    with zipfile.ZipFile(IN / "pib" / "ibge_pib_municipios_2010_2023.zip") as z:
        nome = [n for n in z.namelist() if n.endswith(".txt")][0]
        df = pd.read_fwf(z.open(nome), colspecs=[(a, b) for a, b, _ in colunas], names=[n for *_, n in colunas],
                         encoding="latin1", dtype={"cd_mun": str})
    df = df[df.cd_mun.str.startswith("41")]
    salvar_csv(df, OUT / "ibge_pib_municipios_pr_2010_2023.csv")


def converter_malhas():
    with zipfile.ZipFile(IN / "malhas" / "ibge_malha_municipios_pr_2024.zip") as z, tempfile.TemporaryDirectory() as tmp:
        z.extractall(tmp)
        shp = [f for f in os.listdir(tmp) if f.endswith(".shp")][0]
        g = gpd.read_file(os.path.join(tmp, shp))
    salvar_csv(_com_wkt(g), OUT / "malhas" / "ibge_malha_municipios_pr_2024.csv")

    g = gpd.read_file(IN / "malhas" / "ibge_malha_setores_censitarios_pr_2022.gpkg")
    salvar_csv(pd.DataFrame(g.drop(columns="geometry")), OUT / "malhas" / "ibge_setores_censitarios_pr_2022_atributos.csv")
    salvar_csv(_com_wkt(g[g.CD_MUN == COD_TELEMACO]), OUT / "malhas" / "ibge_malha_setores_censitarios_telemaco_2022.csv")

    d = pd.read_excel(IN / "malhas" / "ibge_dicionario_malha_setores_2022.xlsx", header=None).dropna(how="all")
    salvar_csv(d, OUT / "malhas" / "ibge_dicionario_malha_setores_2022.csv")


def main():
    print("IBGE -> CSV")
    converter_populacao()
    converter_censo_municipios()
    converter_censo_setores_telemaco()
    converter_dicionarios()
    converter_pib()
    converter_malhas()


if __name__ == "__main__":
    main()
