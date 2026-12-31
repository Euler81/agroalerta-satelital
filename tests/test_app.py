import json

import numpy as np
import pandas as pd

from streamlit.testing.v1 import AppTest

from agroalerta import sentinel, sentinel1


def test_app_starts():
    # Aumentar timeout debido a la carga del mapa y componentes
    at = AppTest.from_file("../app/main.py", default_timeout=10).run()
    assert len(at.exception) == 0
    assert at.title[0].value == "AgroAlerta Satelital"
    # El archivo no está subido, el código muestra un `st.info`
    assert len(at.file_uploader) > 0
    assert len(at.info) > 0
    assert at.info[0].value == "Sin datos cargados"


def test_json_mal_formado():
    at = AppTest.from_file("../app/main.py", default_timeout=10).run()
    at.file_uploader[0].upload(content=b"{invalid json", filename="malo.json")
    at.run()
    assert len(at.exception) == 0
    assert len(at.error) > 0
    assert "Error al cargar archivo" in str(at.error[0].value)


def test_archivo_vacio():
    at = AppTest.from_file("../app/main.py", default_timeout=10).run()
    at.file_uploader[0].upload(content=b"", filename="vacio.json")
    at.run()
    assert len(at.exception) == 0
    assert len(at.error) > 0
    assert "Error al cargar archivo" in str(at.error[0].value)


def test_mapa_con_lotes_multiple():
    data = {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "properties": {"lote_id": "L1", "cultivo": "soja"}, "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [0, 1], [1, 1], [1, 0], [0, 0]]]}},
            {"type": "Feature", "properties": {"lote_id": "L2", "cultivo": "maíz"}, "geometry": {"type": "Polygon", "coordinates": [[[2, 2], [2, 3], [3, 3], [3, 2], [2, 2]]]}},
            {"type": "Feature", "properties": {"lote_id": "L3", "cultivo": "trigo"}, "geometry": {"type": "Polygon", "coordinates": [[[4, 4], [4, 5], [5, 5], [5, 4], [4, 4]]]}}
        ]
    }
    
    at = AppTest.from_file("../app/main.py", default_timeout=10).run()
    at.file_uploader[0].upload(content=json.dumps(data).encode(), filename="varios_lotes.geojson")
    at.run()
    
    assert len(at.exception) == 0
    assert len(at.dataframe) > 0
    df = at.dataframe[0].value
    assert len(df) == 3
    assert set(df["lote_id"].values) == {"L1", "L2", "L3"}
    assert df.loc[df["lote_id"] == "L1", "cultivo"].iloc[0] == "soja"
    assert df.loc[df["lote_id"] == "L2", "cultivo"].iloc[0] == "maíz"
    assert df.loc[df["lote_id"] == "L3", "cultivo"].iloc[0] == "trigo"

def test_demo_mode_off_by_default():
    at = AppTest.from_file("../app/main.py", default_timeout=10).run()
    assert len(at.exception) == 0
    assert at.toggle[0].value is False
    assert len(at.warning) == 0


def test_demo_mode_on():
    at = AppTest.from_file("../app/main.py", default_timeout=10).run()
    at.toggle[0].set_value(True).run()
    assert len(at.exception) == 0
    assert at.toggle[0].value is True
    assert len(at.warning) > 0
    assert "DATOS SINTÉTICOS" in at.warning[0].value
    
    # Verificar que hay un lote por estado
    df = at.dataframe[0].value
    assert len(df[df['estado'] == 'Normal']) == 1
    assert len(df[df['estado'] == 'Atención']) == 1
    assert len(df[df['estado'] == 'Urgente']) == 1
    assert len(df[df['estado'] == 'Sin datos']) == 1


def test_upload_file_shows_sin_datos():
    data = {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "properties": {"lote_id": "L1", "cultivo": "soja"}, "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [0, 1], [1, 1], [1, 0], [0, 0]]]}}
        ]
    }
    at = AppTest.from_file("../app/main.py", default_timeout=10).run()
    at.file_uploader[0].upload(content=json.dumps(data).encode(), filename="test.geojson")
    at.run()
    assert len(at.exception) == 0
    assert "Sin datos" in at.success[0].value
    df = at.dataframe[0].value
    assert (df['estado'] == 'Sin datos').all()

def test_sin_datos_estado_mapa():
    # Caso donde se carga un GeoJSON pero no hay datos calculados, debe marcarse 'Sin datos' en el mapa
    data = {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "properties": {"lote_id": "L1", "cultivo": "soja"}, "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [0, 1], [1, 1], [1, 0], [0, 0]]]}}
        ]
    }
    at = AppTest.from_file("../app/main.py", default_timeout=10).run()
    at.file_uploader[0].upload(content=json.dumps(data).encode(), filename="test.geojson")
    at.run()
    
    # El estado debe ser 'Sin datos'
    df = at.dataframe[0].value
    assert df.loc[df["lote_id"] == "L1", "estado"].iloc[0] == "Sin datos"


