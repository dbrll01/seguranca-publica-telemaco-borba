"""Gera os arquivos do painel de apresentação a partir de dados/processados (saída: dados/dashboard/)."""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.tsa.seasonal import STL
import statsmodels.formula.api as smf
from esda.moran import Moran_Local
from libpysal.weights import Queen

sys.path.insert(0, str(Path(__file__).parent))
from config import DADOS, PROCESSADOS
from estatistica import bayes_empirico

OUT = DADOS / "dashboard"
TB = "4127106"


def main():
    OUT.mkdir(exist_ok=True)
    painel = pd.read_csv(PROCESSADOS / "parana_painel_municipios_2018_2025.csv", dtype={"cd_mun": str})
    ind = pd.read_csv(PROCESSADOS / "parana_municipios_indicadores.csv", dtype={"cd_mun": str})
    aisp = pd.read_csv(PROCESSADOS / "aisp_indicadores_mensal_2017_2025.csv")

    # 1. taxa anual de mortes violentas: Telêmaco, cidades de 50-100 mil, 22ª AISP, Paraná
    porte = painel[painel.ano == 2025].set_index("cd_mun").porte
    grupos = {"Telêmaco Borba": painel.cd_mun == TB,
              "22ª AISP": painel.aisp == 22,
              "Cidades de 50 a 100 mil": painel.cd_mun.isin(porte[(porte == "50-100 mil") & (porte.index != TB)].index),
              "Paraná": painel.cd_mun.notna()}
    linhas = []
    for g, f in grupos.items():
        a = painel[f].groupby("ano")[["mvi", "populacao"]].sum().reset_index()
        a["grupo"] = g
        a["taxa_100mil"] = (a.mvi / a.populacao * 1e5).round(2)
        linhas.append(a)
    pd.concat(linhas)[["grupo", "ano", "mvi", "populacao", "taxa_100mil"]].to_csv(OUT / "mvi_anual.csv", index=False)

    # 2. crimes por ano: 22ª AISP e Paraná (indicadores sem quebra de método)
    IND = {6: "Furtos", 7: "Roubos", 9: "Furtos de veículos", 10: "Roubos de veículos", 12: "Ameaça",
           13: "Lesão corporal", 14: "Tráfico de drogas", 15: "Uso de drogas", 8: "Armas apreendidas"}
    a = aisp[aisp.tabela.isin(IND)].copy()
    a["indicador"] = a.tabela.map(IND)
    anual = pd.concat([a[a.aisp == 22].groupby(["indicador", "ano"]).valor.sum().reset_index().assign(area="22ª AISP"),
                       a.groupby(["indicador", "ano"]).valor.sum().reset_index().assign(area="Paraná")])
    anual.rename(columns={"valor": "ocorrencias"})[["area", "indicador", "ano", "ocorrencias"]].to_csv(OUT / "crimes_anual.csv", index=False)

    # 3. perfil sazonal da 22ª AISP (STL)
    MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    mens = a[a.aisp == 22].assign(data=lambda x: pd.to_datetime(dict(year=x.ano, month=x.mes, day=1))).pivot(index="data", columns="indicador", values="valor")
    saz, resid = [], {}
    for c in mens.columns:
        r = STL(mens[c], period=12, robust=True).fit()
        resid[c] = r.resid
        p = (100 * r.seasonal / r.trend).groupby(r.seasonal.index.month).mean()
        saz += [dict(indicador=c, mes=m, mes_nome=MESES[m - 1], efeito_pct=round(v, 1)) for m, v in p.items()]
    pd.DataFrame(saz).to_csv(OUT / "sazonalidade_aisp22.csv", index=False)

    # 4. correlação entre tipos de crime
    pop_aisp = painel[painel.ano.between(2021, 2024)].groupby("aisp").populacao.sum()
    mvi_aisp = painel[painel.ano.between(2021, 2024)].groupby("aisp").mvi.sum()
    taxa = a[a.ano.between(2021, 2024)].groupby(["aisp", "indicador"]).valor.sum().unstack()
    taxa = taxa.div(painel[painel.ano.between(2021, 2024)].groupby("aisp").populacao.sum(), axis=0) * 1e5
    taxa["Mortes violentas"] = mvi_aisp / pop_aisp * 1e5
    res = pd.DataFrame(resid)
    cor = []
    for nome, df in [("entre AISPs (taxas 2021–2024)", taxa), ("ao longo do tempo na 22ª AISP (variação mensal)", res)]:
        for i in df.columns:
            for j in df.columns:
                r, p = stats.spearmanr(df[i], df[j])
                cor.append(dict(analise=nome, crime_a=i, crime_b=j, rho=round(r, 3), p_valor=round(p, 4), n=len(df)))
    pd.DataFrame(cor).to_csv(OUT / "correlacao_crimes.csv", index=False)

    # 5. municípios (indicadores + resultados dos notebooks 02-04)
    per = painel[painel.ano.between(2021, 2025)].groupby("cd_mun").agg(mvi=("mvi", "sum"), pessoas_ano=("populacao", "sum")).reset_index()
    m = ind.drop(columns="geometria_wkt").merge(per, on="cd_mun")
    m["taxa_suavizada"] = bayes_empirico(m.mvi, m.pessoas_ano).round(2)
    # agrupamentos (notebook 03) e observado/esperado (notebook 04)
    geo = gpd.GeoDataFrame(m, geometry=gpd.GeoSeries.from_wkt(ind.set_index("cd_mun").loc[m.cd_mun, "geometria_wkt"].values), crs=4674).to_crs(31982)
    w = Queen.from_dataframe(geo, use_index=False); w.transform = "r"
    np.random.seed(42); lisa = Moran_Local(m.taxa_suavizada.values, w, permutations=9999)
    m["agrupamento_lisa"] = np.where(lisa.p_sim < 0.05, pd.Series(lisa.q).map({1: "alto-alto", 2: "baixo-alto", 3: "baixo-baixo", 4: "alto-baixo"}), "não significativo")
    X = ["log_pop", "log_dens", "log_pib", "ipdm_renda_emprego_2022", "ipdm_educacao_2022", "pct_homens_15_29",
         "taxa_alfabetizacao_15mais", "pct_esgoto_rede_ou_fossa_ligada", "pct_preta_parda"]
    dz = m.assign(log_pop=np.log(m.populacao_2025), log_dens=np.log(m.densidade_hab_km2), log_pib=np.log(m.pib_per_capita_2023))
    dz[X] = (dz[X] - dz[X].mean()) / dz[X].std()
    m1 = smf.negativebinomial("mvi ~ " + " + ".join(X), data=dz, exposure=dz.pessoas_ano).fit(disp=0, maxiter=200)
    m["mortes_esperadas_perfil"] = m1.predict(dz, exposure=dz.pessoas_ano).round(1)
    m["observado_esperado"] = (m.mvi / m.mortes_esperadas_perfil).round(2)
    cols = ["cd_mun", "municipio", "aisp", "porte", "populacao_2025", "mvi", "taxa_mvi_100mil_2021_2025", "taxa_suavizada",
            "mvi_2025", "taxa_mvi_100mil_2025", "agrupamento_lisa", "mortes_esperadas_perfil", "observado_esperado", "pib_per_capita_2023", "ipdm_geral_2022", "pct_homens_15_29"]
    m[cols].to_csv(OUT / "municipios.csv", index=False)

    # 6. GeoJSON simplificado
    g = gpd.GeoDataFrame(ind[["cd_mun", "municipio", "aisp"]], geometry=gpd.GeoSeries.from_wkt(ind.geometria_wkt), crs=4674).to_crs(4326)
    g["geometry"] = g.geometry.simplify(0.004, preserve_topology=True)
    (OUT / "municipios_pr.geojson").write_text(g.to_json(drop_id=True, to_wgs84=True))
    print("ok", sorted(p.name for p in OUT.iterdir()))

    # 7. comparação de Telêmaco com grupos (notebook 02)
    PERFIL = ["log_pop", "log_dens", "log_pib", "ipdm_geral_2022", "ipdm_renda_emprego_2022", "pct_homens_15_29",
              "taxa_alfabetizacao_15mais", "pct_esgoto_rede_ou_fossa_ligada", "pct_preta_parda"]
    b = m.assign(log_pop=np.log(m.populacao_2025), log_dens=np.log(m.densidade_hab_km2), log_pib=np.log(m.pib_per_capita_2023))
    Zp = (b[PERFIL] - b[PERFIL].mean()) / b[PERFIL].std()
    b["dist"] = np.sqrt(((Zp - Zp[b.cd_mun == TB].values) ** 2).sum(axis=1))
    tbr = b[b.cd_mun == TB].iloc[0]
    taxa_tb = tbr.mvi / tbr.pessoas_ano * 1e5
    gr = {"Paraná (sem Telêmaco)": b[b.cd_mun != TB],
          "Cidades de 50 a 100 mil": b[(b.porte == "50-100 mil") & (b.cd_mun != TB)],
          "Cidades gêmeas (10 mais parecidas)": b[(b.cd_mun != TB) & (b.populacao_2025 > 20000)].nsmallest(10, "dist"),
          "Região (22ª AISP)": b[(b.aisp == 22) & (b.cd_mun != TB)]}
    rows = []
    for nome, g in gr.items():
        t = g.mvi.sum() / g.pessoas_ano.sum() * 1e5
        rr, ep = taxa_tb / t, np.sqrt(1 / tbr.mvi + 1 / g.mvi.sum())
        rows.append(dict(grupo=nome, municipios=len(g), taxa_grupo=round(t, 2), taxa_telemaco=round(taxa_tb, 2), razao=round(rr, 2),
                         ic95_inf=round(rr * np.exp(-1.96 * ep), 2), ic95_sup=round(rr * np.exp(1.96 * ep), 2),
                         cidades=", ".join(g.municipio) if len(g) <= 13 else ""))
    pd.DataFrame(rows).to_csv(OUT / "comparacao_grupos.csv", index=False)
    print("grupos ok")


if __name__ == "__main__":
    main()
