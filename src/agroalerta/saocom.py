"""Humedad de suelo SAOCOM (PSM de CONAE) leída de archivos descargados."""
import io
import math
import re
import urllib.error
import urllib.request
import zipfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.io import MemoryFile
from rasterio.windows import Window

from agroalerta.sentinel import limites

NODATA = 0
MASCARA = 255
PATRON = re.compile(r"_(PSM|PSMKR)_(\d{8})_v\d+\.(zip|tif)$")
# (límite superior excluido, nombre, color). Los límites del manual se superponen:
# cada límite se asigna a la clase superior, salvo 100.
CLASES = [
    (2, "Extremadamente seco", (165, 0, 38)),
    (16, "Seco", (244, 109, 67)),
    (84, "Normal", (102, 189, 99)),
    (98, "Húmedo", (67, 147, 195)),
    (101, "Extremadamente húmedo", (49, 54, 149)),
]


def clasificar_saocom(valor):
    if valor is None or valor < 1 or valor > 100:
        return "Sin clase"
    return next(nombre for limite, nombre, _ in CLASES if valor < limite)


URL_DESCARGA = "https://geodescargas.conae.gov.ar/descargas/productos/"


def descargar(fecha, carpeta, abrir=urllib.request.urlopen):
    """Baja el mapa de una fecha; intenta el PSM y, si no existe, el krigeado."""
    for producto in ("PSM", "PSMKR"):
        nombre = f"CONAE_MOD_MHS_DSS_{producto}_{fecha:%Y%m%d}_v001.zip"
        try:
            with abrir(URL_DESCARGA + nombre, timeout=60) as respuesta:
                contenido = respuesta.read(50_000_000)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                continue
            raise
        if not zipfile.is_zipfile(io.BytesIO(contenido)):
            raise ValueError("CONAE no devolvió un archivo .zip válido.")
        destino = Path(carpeta)
        destino.mkdir(parents=True, exist_ok=True)
        (destino / nombre).write_bytes(contenido)
        return destino / nombre
    raise ValueError(f"CONAE no tiene un mapa para el {fecha:%d/%m/%Y}.")


def listar_archivos(carpeta):
    """Un archivo por fecha, de la más reciente a la más antigua."""
    candidatos = []
    for ruta in Path(carpeta).glob("*"):
        hallado = PATRON.search(ruta.name)
        if hallado:
            fecha = datetime.strptime(hallado[2], "%Y%m%d").date()
            candidatos.append((fecha, hallado[1] == "PSM", ruta.suffix == ".tif", ruta))
    por_fecha = {}
    for fecha, sin_krigear, _, ruta in sorted(candidatos):
        por_fecha[fecha] = {"ruta": ruta, "fecha": fecha, "krigeado": not sin_krigear}
    return [por_fecha[f] for f in sorted(por_fecha, reverse=True)]


def buscar_archivo(carpeta):
    """El más reciente; si hay dos del mismo día, prefiere el PSM sin krigear."""
    return next(iter(listar_archivos(carpeta)), None)


@contextmanager
def _abrir(ruta):
    ruta = Path(ruta)
    if ruta.suffix != ".zip":
        with rasterio.open(ruta) as src:
            yield src
        return
    with zipfile.ZipFile(ruta) as z:
        tif = next((n for n in z.namelist() if n.lower().endswith(".tif")), None)
        if tif is None:
            raise ValueError(f"{ruta.name} no contiene un archivo .tif")
        contenido = z.read(tif)
    with MemoryFile(contenido) as memoria, memoria.open() as src:
        yield src


def leer_valor_lote(geometria, ruta):
    """Mediana de los píxeles válidos; si el lote no cubre un centro, el píxel central."""
    if not Path(ruta).exists():
        return None
    oeste, sur, este, norte = limites(geometria)
    with _abrir(ruta) as src:
        fila, columna = src.index((oeste + este) / 2, (sur + norte) / 2)
        if not (0 <= fila < src.height and 0 <= columna < src.width):
            return None
        izq, arriba = ~src.transform * (oeste, norte)
        der, abajo = ~src.transform * (este, sur)
        col0, fil0 = max(int(izq), 0), max(int(arriba), 0)
        col1, fil1 = min(int(der) + 1, src.width), min(int(abajo) + 1, src.height)
        ventana = Window(col0, fil0, col1 - col0, fil1 - fil0)
        datos = src.read(1, window=ventana)
        dentro = geometry_mask(
            [geometria], datos.shape, src.window_transform(ventana), invert=True
        )
        if not dentro.any():
            datos = src.read(1, window=Window(columna, fila, 1, 1))
            dentro = np.ones_like(datos, dtype=bool)
    validos = datos[dentro & (datos != NODATA) & (datos <= 100)]
    return float(np.median(validos)) if validos.size else None


def colorear(datos):
    """RGBA por clase; sin dato y máscara quedan transparentes."""
    rgba = np.zeros((*datos.shape, 4), dtype=np.uint8)
    inferior = 1
    for limite, _, color in CLASES:
        rgba[(datos >= inferior) & (datos < limite)] = (*color, 255)
        inferior = limite
    return rgba


def capa(geometrias, ruta, margen=0.05):
    """Imagen y límites [[sur, oeste], [norte, este]] alrededor de los lotes."""
    cajas = [limites(g) for g in geometrias]
    with _abrir(ruta) as src:
        izq, arriba = ~src.transform * (min(c[0] for c in cajas) - margen,
                                        max(c[3] for c in cajas) + margen)
        der, abajo = ~src.transform * (max(c[2] for c in cajas) + margen,
                                       min(c[1] for c in cajas) - margen)
        col0, fil0 = max(math.floor(izq), 0), max(math.floor(arriba), 0)
        col1, fil1 = min(math.ceil(der), src.width), min(math.ceil(abajo), src.height)
        if col1 <= col0 or fil1 <= fil0:
            return None
        ventana = Window(col0, fil0, col1 - col0, fil1 - fil0)
        datos = src.read(1, window=ventana)
        oeste, sur, este, norte = rasterio.windows.bounds(ventana, src.transform)
    return colorear(datos), [[sur, oeste], [norte, este]]
