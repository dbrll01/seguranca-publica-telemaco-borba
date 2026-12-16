"""Bases do Paraná (nível município) a partir de dados/csv -> dados/processados.

Saídas:
  parana_painel_municipios_2018_2025.csv      1 linha por município e ano
  parana_municipios_indicadores.csv           1 linha por município (crime + Censo + PIB + IPDM), com geometria WKT
  aisp_indicadores_mensal_2017_2025.csv       21 indicadores por AISP e mês (série harmonizada)
"""
import difflib

import numpy as np
import pandas as pd

from config import CSV, PROCESSADOS
from indicadores_censo import calcular_indicadores
from utils import normalizar_nome, salvar_csv


def carregar_populacao():
    pop = pd.concat(pd.read_csv(f, dtype={"cd_mun": str}) for f in (CSV / "ibge").glob("ibge_populacao_estimada_*.csv"))
    censo = pd.read_csv(CSV / "ibge" / "censo2022" / "ibge_censo2022_municipios_pr_basico.csv", dtype=str)
    pop22 = pd.DataFrame({"cd_mun": censo.CD_MUN, "ano": 2022, "populacao": pd.to_numeric(censo.v0001)})
    tab = pd.concat([pop[["cd_mun", "ano", "populacao"]], pop22]).pivot(index="cd_mun", columns="ano", values="populacao")
    tab[2023] = ((tab[2022] + tab[2024]) / 2).round()  # IBGE não publicou estimativa municipal para 2023
    pop = tab.stack().rename("populacao").reset_index()
    pop["populacao_fonte"] = np.select([pop.ano == 2022, pop.ano == 2023],
                                       ["Censo 2022", "interpolada (2022-2024)"], "estimativa IBGE")
    return pop


def tabela_nomes():
    n = pd.read_csv(CSV / "ibge" / "ibge_populacao_estimada_municipios_pr_2025.csv", dtype={"cd_mun": str})[["cd_mun", "municipio"]]
    chaves = dict(zip(n.municipio.map(normalizar_nome), n.cd_mun))

    def codigo(nome):
        k = normalizar_nome(nome)
        if k not in chaves:
            k = difflib.get_close_matches(k, chaves, n=1, cutoff=0.88)[0]
        return chaves[k]
    return n, codigo


def carregar_mortes(codigo):
    m = pd.concat(pd.read_csv(f) for f in (CSV / "cape").glob("cape_mortes_violentas_*.csv"))
    m["cd_mun"] = m.municipio.map({nome: codigo(nome) for nome in m.municipio.unique()})
    a = m.pivot_table(index=["cd_mun", "ano"], columns="natureza", values="vitimas", aggfunc="sum").reset_index()
    a.columns.name = None
    # em 2025 o homicídio foi publicado sem feminicídio: somamos para manter a série comparável
    a.loc[a.ano == 2025, "homicidio"] += a.loc[a.ano == 2025, "feminicidio"]
    a = a.rename(columns={"homicidio": "homicidios"})
    a["mvi"] = a[["homicidios", "latrocinio", "lesao_seguida_morte"]].sum(axis=1)
    aisp = m.drop_duplicates("cd_mun")[["cd_mun", "aisp"]]
    return a, aisp


def carregar_pib():
    return pd.read_csv(CSV / "ibge" / "ibge_pib_municipios_pr_2010_2023.csv", dtype={"cd_mun": str}).drop(columns="municipio")


def carregar_ipdm(codigo):
    d = pd.read_csv(CSV / "ipardes" / "ipardes_ipdm_municipios_2010_2022.csv")
    d["cd_mun"] = d.municipio.map({nome: codigo(nome) for nome in d.municipio.unique()})
    d = d.pivot_table(index=["cd_mun", "ano"], columns="dimensao", values="valor").add_prefix("ipdm_").reset_index()
    d.columns.name = None
    return d


def montar_painel(pop, nomes, mortes, aisp, pib, ipdm):
    p = (pop.merge(mortes, on=["cd_mun", "ano"], how="left").merge(aisp, on="cd_mun").merge(nomes, on="cd_mun")
         .merge(pib, on=["cd_mun", "ano"], how="left").merge(ipdm, on=["cd_mun", "ano"], how="left"))
    for c in ["homicidios", "mvi"]:
        p[f"taxa_{c}_100mil"] = (p[c] / p.populacao * 1e5).round(2)
    p["porte"] = pd.cut(p.populacao, [0, 1e4, 2e4, 5e4, 1e5, 5e5, 1e8],
                        labels=["ate 10 mil", "10-20 mil", "20-50 mil", "50-100 mil", "100-500 mil", "500 mil+"])
    colunas = ["cd_mun", "municipio", "aisp", "ano", "populacao", "populacao_fonte", "porte",
               "homicidios", "feminicidio", "latrocinio", "lesao_seguida_morte", "mvi", "taxa_homicidios_100mil", "taxa_mvi_100mil",
               "pib", "pib_per_capita", "vab_agropecuaria", "vab_industria", "vab_servicos", "vab_administracao_publica",
               "ipdm_geral", "ipdm_renda_emprego", "ipdm_educacao", "ipdm_saude"]
    return p[colunas].sort_values(["cd_mun", "ano"])


