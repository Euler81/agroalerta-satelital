# Arquitectura (propuesta, sin implementar)
## Flujo
lotes GeoJSON + series satelitales y de clima -> limpieza -> comparación histórica -> prioridad -> tablero
## Módulos
| Módulo | Responsabilidad | Entrada | Salida |
|---|---|---|---|
| ingesta | Validar y leer archivos | GeoJSON, CSV | tablas |
| indicadores | Agregar por lote y fecha | observaciones | series |
| anomalias | Comparar con años anteriores | series | desvíos y confianza |
| prioridad | Asignar estado y orden | desvíos | ranking con motivo |
| app | Mapa, series y ranking | ranking | tablero |
## Datos (tablas o formatos)
- lotes.geojson: lote_id, cultivo, fecha_siembra (opcional), geometría en WGS84.
- observaciones.csv: lote_id, fecha, variable, valor, unidad, fuente, calidad.
- alertas.csv: lote_id, fecha, estado, puntaje, confianza, motivo.
## Decisiones técnicas
| Decisión | Motivo | Alternativa descartada |
|---|---|---|
| Python y Streamlit | Prototipo rápido | Frontend separado |
| Reglas estadísticas primero | Explicables y sin datos etiquetados | Modelo de aprendizaje desde el inicio |
| CSV y GeoJSON locales | Simple para el MVP | Base de datos espacial |
| Procesar imágenes fuera del MVP y cargar series | Reduce dependencias | Descarga automática de ráster |
## Limitaciones conocidas
No diagnostica causas. Los umbrales no están calibrados. No funciona en tiempo real.

## Sentinel-2 (`src/agroalerta/sentinel.py`)
GeoJSON -> búsqueda STAC -> recorte de imágenes (rasterio, grilla de 20 m) -> máscara SCL ->
NDVI y NDMI -> CSV en `data/processed/`. Reemplaza la decisión de no procesar imágenes en el MVP.

## SAOCOM (`src/agroalerta/saocom.py`)
Mediana por lote y capa por clases. Límites: cada límite pasa a la clase superior (2, 16, 84, 98); 100 es extremadamente húmedo. No cambia el estado del lote.

## Sentinel-1 (`src/agroalerta/sentinel1.py`)
VV y VH promediados en potencia lineal y mostrados en dB, con órbita. No estima humedad ni anegamiento.

## Calidad e historial
Marcas ok, dudoso, pendiente y sin_datos en `calidad.py` (umbrales sin calibrar). Lluvia por lote en `clima.py`. Historial: `python -m agroalerta.procesar_lote LOTE INICIO FIN`.
