"""Base intraurbana de Telêmaco Borba (setores censitários 2022) a partir de dados/csv -> dados/processados.

Saídas:
  telemaco_setores_indicadores.csv     1 linha por setor: Censo + equipamentos OSM + vias, com geometria WKT
  telemaco_equipamentos_osm.csv        pontos classificados por categoria (lat/lon)
"""
import geopandas as gpd
import numpy as np
import pandas as pd

from config import CRS_METROS, CSV, PROCESSADOS
from indicadores_censo import calcular_indicadores
from utils import salvar_csv

CATEGORIAS = {
    "escolas": lambda r: r.amenity in ("school", "kindergarten", "college", "university"),
    "saude": lambda r: r.amenity in ("clinic", "hospital", "doctors", "pharmacy", "dentist"),
    "comercio": lambda r: isinstance(r.shop, str),
    "bares_restaurantes": lambda r: r.amenity in ("bar", "pub", "restaurant", "fast_food", "cafe", "nightclub"),
    "lazer_pracas": lambda r: r.leisure in ("park", "pitch", "playground", "sports_centre", "fitness_station", "garden"),
    "templos": lambda r: r.amenity == "place_of_worship",
    "policia": lambda r: r.amenity == "police",
    "transporte": lambda r: r.highway == "bus_stop" or isinstance(r.public_transport, str),
    "postos_combustivel": lambda r: r.amenity == "fuel",
    "bancos_caixas": lambda r: r.amenity in ("bank", "atm"),
}
VIAS_URBANAS = ["trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street", "service"]


def carregar_setores():
    m = pd.read_csv(CSV / "ibge" / "malhas" / "ibge_malha_setores_censitarios_telemaco_2022.csv", dtype=str)
    g = gpd.GeoDataFrame(m[["CD_SETOR", "SITUACAO", "CD_TIPO", "CD_BAIRRO", "NM_BAIRRO"]],
                         geometry=gpd.GeoSeries.from_wkt(m.geometria_wkt), crs=4674)
    b = pd.read_csv(CSV / "ibge" / "censo2022" / "ibge_censo2022_setores_telemaco_basico.csv", dtype=str)
    b = b.rename(columns=str.upper)[["CD_SETOR", "V0001", "V0002", "V0005", "V0007"]]
    b.columns = ["CD_SETOR", "pop_total", "domicilios_total", "media_moradores_dom", "dom_particulares_ocupados"]
    for c in b.columns[1:]:
        b[c] = pd.to_numeric(b[c].str.replace(",", "."), errors="coerce")
    g = g.merge(b, on="CD_SETOR", how="left").merge(calcular_indicadores("setores_telemaco", "CD_SETOR"), on="CD_SETOR", how="left")
    g = g.to_crs(CRS_METROS)
    g["area_km2"] = (g.area / 1e6).round(4)
    g["dens_hab_km2"] = (g.pop_total / g.area_km2).round(1)
    # setor com domicílio coletivo (ex.: presídio, alojamento) distorce densidade e perfis
    g["flag_domicilio_coletivo"] = (g.CD_TIPO != "0") | ((g.pop_total > 0) & (g.dom_particulares_ocupados == 0))
    return g


def carregar_equipamentos():
    p = pd.read_csv(CSV / "osm" / "osm_telemaco_pontos_interesse.csv").dropna(subset=["lat"])
    reg = [dict(categoria=cat, osm_id=r.osm_id, nome=r.nome, lat=r.lat, lon=r.lon)
           for r in p.itertuples() for cat, regra in CATEGORIAS.items() if regra(r)]
    e = pd.DataFrame(reg)
    return e, gpd.GeoDataFrame(e, geometry=gpd.points_from_xy(e.lon, e.lat), crs=4326).to_crs(CRS_METROS)


def adicionar_osm(g, pontos):
    cont = gpd.sjoin(pontos, g[["CD_SETOR", "geometry"]], predicate="within").groupby(["CD_SETOR", "categoria"]).size().unstack(fill_value=0)
    g = g.merge(cont.add_prefix("n_"), on="CD_SETOR", how="left")
    for cat in CATEGORIAS:
        col = f"n_{cat}"
        g[col] = g[col].fillna(0).astype(int) if col in g else 0
    policia = pontos[pontos.categoria == "policia"]
    centro = g.representative_point()
    g["dist_policia_m"] = centro.apply(lambda pt: policia.distance(pt).min()).round(0) if len(policia) else np.nan

    r = pd.read_csv(CSV / "osm" / "osm_telemaco_ruas.csv")
    r = gpd.GeoDataFrame(r, geometry=gpd.GeoSeries.from_wkt(r.geometria_wkt), crs=4326).to_crs(CRS_METROS)
    r = r[r.tipo_via.isin(VIAS_URBANAS)]
    inter = gpd.overlay(r[["tipo_via", "geometry"]], g[["CD_SETOR", "geometry"]], how="intersection", keep_geom_type=True)
    km = (inter.length / 1000).groupby(inter.CD_SETOR).sum().rename("km_vias")
    g = g.merge(km, on="CD_SETOR", how="left")
    g["km_vias"] = g.km_vias.fillna(0).round(2)
    g["densidade_viaria_km_km2"] = (g.km_vias / g.area_km2).round(2)
    return g


def main():
    print("Montando base de Telêmaco Borba")
    g = carregar_setores()
    equip, pontos = carregar_equipamentos()
    g = adicionar_osm(g, pontos)
    g = g.to_crs(4674)
    out = pd.DataFrame(g.drop(columns="geometry"))
    out["geometria_wkt"] = g.geometry.to_wkt()
    salvar_csv(out, PROCESSADOS / "telemaco_setores_indicadores.csv")
    salvar_csv(equip, PROCESSADOS / "telemaco_equipamentos_osm.csv")


if __name__ == "__main__":
    main()
