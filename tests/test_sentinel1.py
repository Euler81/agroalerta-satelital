"""Pruebas de Sentinel-1 sin internet, con datos sintéticos."""
import io

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import transform_geom

from agroalerta import sentinel1

X, Y = 718000, 6252000
LOTE = transform_geom("EPSG:32720", "EPSG:4326", {
    "type": "Polygon",
    "coordinates": [[[X, Y], [X + 200, Y], [X + 200, Y + 200], [X, Y + 200], [X, Y]]],
})


def escena(tmp_path, vv=0.1, vh=0.01):
    assets = {}
    for banda, valor in (("vv", vv), ("vh", vh)):
        ruta = tmp_path / f"{banda}.tif"
        with rasterio.open(ruta, "w", driver="GTiff", width=60, height=60, count=1,
                           dtype="float32", crs="EPSG:32720", nodata=-32768,
                           transform=from_origin(X - 200, Y + 400, 10, 10)) as dst:
            dst.write(np.full((60, 60), valor, dtype="float32"), 1)
        assets[banda] = {"href": str(ruta)}
    return {"id": "SINTETICA", "assets": assets, "properties": {
        "datetime": "2023-01-15T09:00:00Z", "sat:orbit_state": "descending",
        "sat:relative_orbit": 68}}


def test_potencia_lineal_a_db(tmp_path):
    fila = sentinel1.observar(escena(tmp_path), LOTE, "")
    assert fila["vv_db"] == pytest.approx(-10) and fila["vh_db"] == pytest.approx(-20)
    assert fila["pct_valido"] == 100.0 and fila["orbita"] == "descending 68"


def test_sin_dato_no_informa_valores(tmp_path):
    fila = sentinel1.observar(escena(tmp_path, vv=-32768, vh=-32768), LOTE, "")
    assert np.isnan(fila["vv_db"]) and fila["pct_valido"] == 0.0


def test_el_error_no_muestra_el_permiso(tmp_path):
    rota = escena(tmp_path)
    rota["assets"]["vv"]["href"] = str(tmp_path / "no-existe.tif")
    with pytest.raises(RuntimeError) as error:
        sentinel1.observar(rota, LOTE, "sig=SECRETO")
    assert "SECRETO" not in str(error.value)


def test_permiso_y_rechazo():
    def correcto(pedido, timeout):
        return io.BytesIO(b'{"token": "abc"}')

    def rechazado(pedido, timeout):
        raise OSError("403")

    assert sentinel1.pedir_permiso(correcto) == "abc"
    with pytest.raises(RuntimeError, match="cuenta"):
        sentinel1.pedir_permiso(rechazado)


def test_serie_no_guarda_el_permiso(tmp_path, monkeypatch):
    una = escena(tmp_path)
    monkeypatch.setattr(sentinel1, "buscar", lambda *a: [una])
    monkeypatch.setattr(sentinel1, "pedir_permiso", lambda: "")
    sentinel1.serie_lote("L1", LOTE, "2023-01-01", "2023-01-31", tmp_path / "salida")
    guardado = next((tmp_path / "salida").iterdir()).read_text()
    assert "sig=" not in guardado and "SINTETICA" in guardado


def test_imagen_de_radar():
    dentro = np.zeros((6, 6), dtype=bool)
    dentro[1:5, 1:5] = True
    rgb = sentinel1.a_grises(np.full((6, 6), 0.1), dentro)
    medio = rgb.shape[0] // 2
    assert rgb[medio, medio].tolist() == [153, 153, 153]
    assert (rgb == (255, 209, 102)).all(axis=-1).any()