def test_archivo_subido_no_muestra_series_inventadas():
    anillo = [[0, 0], [0, 0.01], [0.01, 0.01], [0.01, 0], [0, 0]]
    data = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"lote_id": "L1", "cultivo": "soja"},
         "geometry": {"type": "Polygon", "coordinates": [anillo]}}]}
    at = AppTest.from_file("../app/main.py", default_timeout=10).run()
    at.file_uploader[0].upload(content=json.dumps(data).encode(), filename="l.geojson")
    at.run()
    assert len(at.exception) == 0
    assert len(at.get("vega_lite_chart")) == 0
    assert any(b.label == "Consultar Sentinel-2" for b in at.button)


def test_boton_activa_demostracion():
    at = AppTest.from_file("../app/main.py", default_timeout=10).run()
    at.button[0].click().run()
    assert len(at.exception) == 0
    assert at.toggle[0].value is True


def test_app_sin_archivo_saocom(tmp_path, monkeypatch):
    monkeypatch.setenv("AGROALERTA_SAOCOM_DIR", str(tmp_path))
    anillo = [[0, 0], [0, 0.01], [0.01, 0.01], [0.01, 0], [0, 0]]
    data = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"lote_id": "L1", "cultivo": "soja"},
         "geometry": {"type": "Polygon", "coordinates": [anillo]}}]}
    at = AppTest.from_file("../app/main.py", default_timeout=10).run()
    at.file_uploader[0].upload(content=json.dumps(data).encode(), filename="l.geojson")
    at.run()
    assert len(at.exception) == 0
    assert any("Sin dato SAOCOM" in m.value for m in at.markdown)


def test_consulta_e_imagenes_sentinel(tmp_path, monkeypatch):
    """Recorre los botones con datos sintéticos, sin internet."""
    serie = pd.DataFrame([{"lote_id": "L1", "fecha": "2023-01-31", "ndvi": 0.4, "ndmi": -0.1,
                           "pct_valido": 100.0, "escena": "S", "fuente": "sintética"}])
    imagen = np.zeros((10, 10, 3), dtype="uint8")
    monkeypatch.setenv("AGROALERTA_SAOCOM_DIR", str(tmp_path))
    monkeypatch.setattr(sentinel, "serie_lote", lambda *a, **k: serie)
    monkeypatch.setattr(sentinel, "buscar_escenas", lambda *a: [{"id": "S"}])
    monkeypatch.setattr(sentinel, "recorte", lambda *a: (imagen, imagen))
    anillo = [[0, 0], [0, 0.01], [0.01, 0.01], [0.01, 0], [0, 0]]
    data = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"lote_id": "L1", "cultivo": "soja"},
         "geometry": {"type": "Polygon", "coordinates": [anillo]}}]}
    at = AppTest.from_file("../app/main.py", default_timeout=10).run()
    at.file_uploader[0].upload(content=json.dumps(data).encode(), filename="l.geojson")
    at.run()
    next(b for b in at.button if b.label == "Consultar Sentinel-2").click().run()
    next(b for b in at.button if b.label == "Ver imágenes").click().run()
    assert len(at.exception) == 0 and len(at.error) == 0
    assert len(at.get("image")) == 2


def test_consulta_sentinel1_en_la_app(tmp_path, monkeypatch):
    """Recorre los botones de radar con datos sintéticos, sin internet."""
    serie = pd.DataFrame([{"lote_id": "L1", "fecha": "2023-01-31", "vv_db": -10.0,
                           "vh_db": -18.0, "pct_valido": 100.0, "orbita": "descending 68",
                           "escena": "S", "fuente": "sintética"}])
    monkeypatch.setenv("AGROALERTA_SAOCOM_DIR", str(tmp_path))
    monkeypatch.setattr(sentinel1, "serie_lote", lambda *a, **k: serie)
    monkeypatch.setattr(sentinel1, "imagen_escena",
                        lambda *a: np.zeros((10, 10, 3), dtype="uint8"))
    anillo = [[0, 0], [0, 0.01], [0.01, 0.01], [0.01, 0], [0, 0]]
    data = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"lote_id": "L1", "cultivo": "soja"},
         "geometry": {"type": "Polygon", "coordinates": [anillo]}}]}
    at = AppTest.from_file("../app/main.py", default_timeout=10).run()
    at.file_uploader[0].upload(content=json.dumps(data).encode(), filename="l.geojson")
    at.run()
    next(b for b in at.button if b.label == "Consultar Sentinel-1").click().run()
    next(b for b in at.button if b.label == "Ver imagen de radar").click().run()
    assert len(at.exception) == 0 and len(at.error) == 0
    assert len(at.get("image")) == 1
