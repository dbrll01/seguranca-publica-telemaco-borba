"""Indicadores do Censo 2022, calculados igual para município e para setor censitário.

Denominadores: moradores (V01006) e domicílios particulares permanentes ocupados (V00001).
Códigos das variáveis: dados/csv/ibge/censo2022/ibge_censo2022_dicionario_variaveis.csv
"""
import re

import numpy as np
import pandas as pd

from config import CSV

PASTA = CSV / "ibge" / "censo2022"
TEMAS = {"demografia": "demografia", "alfabetizacao": "alfabetizacao", "cor": "cor_ou_raca",
         "dom1": "caracteristicas_domicilio1", "dom2": "caracteristicas_domicilio2"}


def ler_censo(nivel, tema, chave):
    """nivel: 'municipios_pr' ou 'setores_telemaco'. Converte V***** em número ('X' = sigilo -> vazio)."""
    df = pd.read_csv(PASTA / f"ibge_censo2022_{nivel}_{tema}.csv", dtype=str)
    for c in df.columns:
        if re.fullmatch(r"V\d+", c, re.I) or c == "AREA_KM2":
            df[c] = pd.to_numeric(df[c].str.replace(",", "."), errors="coerce")
    return df.rename(columns={"CD_MUN": chave} if chave == "cd_mun" else {})


def calcular_indicadores(nivel, chave):
    d, a, c, d1, d2 = (ler_censo(nivel, TEMAS[t], chave).set_index(chave) for t in TEMAS)
    soma = lambda df, cols: df[cols].sum(axis=1, min_count=1)
    pct = lambda num, den: (100 * num / den.replace(0, np.nan)).round(2)

    out = pd.DataFrame(index=d.index)
    out["pop_censo"] = d["V01006"]
    out["pct_15_29"] = pct(soma(d, ["V01034", "V01035", "V01036"]), d["V01006"])
    out["pct_homens_15_29"] = pct(soma(d, ["V01012", "V01013", "V01014"]), d["V01006"])
    out["pct_60_mais"] = pct(soma(d, ["V01040", "V01041"]), d["V01006"])
    out["razao_sexo"] = (100 * d["V01007"] / d["V01008"].replace(0, np.nan)).round(1)
    out["taxa_alfabetizacao_15mais"] = pct(soma(a, [f"V00{i}" for i in range(748, 761)]),
                                           soma(a, [f"V00{i}" for i in range(644, 657)]))
    out["pct_preta_parda"] = pct(soma(c, ["V01318", "V01320"]), soma(c, ["V01317", "V01318", "V01319", "V01320", "V01321"]))
    dom = d1["V00001"]
    out["domicilios_ocupados"] = dom
    out["pct_agua_rede_geral"] = pct(d2["V00111"], dom)
    out["pct_esgoto_rede_ou_fossa_ligada"] = pct(soma(d2, ["V00309", "V00310"]), dom)
    out["pct_esgoto_precario"] = pct(soma(d2, ["V00312", "V00313", "V00314", "V00315"]), dom)
    out["pct_lixo_coletado"] = pct(soma(d2, ["V00397", "V00398"]), dom)
    return out.reset_index()
