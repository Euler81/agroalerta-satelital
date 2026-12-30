"""Sentinel-2 L2A desde Earth Search: NDVI y NDMI por lote.

No genera alertas: solo entrega observaciones con fecha, fuente y calidad.
"""
import hashlib
import json
import math
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

URL_BUSQUEDA = "https://earth-search.aws.element84.com/v1/search"
COLECCION = "sentinel-2-l2a"
FUENTE = "Copernicus Sentinel-2 L2A (Earth Search)"
BANDAS = ("red", "nir", "nir08", "swir16", "scl")
CLASES_VALIDAS = (4, 5)  # SCL: vegetación y suelo desnudo
MINIMO_VALIDO = 0.6
MAX_LADO_GRADOS = 0.1
COLUMNAS = ["lote_id", "fecha", "ndvi", "ndmi", "pct_valido", "escena", "fuente"]


def limites(geometria):
    """Devuelve (oeste, sur, este, norte) de un Polygon o MultiPolygon."""
    poligonos = geometria["coordinates"]
    if geometria["type"] == "Polygon":
        poligonos = [poligonos]
    puntos = [p for poligono in poligonos for anillo in poligono for p in anillo]
    xs, ys = [p[0] for p in puntos], [p[1] for p in puntos]
    return min(xs), min(ys), max(xs), max(ys)


def buscar_escenas(geometria, inicio, fin, abrir=urllib.request.urlopen, max_paginas=5):
    """Busca escenas que tocan el lote entre dos fechas (AAAA-MM-DD)."""
    consulta = {
        "collections": [COLECCION],
        "bbox": list(limites(geometria)),
        "datetime": f"{inicio}T00:00:00Z/{fin}T23:59:59Z",
        "limit": 100,
    }
    escenas = []
    for _ in range(max_paginas):
        pedido = urllib.request.Request(
            URL_BUSQUEDA,
            data=json.dumps(consulta).encode(),
            headers={"Content-Type": "application/json"},
        )
        with abrir(pedido, timeout=30) as respuesta:
            pagina = json.load(respuesta)
        escenas += pagina.get("features", [])
        siguiente = next((x for x in pagina.get("links", []) if x.get("rel") == "next"), None)
        if not siguiente or "body" not in siguiente:
            return escenas
        consulta = siguiente["body"]
    raise ValueError("Demasiadas escenas: elegí un período más corto.")


def escala_y_desplazamiento(escena, banda):
    """Escala de reflectancia sin aplicar dos veces el desplazamiento.

    En sentinel-2-l2a, si earthsearch:boa_offset_applied es verdadero, el
    desplazamiento ya está restado aunque raster:bands lo siga declarando.
    """
    info = (escena["assets"][banda].get("raster:bands") or [{}])[0]
    if "scale" not in info:
        raise ValueError(f"La escena {escena.get('id')} no informa la escala.")
    if escena["properties"].get("earthsearch:boa_offset_applied"):
        return info["scale"], 0.0
    return info["scale"], info.get("offset", 0.0)


def _indice(a, b):
    suma = a + b
    return np.where(suma > 0, (a - b) / np.where(suma > 0, suma, 1), np.nan)


def observar(escena, geometria):
    """Lee solo el recorte del lote y devuelve medianas de NDVI y NDMI."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.features import geometry_mask
    from rasterio.transform import from_origin
    from rasterio.warp import transform_geom
    from rasterio.windows import from_bounds

    oeste, sur, este, norte = limites(geometria)
    if max(este - oeste, norte - sur) > MAX_LADO_GRADOS:
        raise ValueError("El lote es demasiado grande (más de unos 10 km de lado).")

    # Grilla común de 20 m, la de la clasificación SCL
    with rasterio.open(escena["assets"]["scl"]["href"]) as scl:
        forma_lote = transform_geom("EPSG:4326", scl.crs, geometria)
    x0, y0, x1, y1 = limites(forma_lote)
    x0, y0 = math.floor(x0 / 20) * 20, math.floor(y0 / 20) * 20
    x1, y1 = math.ceil(x1 / 20) * 20, math.ceil(y1 / 20) * 20
    forma = (int((y1 - y0) / 20), int((x1 - x0) / 20))
    transformacion = from_origin(x0, y1, 20, 20)
    dentro = geometry_mask([forma_lote], forma, transformacion, invert=True)

    datos = {}
    for banda in BANDAS:
        with rasterio.open(escena["assets"][banda]["href"]) as src:
            datos[banda] = src.read(
                1,
                window=from_bounds(x0, y0, x1, y1, src.transform),
                out_shape=forma,
                boundless=True,
                fill_value=0,
                resampling=Resampling.nearest if banda == "scl" else Resampling.average,
            )

    valido = dentro & np.isin(datos["scl"], CLASES_VALIDAS)
    for banda in BANDAS[:-1]:
        valido &= datos[banda] > 0
    fraccion = float(valido.sum() / dentro.sum()) if dentro.any() else 0.0

    ndvi = ndmi = np.nan
    if fraccion >= MINIMO_VALIDO:
        refl = {}
        for banda in BANDAS[:-1]:
            escala, despl = escala_y_desplazamiento(escena, banda)
            refl[banda] = datos[banda][valido].astype("float64") * escala + despl
        ndvi = float(np.nanmedian(_indice(refl["nir"], refl["red"])))
        ndmi = float(np.nanmedian(_indice(refl["nir08"], refl["swir16"])))

    return {
        "fecha": escena["properties"]["datetime"][:10],
        "ndvi": ndvi,
        "ndmi": ndmi,
        "pct_valido": round(100 * fraccion, 1),
        "escena": escena["id"],
        "fuente": FUENTE,
    }


def serie_lote(lote_id, geometria, inicio, fin, carpeta="data/processed", avance=None):
    """Serie por fecha de un lote. Guarda el resultado para no descargarlo otra vez."""
    clave = hashlib.sha256(
        json.dumps([geometria, str(inicio), str(fin)], sort_keys=True).encode()
    ).hexdigest()[:16]
    archivo = Path(carpeta) / f"s2_{clave}.csv"
    if archivo.exists():
        tabla = pd.read_csv(archivo)
        tabla["lote_id"] = lote_id
        return tabla

    escenas = buscar_escenas(geometria, inicio, fin)
    filas = []
    for i, escena in enumerate(escenas, 1):
        filas.append({"lote_id": lote_id, **observar(escena, geometria)})
        if avance:
            avance(i / len(escenas))
    tabla = pd.DataFrame(filas, columns=COLUMNAS)
    if tabla.empty:
        return tabla
    # Si hay varias escenas en un día, queda la de más píxeles válidos
    tabla = tabla.sort_values(["fecha", "pct_valido"]).drop_duplicates("fecha", keep="last")
    archivo.parent.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(archivo, index=False)
    return tabla.reset_index(drop=True)
