import logging
import tempfile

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


def buscar_escenas(geometria, inicio, fin, abrir=urllib.request.urlopen, max_paginas=5,
                   url=URL_BUSQUEDA, coleccion=COLECCION):
    """Busca escenas que tocan el lote entre dos fechas (AAAA-MM-DD)."""
    consulta = {
        "collections": [coleccion],
        "bbox": list(limites(geometria)),
        "datetime": f"{inicio}T00:00:00Z/{fin}T23:59:59Z",
        "limit": 100,
    }
    escenas = []
    for _ in range(max_paginas):
        pedido = urllib.request.Request(
            url,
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
    """Serie por fecha de un lote. Guarda escenas individuales."""
    carpeta_lote = Path(carpeta) / hashlib.sha256(json.dumps(geometria, sort_keys=True).encode()).hexdigest()[:16]
    carpeta_lote.mkdir(parents=True, exist_ok=True)

    # 1. Recuperar escenas ya procesadas
    existentes = {}
    for archivo in carpeta_lote.glob("*.csv"):
        try:
            df = pd.read_csv(archivo)
            if not df.empty:
                existentes[df.iloc[0]["escena"]] = df
        except Exception:
            archivo.unlink()  # Limpiar corruptos

    # 2. Buscar nuevas escenas
    escenas = buscar_escenas(geometria, inicio, fin)
    
    filas = []
    # Asegurar orden de escenas por fecha para consistencia
    escenas = sorted(escenas, key=lambda x: x["properties"]["datetime"])
    
    for escena in escenas:
        if escena["id"] in existentes:
            filas.append(existentes[escena["id"]])
            continue
            
        try:
            resultado = pd.DataFrame([{"lote_id": lote_id, **observar(escena, geometria)}])
            # Guardar átomico usando nombre temporal único
            temp_path = carpeta_lote / f"{escena['id']}_{hash(escena['id'])}.tmp"
            resultado.to_csv(temp_path, index=False)
            temp_path.replace(carpeta_lote / f"{escena['id']}.csv")
            filas.append(resultado)
        except Exception as e:
            logging.warning(f"Error de lectura {escena['id']}: {e}")
            # No agregamos nada a filas, para que se vuelva a intentar después
        
        if avance:
            avance(len(filas) / len(escenas))
            
    # SI HAY ESCENAS QUE NO SE PUDIERON LEER PERO ESTABAN EN LA BUSQUEDA, 
    # DEBEMOS RETORNAR AUNQUE FALTEN DATOS SI YA TENEMOS ALGO
    # ...
        if not filas:
            return pd.DataFrame(columns=COLUMNAS)
        
        # OBTENEMOS LA LISTA DE ESCENAS A BUSCAR
        # ...


    if not filas:
        return pd.DataFrame(columns=COLUMNAS)
        
    tabla = pd.concat(filas, ignore_index=True)
    return tabla.sort_values(["fecha", "pct_valido"]).drop_duplicates("fecha", keep="last").reset_index(drop=True)


# (NDVI, color): suelo desnudo en marrón, vegetación densa en verde oscuro
ESCALA_NDVI = [
    (0.0, (140, 81, 10)), (0.2, (216, 179, 101)), (0.4, (246, 232, 120)),
    (0.6, (127, 188, 65)), (0.9, (0, 90, 30)),
]
COLOR_DESCARTADO = (130, 130, 130)


def colorear_ndvi(ndvi, valido):
    puntos = [v for v, _ in ESCALA_NDVI]
    rgb = np.stack(
        [np.interp(np.nan_to_num(ndvi), puntos, [c[i] for _, c in ESCALA_NDVI])
         for i in range(3)], axis=-1,
    ).round().astype(np.uint8)
    rgb[~valido] = COLOR_DESCARTADO
    return rgb


def recorte(escena, geometria, margen_m=300):
    """Color natural y NDVI del lote y su entorno, a 10 m, con el lote delineado."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.features import geometry_mask
    from rasterio.transform import from_origin
    from rasterio.warp import transform_geom
    from rasterio.windows import from_bounds

    oeste, sur, este, norte = limites(geometria)
    if max(este - oeste, norte - sur) > MAX_LADO_GRADOS:
        raise ValueError("El lote es demasiado grande (más de unos 10 km de lado).")

    with rasterio.open(escena["assets"]["red"]["href"]) as red:
        forma_lote = transform_geom("EPSG:4326", red.crs, geometria)
    x0, y0, x1, y1 = limites(forma_lote)
    x0 = math.floor((x0 - margen_m) / 20) * 20
    y0 = math.floor((y0 - margen_m) / 20) * 20
    x1 = math.ceil((x1 + margen_m) / 20) * 20
    y1 = math.ceil((y1 + margen_m) / 20) * 20
    forma = (int((y1 - y0) / 10), int((x1 - x0) / 10))

    datos = {}
    for banda in ("red", "green", "blue", "nir", "scl"):
        with rasterio.open(escena["assets"][banda]["href"]) as src:
            datos[banda] = src.read(
                1, window=from_bounds(x0, y0, x1, y1, src.transform), out_shape=forma,
                boundless=True, fill_value=0, resampling=Resampling.nearest,
            )

    refl = {}
    for banda in ("red", "green", "blue", "nir"):
        escala, despl = escala_y_desplazamiento(escena, banda)
        refl[banda] = datos[banda].astype("float64") * escala + despl

    # Realce fijo (reflectancia 0 a 0,3) para poder comparar fechas
    color = np.stack([refl[b] for b in ("red", "green", "blue")], axis=-1)
    color = (np.clip(color / 0.3, 0, 1) * 255).astype(np.uint8)
    color[datos["red"] == 0] = 0

    valido = np.isin(datos["scl"], CLASES_VALIDAS) & (datos["red"] > 0) & (datos["nir"] > 0)
    ndvi = colorear_ndvi(_indice(refl["nir"], refl["red"]), valido)

    dentro = geometry_mask([forma_lote], forma, from_origin(x0, y1, 10, 10), invert=True)
    interior = dentro.copy()
    for eje in (0, 1):
        for paso in (1, -1):
            interior &= np.roll(dentro, paso, axis=eje)
    for imagen in (color, ndvi):
        imagen[dentro & ~interior] = 255

    # Ampliar sin suavizar, para que se vean los píxeles reales
    veces = max(1, 600 // forma[1])
    return tuple(im.repeat(veces, axis=0).repeat(veces, axis=1) for im in (color, ndvi))
