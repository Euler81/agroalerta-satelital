# AgroAlerta Satelital

**Detectar a tiempo, decidir mejor.** Seguimiento satelital de lotes para la región pampeana argentina.

> **Estado: prototipo en desarrollo.** Consulta y muestra datos satelitales por lote. Todavía **no detecta anomalías ni genera alertas**, y no está validado con datos de campo.

## Qué hace hoy
- Carga lotes desde un archivo GeoJSON y rechaza archivos inválidos con un mensaje.
- Consulta **Sentinel-2** y calcula NDVI y NDMI por lote y fecha.
- Muestra imágenes de color natural y NDVI.
- Muestra la humedad de suelo **SAOCOM** (PSM de CONAE) por fecha.
- Consulta el radar **Sentinel-1** (VV y VH).
- Incluye un modo demostración con datos sintéticos rotulados.

| Satélite | Estado |
|---|---|
| Sentinel-2 | Conectado, consulta a pedido (requiere internet) |
| SAOCOM | Descarga por fecha desde la app |
| Sentinel-1 | Consulta a pedido (puede requerir cuenta) |

## Alcance inicial
Pergamino, soja y estrés hídrico. Campaña de prueba 2022/23.

## Instalación (Windows, Python 3.13)
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Uso
```powershell
$env:PYTHONPATH="src"
streamlit run app/main.py
```
1. Cargá `data/ejemplos/lotes_ejemplo_pergamino.geojson` (polígonos inventados, no son lotes reales).
2. Elegí un lote y un período, y tocá **Consultar Sentinel-2**.
3. Elegí una fecha y tocá **Ver imágenes**.

Para SAOCOM, elegí la fecha en el panel lateral y tocá **Descargar mapa**.

Si Sentinel-1 pide cuenta, definí tu clave antes de abrir la app, sin guardarla en el repositorio:
`$env:PC_SDK_SUBSCRIPTION_KEY="tu-clave"`.

## Pruebas
```powershell
python -m pytest -v
ruff check .
```
Las pruebas usan datos sintéticos y no necesitan internet.

## Cómo leer los datos
- **NDVI** se asocia al vigor de la vegetación y **NDMI** a su contenido de agua.
- Se usan píxeles de vegetación o suelo; con menos del 60 % válido no se informa valor.
- **SAOCOM** es un percentil frente al historial, no un porcentaje de humedad. Su píxel mide cerca de 1 km.

## Limitaciones y próximos pasos
- Falta comparar con campañas anteriores para detectar anomalías.
- Falta validar con un asesor y con observaciones de campo.
- Una señal indica dónde mirar, no diagnostica la causa.

## Atribuciones
- Contiene datos Copernicus Sentinel modificados.
- Sentinel-1 RTC: Catalyst y Microsoft, CC BY 4.0.
- Producto SAOCOM® - ©CONAE - año de adquisición. Todos los derechos reservados.
- Fondo del mapa: Esri World Imagery.

## Documentación
[Requisitos](PRD.md) · [Arquitectura](ARCHITECTURE.md) · [Tareas](TASKS.md) · [Fuentes](DATA_SOURCES.md) · [Cambios](CHANGELOG.md)

## Licencia
A definir.
