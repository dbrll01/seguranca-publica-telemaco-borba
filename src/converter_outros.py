"""Ipardes (IPDM) e OpenStreetMap -> CSV."""
import json

import pandas as pd

from config import CSV, ORIGINAIS
from utils import salvar_csv


def converter_ipdm():
    """Planilha com 4 abas (geral, renda/emprego, educação, saúde), anos nas colunas -> formato longo."""
    arq = ORIGINAIS / "ipardes" / "ipardes_ipdm_municipios_2010_2022.xlsx"
    dimensoes = {"geral": "Indice Geral", "renda_emprego": "renda", "educacao": "educa", "saude": "sa"}
    abas = pd.ExcelFile(arq).sheet_names
    partes = []
    for dim, trecho in dimensoes.items():
        aba = [a for a in abas if trecho.lower() in a.lower()][0]
        x = pd.read_excel(arq, sheet_name=aba, header=None)
        anos = [int(float(a)) for a in x.iloc[2, 1:].dropna()]
        d = x.iloc[3:, :len(anos) + 1]
        d.columns = ["municipio"] + anos
        d = d.dropna(subset=["municipio"]).melt(id_vars="municipio", var_name="ano", value_name="valor")
        d["dimensao"] = dim
        partes.append(d)
    df = pd.concat(partes)[["municipio", "ano", "dimensao", "valor"]]
    salvar_csv(df, CSV / "ipardes" / "ipardes_ipdm_municipios_2010_2022.csv")


def converter_osm():
    """Resposta da Overpass API (JSON) -> pontos com lat/lon e vias com geometria WKT."""
    chaves = ["amenity", "shop", "leisure", "highway", "public_transport", "office", "tourism"]
    reg = []
    for e in json.load(open(ORIGINAIS / "osm" / "osm_telemaco_pontos_interesse.json"))["elements"]:
        t = e.get("tags", {})
        lat, lon = (e.get("lat"), e.get("lon")) if "lat" in e else (e.get("center", {}).get("lat"), e.get("center", {}).get("lon"))
        reg.append(dict(osm_id=f"{e['type']}/{e['id']}", nome=t.get("name"), lat=lat, lon=lon,
                        **{k: t.get(k) for k in chaves}))
    salvar_csv(pd.DataFrame(reg), CSV / "osm" / "osm_telemaco_pontos_interesse.csv")

    reg = []
    for e in json.load(open(ORIGINAIS / "osm" / "osm_telemaco_ruas.json"))["elements"]:
        if e["type"] != "way" or len(e.get("geometry", [])) < 2:
            continue
        t = e.get("tags", {})
        coords = ", ".join(f"{p['lon']} {p['lat']}" for p in e["geometry"])
        reg.append(dict(osm_id=f"way/{e['id']}", nome=t.get("name"), tipo_via=t.get("highway"),
                        iluminada=t.get("lit"), pavimento=t.get("surface"), geometria_wkt=f"LINESTRING ({coords})"))
    salvar_csv(pd.DataFrame(reg), CSV / "osm" / "osm_telemaco_ruas.csv")


def main():
    print("Ipardes e OSM -> CSV")
    converter_ipdm()
    converter_osm()


if __name__ == "__main__":
    main()
