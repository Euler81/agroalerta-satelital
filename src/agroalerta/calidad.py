"""Marcas de calidad de la serie. No borra ni modifica valores.

ok        se puede usar en el historial
dudoso    salto que la observación siguiente revierte (posible nube o sombra)
pendiente salto que todavía no tiene una observación que lo confirme
sin_datos no hay valor

Límite conocido: dos imágenes malas seguidas se toman como un cambio real.
"""
import pandas as pd

# Umbrales sin calibrar
UMBRAL = {"ndvi": 0.2, "ndmi": 0.15}
MAX_DIAS = 30


def _salta(a, b):
    return [i for i, umbral in UMBRAL.items() if abs(a[i] - b[i]) > umbral]


def aplicar_calidad(serie):
    """Cada fecha se compara con la última "ok"; la siguiente confirma o descarta.

    confirmado_en es el día en que se pudo decidir: nada antes de esa fecha
    debe tratarse como conocido.
    """
    t = serie.sort_values("fecha").reset_index(drop=True).copy()
    t["calidad"], t["motivo"], t["confirmado_en"] = "sin_datos", "", ""
    dias = pd.to_datetime(t["fecha"])
    con_datos = [i for i in t.index if pd.notna(t.at[i, "ndvi"]) and pd.notna(t.at[i, "ndmi"])]
    referencia = None
    for posicion, i in enumerate(con_datos):
        fecha = t.at[i, "fecha"]
        if referencia is None or (dias[i] - dias[referencia]).days > MAX_DIAS:
            t.loc[i, ["calidad", "motivo", "confirmado_en"]] = "ok", "sin_referencia", fecha
            referencia = i
            continue
        saltos = _salta(t.loc[i], t.loc[referencia])
        if not saltos:
            t.loc[i, ["calidad", "confirmado_en"]] = "ok", fecha
            referencia = i
            continue
        motivo = "salto_" + "_".join(saltos)
        siguiente = next(iter(con_datos[posicion + 1:]), None)
        if siguiente is None or (dias[siguiente] - dias[i]).days > MAX_DIAS:
            t.loc[i, ["calidad", "motivo"]] = "pendiente", motivo
            continue
        vuelve = not _salta(t.loc[siguiente], t.loc[referencia])
        t.loc[i, ["calidad", "motivo", "confirmado_en"]] = (
            "dudoso" if vuelve else "ok", motivo, t.at[siguiente, "fecha"]
        )
        if not vuelve:
            referencia = i
    return t
