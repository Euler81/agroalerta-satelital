import pytest


def test_cargar_valido():
    from agroalerta.ingesta import validar_geojson
    data = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"lote_id": "L1", "cultivo": "soja", "fecha_siembra": "2023-10-15"},
                "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [0, 1], [1, 1], [1, 0], [0, 0]]]}
            }
        ]
    }
    df = validar_geojson(data)
    assert len(df) == 1


def test_rechazar_archivo_no_featurecollection():
    from agroalerta.ingesta import validar_geojson
    with pytest.raises(ValueError, match="El archivo debe ser un FeatureCollection."):
        validar_geojson({"type": "Feature"})


def test_rechazar_sin_lotes():
    from agroalerta.ingesta import validar_geojson
    with pytest.raises(ValueError, match="El archivo no contiene lotes"):
        validar_geojson({"type": "FeatureCollection", "features": []})


def test_rechazar_lote_id_faltante():
    from agroalerta.ingesta import validar_geojson
    data = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"cultivo": "soja"}, "geometry": {"type": "Polygon", "coordinates": [[[0,0],[0,1],[1,1],[0,0]]]}}]}
    with pytest.raises(ValueError, match="falta lote_id"):
        validar_geojson(data)


def test_rechazar_lote_repetido():
    from agroalerta.ingesta import validar_geojson
    data = {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "properties": {"lote_id": "L1", "cultivo": "soja"}, "geometry": {"type": "Polygon", "coordinates": [[[0,0],[0,1],[1,1],[0,0]]]}},
            {"type": "Feature", "properties": {"lote_id": "L1", "cultivo": "maíz"}, "geometry": {"type": "Polygon", "coordinates": [[[0,0],[0,1],[1,1],[0,0]]]}}
        ]
    }
    with pytest.raises(ValueError, match="ID repetido"):
        validar_geojson(data)


def test_rechazar_cultivo_faltante():
    from agroalerta.ingesta import validar_geojson
    data = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"lote_id": "L1"}, "geometry": {"type": "Polygon", "coordinates": [[[0,0],[0,1],[1,1],[0,0]]]}}]}
    with pytest.raises(ValueError, match="falta cultivo"):
        validar_geojson(data)


def test_rechazar_fecha_invalida():
    from agroalerta.ingesta import validar_geojson
    data = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"lote_id": "L1", "cultivo": "soja", "fecha_siembra": "15-10-2023"}, "geometry": {"type": "Polygon", "coordinates": [[[0,0],[0,1],[1,1],[0,0]]]}}]}
    with pytest.raises(ValueError, match="fecha_siembra inválida"):
        validar_geojson(data)


def test_rechazar_geometria_no_admitida():
    from agroalerta.ingesta import validar_geojson
    data = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"lote_id": "L1", "cultivo": "soja"}, "geometry": {"type": "Point", "coordinates": [0,0]}}]}
    with pytest.raises(ValueError, match="tipo de geometría no soportado"):
        validar_geojson(data)


def test_rechazar_anillo_menos_4_puntos():
    from agroalerta.ingesta import validar_geojson
    data = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"lote_id": "L1", "cultivo": "soja"}, "geometry": {"type": "Polygon", "coordinates": [[[0,0],[0,1],[0,0]]]}}]}
    with pytest.raises(ValueError, match="al menos 4 puntos"):
        validar_geojson(data)


def test_rechazar_anillo_abierto():
    from agroalerta.ingesta import validar_geojson
    data = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"lote_id": "L1", "cultivo": "soja"}, "geometry": {"type": "Polygon", "coordinates": [[[0,0],[0,1],[1,1],[1,0]]]}}]}
    with pytest.raises(ValueError, match="anillo sin cerrar"):
        validar_geojson(data)


def test_rechazar_coordenadas_fuera_rango():
    from agroalerta.ingesta import validar_geojson
    data = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"lote_id": "L1", "cultivo": "soja"}, "geometry": {"type": "Polygon", "coordinates": [[[-200, 0], [0, 100], [1, 1], [0, 0]]]}}]}
    with pytest.raises(ValueError, match="coordenadas fuera de rango"):
        validar_geojson(data)
