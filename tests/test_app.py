import json

from streamlit.testing.v1 import AppTest


def test_app_starts():
    at = AppTest.from_file("../app/main.py").run()
    assert len(at.exception) == 0
    assert at.title[0].value == "AgroAlerta Satelital"
    assert at.subheader[0].value == "Sin datos cargados"
    assert len(at.file_uploader) > 0


def test_json_mal_formado():
    at = AppTest.from_file("../app/main.py").run()
    at.file_uploader[0].upload(content=b"{invalid json", filename="malo.json")
    at.run()
    assert len(at.exception) == 0
    assert len(at.error) > 0
    assert "Error al cargar archivo" in str(at.error[0].value)


def test_archivo_vacio():
    at = AppTest.from_file("../app/main.py").run()
    at.file_uploader[0].upload(content=b"", filename="vacio.json")
    at.run()
    assert len(at.exception) == 0
    assert len(at.error) > 0
    assert "Error al cargar archivo" in str(at.error[0].value)


def test_mapa_con_lotes_multiple():
    data = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"lote_id": "L1", "cultivo": "soja"},
                "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [0, 1], [1, 1], [1, 0], [0, 0]]]}
            },
            {
                "type": "Feature",
                "properties": {"lote_id": "L2", "cultivo": "maíz"},
                "geometry": {"type": "Polygon", "coordinates": [[[2, 2], [2, 3], [3, 3], [3, 2], [2, 2]]]}
            },
            {
                "type": "Feature",
                "properties": {"lote_id": "L3", "cultivo": "trigo"},
                "geometry": {"type": "Polygon", "coordinates": [[[4, 4], [4, 5], [5, 5], [5, 4], [4, 4]]]}
            }
        ]
    }
    
    at = AppTest.from_file("../app/main.py").run()
    at.file_uploader[0].upload(content=json.dumps(data).encode(), filename="varios_lotes.geojson")
    at.run()
    
    assert len(at.exception) == 0
    df = at.dataframe[0].value
    assert len(df) == 3
    
    lote_ids = set(df["lote_id"].values)
    assert lote_ids == {"L1", "L2", "L3"}
    
    cultivos = set(df["cultivo"].values)
    assert cultivos == {"soja", "maíz", "trigo"}
    
    # Verificar cada lote tiene su cultivo correcto
    l1 = df[df["lote_id"] == "L1"].iloc[0]
    assert l1["cultivo"] == "soja"
    
    l2 = df[df["lote_id"] == "L2"].iloc[0]
    assert l2["cultivo"] == "maíz"
    
    l3 = df[df["lote_id"] == "L3"].iloc[0]
    assert l3["cultivo"] == "trigo"
