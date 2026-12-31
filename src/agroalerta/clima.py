"""Lluvia diaria CHIRPS v3 (rnl) en el píxel (~5 km) del centro del lote.

Fuente: Climate Hazards Center, UC Santa Barbara.
"""
import json
import math
from pathlib import Path

import pandas as pd

from agroalerta.sentinel import limites

URL = ("/vsicurl/https://data.chc.ucsb.edu/products/CHIRPS/v3.0/daily/final/rnl/"
       "{a}/chirps-v3.0.rnl.{a}.{m:02d}.{d:02d}.tif")


def leer_lluvia(fecha, geometria):
    """mm del día, o None si no hay dato válido o falla la lectura."""
    import rasterio
    from rasterio.windows import Window

    oeste, sur, este, norte = limites(geometria)
    dia = pd.Timestamp(fecha)
    try:
        with rasterio.open(URL.format(a=dia.year, m=dia.month, d=dia.day)) as src:
            fila, columna = src.index((oeste + este) / 2, (sur + norte) / 2)
            if not (0 <= fila < src.height and 0 <= columna < src.width):
                return None
            valor = float(src.read(1, window=Window(columna, fila, 1, 1))[0, 0])
    except rasterio.errors.RasterioError:
        return None
    return valor if math.isfinite(valor) and valor >= 0 else None


def serie_lluvia(geometria, inicio, fin, carpeta="data/processed", avance=None):
    """Guarda cada día apenas se lee; los huecos se reintentan la próxima vez."""
    oeste, sur, este, norte = limites(geometria)
    archivo = Path(carpeta) / f"lluvia_{(oeste + este) / 2:.3f}_{(sur + norte) / 2:.3f}.json"
    guardado = json.loads(archivo.read_text()) if archivo.exists() else {}
    fechas = pd.date_range(inicio, fin).strftime("%Y-%m-%d")
    archivo.parent.mkdir(parents=True, exist_ok=True)
    for i, fecha in enumerate(fechas, 1):
        if fecha not in guardado:
            valor = leer_lluvia(fecha, geometria)
            if valor is not None:
                guardado[fecha] = valor
                archivo.write_text(json.dumps(guardado))
        if avance:
            avance(i / len(fechas))
    return pd.Series({f: guardado.get(f) for f in fechas}, dtype="float64")


def acumulado(lluvia, fecha, dias):
    """(mm, días faltantes). Sin total si falta algún día."""
    rango = pd.date_range(end=fecha, periods=dias).strftime("%Y-%m-%d")
    valores = lluvia.reindex(rango)
    faltantes = int(valores.isna().sum())
    return (None if faltantes else float(valores.sum())), faltantes
