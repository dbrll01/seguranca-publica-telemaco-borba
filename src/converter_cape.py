"""PDFs da CAPE/SESP-PR -> CSV (um CSV por PDF, em dados/csv/cape/).

Cada tabela é conferida: a soma dos 12 meses precisa bater com o total impresso no relatório.
"""
import collections
import itertools
import re

import pandas as pd
import pdfplumber

from config import CSV, ORIGINAIS
from utils import numero_br, pdf_para_texto, salvar_csv

PASTA_IN = ORIGINAIS / "cape"
PASTA_OUT = CSV / "cape"


# ---------------------------------------------------------------- mortes violentas por município
# Layout das colunas de cada ano (12 meses por natureza):
#   2018-2019: homicídio, latrocínio, lesão seguida de morte + 3 totais (feminicídio dentro de homicídio)
#   2020-2023: homicídio (inclui feminicídio), latrocínio, lesão, feminicídio + totais
#   2024:      as 4 naturezas, cada uma com 12 meses + total
#   2025:      homicídio SEM feminicídio, latrocínio, lesão, feminicídio + totais
NATUREZAS = ["homicidio", "latrocinio", "lesao_seguida_morte", "feminicidio"]


def _series_mortes(valores, ano):
    if ano <= 2019:
        series = {n: valores[12 * k:12 * k + 12] for k, n in enumerate(NATUREZAS[:3])}
        totais = valores[36:39]
    elif ano == 2024:
        series = {n: valores[13 * k:13 * k + 12] for k, n in enumerate(NATUREZAS)}
        totais = [valores[13 * k + 12] for k in range(4)]
    else:
        series = {n: valores[12 * k:12 * k + 12] for k, n in enumerate(NATUREZAS)}
        totais = valores[48:51]
    return series, totais


def _mortes_texto(pdf, ano):
    """Anos com texto extraível."""
    linhas, vistos, erros = [], set(), 0
    minimo = 36 if ano <= 2019 else (52 if ano == 2024 else 48)
    for ln in pdf_para_texto(pdf).splitlines():
        if "BAIRROS DE CURITIBA" in ln:
            break
        m = re.match(r"\s*(\d+)\s*(?:AISP)?\s+([A-ZÀ-Ú'][A-ZÀ-Ú'\- ]+?)\s{2,}(\d[\d\s]*)$", ln.rstrip())
        if not m:
            continue
        aisp, municipio = int(m.group(1)), " ".join(m.group(2).split())
        valores = [int(v) for v in m.group(3).split()]
        if (aisp, municipio) in vistos or len(valores) < minimo:
            continue
        vistos.add((aisp, municipio))
        series, totais = _series_mortes(valores, ano)
        erros += sum(sum(series[n]) != t for n, t in zip(list(series)[:3], totais[:3]))
        linhas.append((aisp, municipio, series))
    return linhas, erros


def _mortes_2023(pdf, municipios_2024):
    """O PDF de 2023 usa fonte com códigos embaralhados (o texto não é legível).
    Para cada página, descobrimos qual glifo é cada dígito testando as permutações
    que fazem as somas dos 12 meses baterem com os totais. A ordem dos municípios é a
    mesma do relatório de 2024 (por AISP e ordem alfabética), conferida pela troca de AISP."""
    glifo = lambda s: re.findall(r"\(cid:\d+\)|.", s)
    por_pagina = collections.defaultdict(list)
    with pdfplumber.open(pdf) as doc:
        for ip, pagina in enumerate(doc.pages):
            linhas = collections.defaultdict(list)
            for c in pagina.chars:
                linhas[round(c["top"] * 2) / 2].append(c)
            for y in sorted(linhas):
                cs = sorted(linhas[y], key=lambda c: c["x0"])
                celulas, atual = [], [cs[0]]
                for a, b in zip(cs, cs[1:]):
                    if b["x0"] - a["x1"] > 1.2:
                        celulas.append(atual)
                        atual = [b]
                    else:
                        atual.append(b)
                celulas.append(atual)
                if len(celulas) in (53, 54):  # AISP + município + 52 números (tabela de municípios)
                    por_pagina[ip].append([glifo("".join(c["text"] for c in cel)) for cel in celulas[-52:]])
    tabela = []
    for ip in sorted(por_pagina):
        regs = por_pagina[ip]
        freq = collections.Counter(t for r in regs for cel in r for t in cel)
        if len(freq) != 10:
            continue
        zero, *resto = [t for t, _ in freq.most_common()]
        teste = [r for r in regs if any(cel != [zero] for cel in r)][:40]
        mapa = None
        for perm in itertools.permutations(range(1, 10)):
            m = dict(zip(resto, perm)); m[zero] = 0
            val = lambda cel: int("".join(str(m[t]) for t in cel))
            if all(sum(val(c) for c in r[13 * b:13 * b + 12]) == val(r[13 * b + 12]) for r in teste for b in range(4)):
                mapa = m
                break
        if mapa is None:
            raise ValueError(f"2023: página {ip} sem solução")
        if len(regs) < 20 and ip > 5:  # tabela de bairros de Curitiba (fim do relatório)
            continue
        for r in regs:
            tabela.append([int("".join(str(mapa[t]) for t in cel)) for cel in r])
    tabela = [v for v in tabela if v[12] != max(x[12] for x in tabela)]  # remove a linha TOTAL
    tabela = tabela[:len(municipios_2024)]
    linhas, erros = [], 0
    for (aisp, municipio), v in zip(municipios_2024, tabela):
        series = {n: v[13 * k:13 * k + 12] for k, n in enumerate(NATUREZAS)}
        erros += sum(sum(series[n]) != v[13 * k + 12] for k, n in enumerate(NATUREZAS))
        linhas.append((aisp, municipio, series))
    return linhas, erros


