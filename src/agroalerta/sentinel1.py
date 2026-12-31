"""Sentinel-1 RTC (Planetary Computer): retrodispersión VV y VH por lote.

La documentación oficial indica que esta colección requiere cuenta. Sin clave se
intenta el permiso anónimo; con PC_SDK_SUBSCRIPTION_KEY se usa la cuenta propia.
El permiso temporal nunca se guarda ni se muestra.
"""
import hashlib
import json
import math
import os
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from agroalerta.sentinel import MAX_LADO_GRADOS, MINIMO_VALIDO, buscar_escenas, limites

URL_BUSQUEDA = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
URL_PERMISO = "https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel-1-rtc"
COLECCION = "sentinel-1-rtc"
FUENTE = "Sentinel-1 RTC (Planetary Computer)"
COLUMNAS = ["lote_id", "fecha", "vv_db", "vh_db", "pct_valido", "orbita", "escena", "fuente"]


def buscar(geometria, inicio, fin):
    return buscar_escenas(geometria, inicio, fin, url=URL_BUSQUEDA, coleccion=COLECCION)


def pedir_permiso(abrir=urllib.request.urlopen):
    pedido = urllib.request.Request(URL_PERMISO)
    clave = os.environ.get("PC_SDK_SUBSCRIPTION_KEY")
    if clave:
        pedido.add_header("Ocp-Apim-Subscription-Key", clave)
    try:
        with abrir(pedido, timeout=30) as respuesta:
            return json.load(respuesta)["token"]
    except Exception as error:
        raise RuntimeError(
            f"Planetary Computer no otorgó el permiso ({type(error).__name__}). "
            "Puede requerir una cuenta."
        ) from None


def _leer(escena, geometria, permiso, bandas, margen_m=0):
    """Recorte a 10 m de las bandas pedidas y máscara del lote."""
    import rasterio
    from rasterio.features import geometry_mask
    from rasterio.transform import from_origin
    from rasterio.warp import transform_geom
    from rasterio.windows import from_bounds

    oeste, sur, este, norte = limites(geometria)
    if max(este - oeste, norte - sur) > MAX_LADO_GRADOS:
        raise ValueError("El lote es demasiado grande (más de unos 10 km de lado).")

    datos, forma_lote = {}, None
    try:
        for banda in bandas:
            href = escena["assets"][banda]["href"]
            if permiso:
                href = f"{href}?{permiso}"
            with rasterio.open(href) as src:
                if forma_lote is None:
                    forma_lote = transform_geom("EPSG:4326", src.crs, geometria)
                    x0, y0, x1, y1 = limites(forma_lote)
                    x0 = math.floor((x0 - margen_m) / 10) * 10
                    y0 = math.floor((y0 - margen_m) / 10) * 10
                    x1 = math.ceil((x1 + margen_m) / 10) * 10
                    y1 = math.ceil((y1 + margen_m) / 10) * 10
                    forma = (int((y1 - y0) / 10), int((x1 - x0) / 10))
                datos[banda] = src.read(
                    1, window=from_bounds(x0, y0, x1, y1, src.transform),
                    out_shape=forma, boundless=True, fill_value=-32768,
                )
    except rasterio.errors.RasterioError:
        # El mensaje original puede incluir la dirección con el permiso
        raise RuntimeError("No se pudo leer la imagen de radar.") from None
    dentro = geometry_mask([forma_lote], forma, from_origin(x0, y1, 10, 10), invert=True)
    return datos, dentro


def observar(escena, geometria, permiso):
    """Promedia en potencia lineal y recién después pasa a dB."""
    datos, dentro = _leer(escena, geometria, permiso, ("vv", "vh"))
    valido = dentro & (datos["vv"] > 0) & (datos["vh"] > 0)
    fraccion = float(valido.sum() / dentro.sum()) if dentro.any() else 0.0
    valores = {"vv_db": np.nan, "vh_db": np.nan}
    if fraccion >= MINIMO_VALIDO:
        for banda in ("vv", "vh"):
            valores[f"{banda}_db"] = float(10 * np.log10(datos[banda][valido].mean()))
    propiedades = escena["properties"]
    return {
        "fecha": propiedades["datetime"][:10],
        **valores,
        "pct_valido": round(100 * fraccion, 1),
        "orbita": f"{propiedades.get('sat:orbit_state', '?')} "
                  f"{propiedades.get('sat:relative_orbit', '?')}",
        "escena": escena["id"],
        "fuente": FUENTE,
    }


def serie_lote(lote_id, geometria, inicio, fin, carpeta="data/processed", avance=None):
    clave = hashlib.sha256(
        json.dumps([geometria, str(inicio), str(fin)], sort_keys=True).encode()
    ).hexdigest()[:16]
    archivo = Path(carpeta) / f"s1_{clave}.csv"
    if archivo.exists():
        tabla = pd.read_csv(archivo)
        tabla["lote_id"] = lote_id
        return tabla

    escenas = buscar(geometria, inicio, fin)
    if not escenas:
        return pd.DataFrame(columns=COLUMNAS)
    permiso = pedir_permiso()
    filas = []
    for i, escena in enumerate(escenas, 1):
        filas.append({"lote_id": lote_id, **observar(escena, geometria, permiso)})
        if avance:
            avance(i / len(escenas))
    tabla = pd.DataFrame(filas, columns=COLUMNAS)
    tabla = tabla.sort_values(["fecha", "pct_valido"]).drop_duplicates("fecha", keep="last")
    archivo.parent.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(archivo, index=False)
    return tabla.reset_index(drop=True)


def a_grises(vv, dentro):
    """VV en dB con escala fija de -25 a 0; contorno del lote en amarillo."""
    db = 10 * np.log10(np.where(vv > 0, vv, np.nan))
    gris = (np.clip((np.nan_to_num(db, nan=-25.0) + 25) / 25, 0, 1) * 255).astype(np.uint8)
    rgb = np.stack([gris] * 3, axis=-1)
    interior = dentro.copy()
    for eje in (0, 1):
        for paso in (1, -1):
            interior &= np.roll(dentro, paso, axis=eje)
    rgb[dentro & ~interior] = (255, 209, 102)
    veces = max(1, 600 // rgb.shape[1])
    return rgb.repeat(veces, axis=0).repeat(veces, axis=1)


def imagen_escena(geometria, fecha, escena_id):
    escena = next(e for e in buscar(geometria, fecha, fecha) if e["id"] == escena_id)
    datos, dentro = _leer(escena, geometria, pedir_permiso(), ("vv",), margen_m=300)
    return a_grises(datos["vv"], dentro)
