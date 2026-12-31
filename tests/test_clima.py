"""Pruebas de lluvia sin internet, con GeoTIFF sintéticos."""
import numpy as np
import pandas as pd
import pytest
import rasterio
from rasterio.transform import from_origin

from agroalerta import clima

LOTE = {"type": "Polygon", "coordinates": [[
    [-60.665, -33.82], [-60.661, -33.82], [-60.661, -33.817], [-60.665, -33.817],
    [-60.665, -33.82]]]}


def mapa(tmp_path, monkeypatch, valor):
    datos = np.full((20, 20), 99, dtype="float32")
    datos[int((-33.5 - -33.8185) / 0.05), int((-60.663 - -61.0) / 0.05)] = valor
    ruta = tmp_path / "dia.tif"
    with rasterio.open(ruta, "w", driver="GTiff", width=20, height=20, count=1,
                       dtype="float32", crs="EPSG:4326",
                       transform=from_origin(-61.0, -33.5, 0.05, 0.05)) as dst:
        dst.write(datos, 1)
    monkeypatch.setattr(clima, "URL", str(ruta))


def test_lee_el_pixel_del_lote(tmp_path, monkeypatch):
    mapa(tmp_path, monkeypatch, 12.5)
    assert clima.leer_lluvia("2022-01-01", LOTE) == 12.5


@pytest.mark.parametrize("valor", [-9999, -1, np.nan, np.inf])
def test_valores_invalidos_son_huecos(tmp_path, monkeypatch, valor):
    mapa(tmp_path, monkeypatch, valor)
    assert clima.leer_lluvia("2022-01-01", LOTE) is None


def test_error_de_lectura_es_hueco(tmp_path, monkeypatch):
    monkeypatch.setattr(clima, "URL", str(tmp_path / "no-existe.tif"))
    assert clima.leer_lluvia("2022-01-01", LOTE) is None


def test_serie_guarda_y_reintenta_solo_los_huecos(tmp_path, monkeypatch):
    pedidos = []
    respuestas = {"2022-01-01": 1.0, "2022-01-02": None, "2022-01-03": 0.0}

    def leer(fecha, geometria):
        pedidos.append(fecha)
        return respuestas[fecha]

    monkeypatch.setattr(clima, "leer_lluvia", leer)
    clima.serie_lluvia(LOTE, "2022-01-01", "2022-01-03", tmp_path)
    pedidos.clear()
    serie = clima.serie_lluvia(LOTE, "2022-01-01", "2022-01-03", tmp_path)
    assert pedidos == ["2022-01-02"]
    assert serie["2022-01-03"] == 0.0 and np.isnan(serie["2022-01-02"])


@pytest.mark.parametrize("dias", [10, 30])
def test_acumulados_con_huecos(dias):
    lluvia = pd.Series(1.0, index=pd.date_range("2022-01-01", periods=40).strftime("%Y-%m-%d"))
    assert clima.acumulado(lluvia, "2022-02-09", dias) == (dias, 0)
    lluvia["2022-02-05"] = np.nan
    assert clima.acumulado(lluvia, "2022-02-09", dias) == (None, 1)