def _para_df(linhas, ano):
    reg = []
    for aisp, municipio, series in linhas:
        for natureza, valores in series.items():
            for mes, v in enumerate(valores, start=1):
                reg.append(dict(ano=ano, mes=mes, aisp=aisp, municipio=municipio, natureza=natureza, vitimas=v))
    return pd.DataFrame(reg)


def converter_mortes():
    municipios_2024 = None
    for ano in [2018, 2019, 2020, 2021, 2022, 2024, 2025, 2023]:  # 2023 por último: usa a ordem de 2024
        pdf = PASTA_IN / f"cape_mortes_violentas_municipios_{ano}.pdf"
        if ano == 2023:
            linhas, erros = _mortes_2023(pdf, municipios_2024)
        else:
            linhas, erros = _mortes_texto(pdf, ano)
        if ano == 2024:
            municipios_2024 = [(a, m) for a, m, _ in linhas]
        assert len(linhas) == 399 and erros == 0, (ano, len(linhas), erros)
        df = _para_df(linhas, ano)
        df["obs"] = {2025: "homicidio sem feminicidio"}.get(ano, "homicidio inclui feminicidio")
        salvar_csv(df, PASTA_OUT / f"cape_mortes_violentas_municipios_mensal_{ano}.csv")


# ---------------------------------------------------------------- relatório estatístico por AISP
def converter_estatistico():
    """21 tabelas por AISP. Cada relatório traz o ano anterior e o corrente (12 meses + total cada)."""
    for ano in range(2018, 2026):
        texto = pdf_para_texto(PASTA_IN / f"cape_estatistico_criminal_aisp_{ano}.pdf")
        acumulado, ordem, tabela = collections.defaultdict(list), [], None
        for ln in texto.splitlines():
            m = re.search(r"(?:TABELA|Tabela)\s+(\d+)\s*:\s*(.+?)\s*$", ln)
            if m:
                nome = re.sub(r",?\s*Segundo as AISPs\.?", "", m.group(2)).strip().upper()
                tabela = (int(m.group(1)), re.sub(r"^(COMPARATIVO D[EO]S? |QUANTIDADE DE )", "", nome).strip())
                continue
            m = re.match(r"\s*(\d+)(?:ª\s*-\s*[^\d]+?|\s+AISP)\s{2,}(\d[\d.\s,%-]*)$", ln.rstrip())
            if m and tabela:
                chave = (tabela, int(m.group(1)))
                if chave not in acumulado:
                    ordem.append(chave)
                acumulado[chave] += [int(t.replace(".", "")) for t in m.group(2).split() if re.fullmatch(r"-?[\d.]+", t)]
        reg, descartadas = [], 0
        for chave in ordem:
            (num, nome), aisp = chave
            v = acumulado[chave]
            if len(v) < 26 or sum(v[0:12]) != v[12] or sum(v[13:25]) != v[25]:
                descartadas += 1
                continue
            for a, serie in ((ano - 1, v[0:12]), (ano, v[13:25])):
                for mes, x in enumerate(serie, start=1):
                    reg.append(dict(relatorio=ano, ano=a, mes=mes, tabela=num, indicador=nome, aisp=aisp, valor=x))
        print(f"  {ano}: {descartadas} séries descartadas por não fecharem a soma")
        salvar_csv(pd.DataFrame(reg), PASTA_OUT / f"cape_estatistico_criminal_aisp_mensal_{ano}.csv")


# ---------------------------------------------------------------- drogas apreendidas 2025
def converter_drogas():
    drogas = [("maconha", "kg"), ("cocaina", "kg"), ("crack", "kg"), ("ecstasy", "comprimidos"), ("lsd", "pontos")]
    reg = []
    for ln in pdf_para_texto(PASTA_IN / "cape_drogas_apreendidas_municipios_2025.pdf").splitlines():
        m = re.match(r"\s*(\d+)\s+AISP\s+(.+?)\s{2,}([\d.,\s]+)$", ln.rstrip())
        if not m:
            continue
        v = [numero_br(t) for t in m.group(3).split()]
        if len(v) < 65:
            continue
        municipio = re.sub(r"\s*[–-]\s*Sede AISP", "", m.group(2)).strip()
        for k, (droga, unidade) in enumerate(drogas):
            for mes, x in enumerate(v[12 * k:12 * k + 12], start=1):
                reg.append(dict(ano=2025, mes=mes, aisp=int(m.group(1)), municipio=municipio, droga=droga, unidade=unidade, quantidade=x))
    df = pd.DataFrame(reg).drop_duplicates(["aisp", "municipio", "droga", "mes"])
    salvar_csv(df, PASTA_OUT / "cape_drogas_apreendidas_municipios_mensal_2025.csv")


def main():
    print("CAPE -> CSV")
    converter_mortes()
    converter_estatistico()
    converter_drogas()


if __name__ == "__main__":
    main()
