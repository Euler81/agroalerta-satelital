from datetime import datetime

import pandas as pd


def validar_geojson(data):
    if not isinstance(data, dict) or data.get("type") != "FeatureCollection":
        raise ValueError("El archivo debe ser un FeatureCollection.")
    
    features = data.get("features", [])
    if not features:
        raise ValueError("El archivo no contiene lotes (features).")
    
    lotes = []
    ids_vistos = set()
    
    for i, feature in enumerate(features):
        props = feature.get("properties", {})
        lote_id = props.get("lote_id")
        cultivo = props.get("cultivo")
        geom = feature.get("geometry", {})
        
        if not lote_id:
            raise ValueError(f"Lote en índice {i}: falta lote_id.")
        if lote_id in ids_vistos:
            raise ValueError(f"Lote {lote_id}: ID repetido.")
        ids_vistos.add(lote_id)
        
        if not cultivo:
            raise ValueError(f"Lote {lote_id}: falta cultivo.")
        
        fecha = props.get("fecha_siembra")
        if fecha:
            try:
                datetime.strptime(fecha, "%Y-%m-%d")
            except ValueError:
                raise ValueError(f"Lote {lote_id}: fecha_siembra inválida (formato esperado AAAA-MM-DD).")
        
        if geom.get("type") not in ["Polygon", "MultiPolygon"]:
            raise ValueError(f"Lote {lote_id}: tipo de geometría no soportado.")
        
        coords = geom.get("coordinates")
        if not coords:
            raise ValueError(f"Lote {lote_id}: faltan coordenadas.")
            
        # Validación polígono
        # Nota: No se detectan polígonos que se cruzan a sí mismos
        for ring in (coords if geom["type"] == "Polygon" else coords[0]):
            for pt in ring:
                if not (-180 <= pt[0] <= 180 and -90 <= pt[1] <= 90):
                    raise ValueError(f"Lote {lote_id}: coordenadas fuera de rango.")
            
            if len(ring) < 4:
                raise ValueError(f"Lote {lote_id}: el anillo debe tener al menos 4 puntos.")
            if ring[0] != ring[-1]:
                raise ValueError(f"Lote {lote_id}: anillo sin cerrar.")
        
        lotes.append({"lote_id": lote_id, "cultivo": cultivo, "fecha_siembra": fecha})
        
    return pd.DataFrame(lotes)
