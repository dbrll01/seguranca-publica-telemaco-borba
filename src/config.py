"""Caminhos do projeto."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "dados"
ORIGINAIS = DADOS / "originais"     # arquivos como baixados das fontes (só renomeados)
CSV = DADOS / "csv"                 # cada original convertido para CSV, sem tratamento analítico
PROCESSADOS = DADOS / "processados" # bases integradas, prontas para análise

COD_TELEMACO = "4127106"
CRS_METROS = 31982  # SIRGAS 2000 / UTM 22S
