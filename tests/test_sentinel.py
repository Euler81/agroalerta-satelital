"""Pruebas sin internet, con imágenes sintéticas generadas en el momento."""
import io
import json

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import transform_geom

from agroalerta import sentinel

# Cuadrado de 200 m en UTM 20S, cerca de Pergamino
X, Y = 718000, 6252000
LOTE = transform_geom("EPSG:32720", "EPSG:4326", {
    "type": "Polygon",
    "coordinates": [[[X, Y], [X + 200, Y], [X + 200, Y + 200], [X, Y + 200], [X, Y]]],
})


def escena(carpeta, aplicado, scl=4):
    valores = {"red": (1000, 10), "nir": (4000, 10), "nir08": (3000, 20),
               "swir16": (2000, 20), "scl": (scl, 20)}
    assets = {}
    for banda, (valor, res) in valores.items():
        ruta = carpeta / f"{banda}_{scl}_{aplicado}.tif"
        lado = 600 // res
        # Sin desplazamiento aplicado, el número crudo trae 1000 de más
        dn = valor if banda == "scl" or aplicado else valor + 1000
        with rasterio.open(ruta, "w", driver="GTiff", width=lado, height=lado, count=1,
                           dtype="uint16", crs="EPSG:32720",
                           transform=from_origin(X - 200, Y + 400, res, res)) as dst:
            dst.write(np.full((lado, lado), dn, dtype="uint16"), 1)
        assets[banda] = {"href": str(ruta),
                         "raster:bands": [{"scale": 0.0001, "offset": -0.1}]}
    return {"id": "SINTETICA", "assets": assets, "properties": {
        "datetime": "2023-01-15T14:00:00Z", "earthsearch:boa_offset_applied": aplicado}}


@pytest.mark.parametrize("aplicado", [True, False])
def test_indices_sin_doble_desplazamiento(tmp_path, aplicado):
    fila = sentinel.observar(escena(tmp_path, aplicado), LOTE)
    assert fila["ndvi"] == pytest.approx(0.6)
    assert fila["ndmi"] == pytest.approx(0.2)
    assert fila["pct_valido"] == 100.0


def test_nubes_dejan_sin_valores(tmp_path):
    fila = sentinel.observar(escena(tmp_path, True, scl=9), LOTE)
    assert np.isnan(fila["ndvi"]) and fila["pct_valido"] == 0.0


def test_lote_demasiado_grande():
    grande = {"type": "Polygon",
              "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]]}
    with pytest.raises(ValueError, match="demasiado grande"):
        sentinel.observar({}, grande)


def test_busqueda_sigue_paginas():
    paginas = [
        {"features": [{"id": "a"}], "links": [{"rel": "next", "body": {"next": "x"}}]},
        {"features": [{"id": "b"}], "links": []},
    ]

    def abrir(pedido, timeout):
        return io.BytesIO(json.dumps(paginas.pop(0)).encode())

    ids = [e["id"] for e in sentinel.buscar_escenas(LOTE, "2023-01-01", "2023-01-31", abrir)]
    assert ids == ["a", "b"]


def test_serie_se_guarda_y_se_reutiliza(tmp_path, monkeypatch):
    una = escena(tmp_path, True)
    monkeypatch.setattr(sentinel, "buscar_escenas", lambda *a: [una, una])
    primera = sentinel.serie_lote("L1", LOTE, "2023-01-01", "2023-01-31", tmp_path)
    monkeypatch.setattr(sentinel, "buscar_escenas", lambda *a: pytest.fail("no debe buscar"))
    segunda = sentinel.serie_lote("L1", LOTE, "2023-01-01", "2023-01-31", tmp_path)
    assert len(primera) == len(segunda) == 1


def test_recorte_color_natural_y_ndvi(tmp_path):
    una = escena(tmp_path, True)
    una["assets"]["green"] = una["assets"]["blue"] = una["assets"]["red"]
    natural, ndvi = sentinel.recorte(una, LOTE, margen_m=100)
    assert natural.shape == ndvi.shape and natural.shape[2] == 3
    fila, columna = natural.shape[0] // 2, natural.shape[1] // 2
    assert natural[fila, columna].tolist() == [85, 85, 85]
    assert ndvi[fila, columna].tolist() == [127, 188, 65]
    assert (natural == 255).all(axis=-1).any()  # contorno del lote


def test_ndvi_descartado_en_gris():
    rgb = sentinel.colorear_ndvi(np.array([[0.6, 0.6]]), np.array([[True, False]]))
    assert rgb[0, 1].tolist() == list(sentinel.COLOR_DESCARTADO)
