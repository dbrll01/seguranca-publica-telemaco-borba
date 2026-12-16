"""Funções auxiliares usadas por todos os módulos."""
import re
import subprocess
import unicodedata

import pandas as pd

from config import RAIZ


def normalizar_nome(nome):
    """'Itapejara d'Oeste' -> 'ITAPEJARA DO OESTE' (sem acento, maiúsculo), para casar nomes entre fontes."""
    s = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode().upper()
    s = " ".join(re.sub(r"[^A-Z ]", " ", s).split())
    return s.replace(" D OESTE", " DO OESTE")


def numero_br(texto):
    """'1.234,5' -> 1234.5 ; '-' ou vazio -> None."""
    t = str(texto).strip()
    if t in ("", "-", "nan"):
        return None
    return float(t.replace(".", "").replace(",", "."))


def pdf_para_texto(caminho_pdf):
    """Texto do PDF preservando o layout das colunas (requer o pdftotext, do poppler)."""
    return subprocess.run(["pdftotext", "-layout", str(caminho_pdf), "-"],
                          capture_output=True, text=True, check=True).stdout


def salvar_csv(df, caminho):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(caminho, index=False, encoding="utf-8")
    print(f"  {caminho.relative_to(RAIZ)}  ({len(df)} linhas)")
