"""Pruebas de SAOCOM con GeoTIFF sintéticos temporales."""
import base64
import io
import urllib.error
import zipfile
from datetime import date

import folium
import numpy as np
import pytest
import rasterio
from PIL import Image
from rasterio.transform import from_origin

from agroalerta.saocom import (
    buscar_archivo,
    capa,
    clasificar_saocom,
    colorear,
    descargar,
    leer_valor_lote,
)


def cuadrado(x0, y0, x1, y1):
    return {"type": "Polygon",
            "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]}


@pytest.fixture
def tif(tmp_path):
    datos = np.full((10, 10), 38, dtype="uint8")
    datos[0, :4] = [10, 20, 0, 255]
    ruta = tmp_path / "CONAE_MOD_MHS_DSS_PSM_20230131_v001.tif"
    with rasterio.open(ruta, "w", driver="GTiff", width=10, height=10, count=1,
                       dtype="uint8", crs="EPSG:4326", nodata=0,
                       transform=from_origin(-60.5, -33.0, 0.01, 0.01)) as dst:
        dst.write(datos, 1)
    return ruta


@pytest.mark.parametrize("valor, clase", [
    (1, "Extremadamente seco"), (2, "Seco"), (15, "Seco"), (16, "Normal"),
    (83, "Normal"), (84, "Húmedo"), (97, "Húmedo"), (98, "Extremadamente húmedo"),
    (100, "Extremadamente húmedo"), (0, "Sin clase"), (101, "Sin clase"),
    (255, "Sin clase"), (None, "Sin clase"),
])
def test_clases_y_limites(valor, clase):
    assert clasificar_saocom(valor) == clase


def test_mediana_excluye_sin_dato_y_mascara(tif):
    assert leer_valor_lote(cuadrado(-60.5, -33.01, -60.46, -33.0), tif) == 15


def test_lote_menor_que_un_pixel(tif):
    assert leer_valor_lote(cuadrado(-60.452, -33.052, -60.451, -33.051), tif) == 38


def test_fuera_del_mapa(tif):
    assert leer_valor_lote(cuadrado(0, 0, 0.01, 0.01), tif) is None
    assert capa([cuadrado(0, 0, 0.01, 0.01)], tif) is None


def test_sin_dato_y_mascara_son_transparentes():
    rgba = colorear(np.array([[0, 38, 255]], dtype="uint8"))
    assert rgba[0, :, 3].tolist() == [0, 255, 0]


def test_capa_desde_zip(tif, tmp_path):
    comprimido = tmp_path / "CONAE_MOD_MHS_DSS_PSM_20230131_v001.zip"
    with zipfile.ZipFile(comprimido, "w") as z:
        z.write(tif, tif.name)
    tif.unlink()
    lote = cuadrado(-60.46, -33.05, -60.45, -33.04)
    imagen, ((sur, oeste), (norte, este)) = capa([lote], comprimido)
    assert imagen.shape[2] == 4 and sur < -33.05 and norte > -33.04 and oeste < este
    assert leer_valor_lote(lote, comprimido) == 38


def test_elige_el_mas_reciente_y_marca_krigeado(tmp_path):
    for nombre in ("PSM_20230131", "PSMKR_20230131", "PSMKR_20230228"):
        (tmp_path / f"CONAE_MOD_MHS_DSS_{nombre}_v001.zip").touch()
    assert buscar_archivo(tmp_path)["krigeado"] is True
    (tmp_path / "CONAE_MOD_MHS_DSS_PSMKR_20230228_v001.zip").unlink()
    elegido = buscar_archivo(tmp_path)
    assert elegido["krigeado"] is False and str(elegido["fecha"]) == "2023-01-31"
    assert buscar_archivo(tmp_path / "no-existe") is None


def test_el_mapa_conserva_el_color_de_la_clase():
    """Con mercator_project=True folium normalizaba cada canal y el verde salía blanco."""
    imagen = colorear(np.full((3, 3), 38, dtype="uint8"))
    superpuesta = folium.raster_layers.ImageOverlay(image=imagen, bounds=[[0, 0], [1, 1]])
    png = base64.b64decode(superpuesta.url.split(",")[1])
    assert Image.open(io.BytesIO(png)).convert("RGBA").getpixel((1, 1)) == (102, 189, 99, 255)


def test_descarga_prueba_psm_y_luego_krigeado(tmp_path):
    contenido = io.BytesIO()
    with zipfile.ZipFile(contenido, "w") as z:
        z.writestr("mapa.tif", "sintetico")

    def abrir(url, timeout):
        if "_PSM_" in url:
            raise urllib.error.HTTPError(url, 404, "no existe", None, None)
        return io.BytesIO(contenido.getvalue())

    ruta = descargar(date(2023, 1, 31), tmp_path, abrir)
    assert ruta.name == "CONAE_MOD_MHS_DSS_PSMKR_20230131_v001.zip" and ruta.exists()


def test_descarga_rechaza_una_pagina_de_error(tmp_path):
    with pytest.raises(ValueError, match="zip"):
        descargar(date(2023, 1, 31), tmp_path, lambda url, timeout: io.BytesIO(b"<html>"))
    assert not list(tmp_path.iterdir())
