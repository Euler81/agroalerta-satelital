import json

from streamlit.testing.v1 import AppTest


def test_app_starts():
    at = AppTest.from_file("../app/main.py").run()
    assert not at.exception
    assert at.title[0].value == "AgroAlerta Satelital"
    assert at.subheader[0].value == "Sin datos cargados"
    assert len(at.file_uploader) > 0


def test_mapa_con_lotes():
    data = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"lote_id": "L1", "cultivo": "soja"},
                "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [0, 1], [1, 1], [1, 0], [0, 0]]]}
            }
        ]
    }
    
    at = AppTest.from_file("../app/main.py").run()
    # En versiones recientes de Streamlit, upload requiere filename y content
    at.file_uploader[0].upload(content=json.dumps(data).encode(), filename="sintetico.geojson")
    at.run()
    
    assert not at.exception
    assert at.dataframe[0].value.iloc[0]["lote_id"] == "L1"
