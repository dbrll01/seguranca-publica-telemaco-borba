"""Funções estatísticas usadas nos notebooks de análise."""
import itertools
import math

import numpy as np
from scipy import stats


def mann_kendall(serie):
    """Teste de tendência de Mann-Kendall (não paramétrico), com correção para empates.
    Retorna tau, z e p-valor bilateral. Tendência significativa se p < 0,05."""
    x = np.asarray(serie, dtype=float)
    x = x[~np.isnan(x)]
    n = len(x)
    s = sum(np.sign(x[j] - x[i]) for i, j in itertools.combinations(range(n), 2))
    _, contagens = np.unique(x, return_counts=True)
    var = (n * (n - 1) * (2 * n + 5) - sum(t * (t - 1) * (2 * t + 5) for t in contagens)) / 18
    z = 0.0 if s == 0 else (s - np.sign(s)) / math.sqrt(var)
    p = 2 * (1 - stats.norm.cdf(abs(z)))
    tau = s / (n * (n - 1) / 2)
    return {"n": n, "tau": round(tau, 3), "z": round(z, 2), "p_valor": round(p, 4)}


def sen_slope(serie):
    """Inclinação de Sen: mediana das inclinações entre todos os pares (robusta a outliers)."""
    x = np.asarray(serie, dtype=float)
    return float(np.median([(x[j] - x[i]) / (j - i) for i, j in itertools.combinations(range(len(x)), 2)]))


def forca_sazonal(sazonal, residuo):
    """Força da sazonalidade (Hyndman & Athanasopoulos): 0 = nenhuma, 1 = toda a variação é sazonal.
    Acima de ~0,4 a sazonalidade é relevante."""
    return max(0.0, 1 - np.var(residuo) / np.var(np.asarray(sazonal) + np.asarray(residuo)))


def bayes_empirico(eventos, pessoas_ano, por=1e5):
    """Suavização bayesiana empírica global (Marshall, 1991): aproxima da média geral as taxas de
    populações pequenas, que oscilam muito por acaso. Retorna a taxa suavizada por `por` habitantes."""
    r = eventos / pessoas_ano
    m = eventos.sum() / pessoas_ano.sum()
    s2 = (pessoas_ano * (r - m) ** 2).sum() / pessoas_ano.sum() - m / pessoas_ano.mean()
    peso = s2 / (s2 + m / pessoas_ano)
    return (m + peso * (r - m)) * por