def montar_indicadores_municipio(painel):
    """Corte transversal. A taxa de 2021-2025 é a média anual do período (mais estável em municípios pequenos)."""
    per = painel[painel.ano.between(2021, 2025)].groupby("cd_mun").agg(mvi_2021_2025=("mvi", "sum"), pop_media=("populacao", "mean"))
    per["taxa_mvi_100mil_2021_2025"] = (per.mvi_2021_2025 / per.pop_media / 5 * 1e5).round(2)
    ult = painel[painel.ano == 2025][["cd_mun", "municipio", "aisp", "populacao", "porte", "mvi", "taxa_mvi_100mil"]]
    ult.columns = ["cd_mun", "municipio", "aisp", "populacao_2025", "porte", "mvi_2025", "taxa_mvi_100mil_2025"]
    censo = calcular_indicadores("municipios_pr", "cd_mun")
    basico = pd.read_csv(CSV / "ibge" / "censo2022" / "ibge_censo2022_municipios_pr_basico.csv", dtype=str)
    censo = censo.merge(pd.DataFrame({"cd_mun": basico.CD_MUN, "area_km2": pd.to_numeric(basico.AREA_KM2.str.replace(",", "."))}), on="cd_mun")
    censo["densidade_hab_km2"] = (censo.pop_censo / censo.area_km2).round(2)
    pib = painel[painel.ano == 2023][["cd_mun", "pib_per_capita"]].rename(columns={"pib_per_capita": "pib_per_capita_2023"})
    ipdm = painel[painel.ano == 2022][["cd_mun", "ipdm_geral", "ipdm_renda_emprego", "ipdm_educacao", "ipdm_saude"]]
    ipdm.columns = ["cd_mun"] + [f"{c}_2022" for c in ipdm.columns[1:]]
    malha = pd.read_csv(CSV / "ibge" / "malhas" / "ibge_malha_municipios_pr_2024.csv", dtype={"CD_MUN": str})
    malha = malha.rename(columns={"CD_MUN": "cd_mun"})[["cd_mun", "geometria_wkt"]]
    out = ult.merge(per.reset_index().drop(columns="pop_media"), on="cd_mun").merge(censo, on="cd_mun").merge(pib, on="cd_mun").merge(ipdm, on="cd_mun").merge(malha, on="cd_mun")
    assert len(out) == 399
    return out


def montar_aisp():
    """Série harmonizada: cada ano vem do relatório do próprio ano (2017 vem do relatório de 2018).
    Tabelas 1 a 5 mudaram de método no relatório de 2025 -> coluna quebra_metodo_2025."""
    d = pd.concat(pd.read_csv(f) for f in (CSV / "cape").glob("cape_estatistico_criminal_aisp_*.csv"))
    nomes = d[d.relatorio == 2025].groupby("tabela").indicador.first()
    d["indicador"] = d.tabela.map(nomes)
    h = d[(d.relatorio == d.ano) | ((d.ano == 2017) & (d.relatorio == 2018))].copy()
    h["quebra_metodo_2025"] = h.tabela.isin([1, 2, 3, 4, 5])
    return h.drop(columns="relatorio").sort_values(["tabela", "aisp", "ano", "mes"])


def main():
    print("Montando bases do Paraná")
    nomes, codigo = tabela_nomes()
    pop = carregar_populacao()
    mortes, aisp = carregar_mortes(codigo)
    painel = montar_painel(pop, nomes, mortes, aisp, carregar_pib(), carregar_ipdm(codigo))
    salvar_csv(painel, PROCESSADOS / "parana_painel_municipios_2018_2025.csv")
    salvar_csv(montar_indicadores_municipio(painel), PROCESSADOS / "parana_municipios_indicadores.csv")
    salvar_csv(montar_aisp(), PROCESSADOS / "aisp_indicadores_mensal_2017_2025.csv")


if __name__ == "__main__":
    main()
