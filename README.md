# AgroAlerta Satelital

**Detectar a tiempo, decidir mejor.** Alertas agrícolas por lote para la región pampeana argentina.

> **Estado: en desarrollo (Fase 1).** Este documento describe lo planificado.

## Contenido
[Problema](#problema) · [Solución](#solución) · [Alcance](#alcance-del-prototipo) · [Datos](#satélites-y-datos) · [Funcionamiento](#funcionamiento) · [Instalación](#instalación) · [Validación](#validación) · [Hoja de ruta](#hoja-de-ruta) · [Limitaciones](#limitaciones)

## Problema
Un asesor o productor no puede recorrer todos los lotes a la vez. AgroAlerta busca indicar cuáles conviene revisar primero ante señales de falta de agua. Esta necesidad es una hipótesis a validar con usuarios.

## Solución
Un tablero web con mapa de lotes, evolución temporal y un ranking de prioridad.

| Estado | Significado |
|---|---|
| Normal | Sin desvíos relevantes |
| Atención | Cambio que conviene seguir |
| Urgente | Desvío fuerte, revisar primero |
| Sin datos | No hay información suficiente para evaluar |

Cada alerta mostrará fecha, fuente, motivo y nivel de confianza.

**Usuarios:** asesores agronómicos (principal), productores, cooperativas y aseguradoras.

## Alcance del prototipo
Propuesta a confirmar por el equipo.

| Aspecto | Definición |
|---|---|
| Zona | Partido de Pergamino, Buenos Aires |
| Cultivo | Soja |
| Problema | Estrés hídrico |
| Campaña de prueba | 2022/23 |
| Comparación | Campañas 2018/19 a 2021/22, según disponibilidad |
| Plazo | 8 semanas, salvo que una convocatoria exija menos |

Quedan fuera: diagnóstico de plagas y enfermedades, predicción de rinde, recomendaciones de riego o insumos y aplicación móvil. El anegamiento queda para una etapa posterior.

## Satélites y datos
| Fuente | Aporte | Etapa |
|---|---|---|
| Sentinel-2 | Imágenes ópticas: vigor y agua en la vegetación | Inicial |
| Registros de lluvia | Contexto meteorológico (proveedor a definir) | Inicial |
| SAOCOM (CONAE) | Radar en banda L: humedad del suelo | Posterior, tras revisar acceso y cobertura |
| Sentinel-1 | Radar: detección de agua en superficie | Posterior (anegamiento) |

El prototipo cargará series ya procesadas; no descargará ni procesará imágenes. Antes de usar cada fuente se revisarán sus condiciones. Ver [DATA_SOURCES.md](DATA_SOURCES.md).

## Funcionamiento
```mermaid
flowchart LR
    A[Lotes y series de datos] --> B[Limpieza]
    B --> C[Comparación histórica]
    C --> D[Prioridad y confianza]
    D --> E[Mapa y ranking]
```

Indicadores principales (bandas de Sentinel-2):

- **NDVI** = (B8 − B4) / (B8 + B4), asociado al vigor.
- **NDMI** = (B8A − B11) / (B8A + B11), asociado al agua en la vegetación.

La primera versión usará reglas estadísticas explicables. Un modelo de aprendizaje automático se evaluará cuando haya datos de campo suficientes.

## Tecnología y estructura
Python 3.13, Streamlit, pandas, NumPy y Folium. Estructura prevista:

```
app/              tablero
src/agroalerta/   ingesta, indicadores, anomalías, prioridad
tests/            pruebas
data/raw/         datos locales, no versionados
```

## Instalación
Por ahora solo instala las dependencias.

```bash
py -3.13 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

La ejecución y las pruebas están disponibles al completar la fase 1. Los comandos previstos figuran en [AGENTS.md](AGENTS.md).

## Validación
Se compararán las alertas de campañas pasadas con observaciones de campo, midiendo:

- aciertos y falsas alarmas;
- problemas no detectados;
- días de anticipación.

Cada evaluación usará solo información anterior a la fecha analizada. Las metas están por definir.

## Hoja de ruta
- [x] Confirmar alcance, usuario colaborador y fuentes
- [ ] Construir la base del proyecto y cargar lotes
- [ ] Calcular series, anomalías y ranking
- [ ] Integrar el mapa y el tablero
- [ ] Validar con una campaña pasada
- [ ] Extender a otras zonas pampeanas, validando cada una

## Limitaciones
- Una anomalía indica dónde mirar, no la causa.
- Las nubes pueden impedir observaciones ópticas.
- Un historial corto produce resultados preliminares.
- Sin datos de campo no se puede medir el acierto de las alertas.
- Los límites y rindes de lotes reales requieren permiso de su titular.

## Documentación
[Requisitos](PRD.md) · [Arquitectura](ARCHITECTURE.md) · [Tareas](TASKS.md) · [Fuentes](DATA_SOURCES.md) · [Cambios](CHANGELOG.md)

## Licencia
A definir.

# AgroAlerta Satelital

**Detectar a tiempo, decidir mejor.** Alertas agrícolas por lote para la región pampeana argentina.

> **Estado: idea, en etapa de diseño.** Todavía no hay código, integración con satélites ni resultados validados. Este documento describe lo planificado.

## Contenido
[Problema](#problema) · [Solución](#solución) · [Alcance](#alcance-del-prototipo) · [Datos](#satélites-y-datos) · [Funcionamiento](#funcionamiento) · [Instalación](#instalación) · [Validación](#validación) · [Hoja de ruta](#hoja-de-ruta) · [Limitaciones](#limitaciones)

## Problema
Un asesor o productor no puede recorrer todos los lotes a la vez. AgroAlerta busca indicar cuáles conviene revisar primero ante señales de falta o exceso de agua. Esta necesidad es una hipótesis a validar con usuarios.

## Solución
Un tablero web con mapa de lotes, evolución temporal y un ranking de prioridad.

| Estado | Significado |
|---|---|
| Normal | Sin desvíos relevantes |
| Atención | Cambio que conviene seguir |
| Urgente | Desvío fuerte, revisar primero |
| Sin datos | No hay información suficiente para evaluar |

Cada alerta mostrará fecha, fuente, motivo y nivel de confianza.

**Usuarios:** asesores agronómicos (principal), productores, cooperativas y aseguradoras.

## Alcance del prototipo
Propuesta a confirmar por el equipo.

| Aspecto | Definición |
|---|---|
| Zona | Partido de Pergamino, Buenos Aires |
| Cultivo | Soja |
| Problema | Estrés hídrico |
| Campaña de prueba | 2022/23 |
| Comparación | Campañas 2018/19 a 2021/22, según disponibilidad |
| Plazo | 8 semanas, salvo que una convocatoria exija menos |

Quedan fuera: diagnóstico de plagas y enfermedades, predicción de rinde, recomendaciones de riego o insumos y aplicación móvil.

## Satélites y datos
| Fuente | Aporte | Etapa |
|---|---|---|
| Sentinel-2 | Imágenes ópticas: vigor y agua en la vegetación | Inicial |
| Registros de lluvia | Contexto meteorológico (proveedor a definir) | Inicial |
| SAOCOM (CONAE) | Radar en banda L: humedad del suelo | Posterior, tras revisar acceso y cobertura |
| Sentinel-1 | Radar: detección de agua en superficie | Posterior, para anegamiento |

El prototipo cargará series ya procesadas; no descargará ni procesará imágenes. Antes de usar cada fuente se revisarán sus condiciones. Ver [DATA_SOURCES.md](DATA_SOURCES.md).

## Funcionamiento
```mermaid
flowchart LR
    A[Lotes y series de datos] --> B[Limpieza]
    B --> C[Comparación histórica]
    C --> D[Prioridad y confianza]
    D --> E[Mapa y ranking]
```

Indicadores principales (bandas de Sentinel-2):

- **NDVI** = (B8 − B4) / (B8 + B4), asociado al vigor.
- **NDMI** = (B8A − B11) / (B8A + B11), asociado al agua en la vegetación.

La primera versión usará reglas estadísticas explicables. Un modelo de aprendizaje automático se evaluará cuando haya datos de campo suficientes.

## Tecnología y estructura
Python 3.13, Streamlit, pandas, NumPy y Folium. Estructura prevista:

```
app/              tablero
src/agroalerta/   ingesta, indicadores, anomalías, prioridad
tests/            pruebas
data/raw/         datos locales, no versionados
```

## Instalación
Por ahora solo instala las dependencias.

```bash
py -3.13 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

La ejecución y las pruebas estarán disponibles al completar la primera fase. Los comandos previstos figuran en [AGENTS.md](AGENTS.md).

## Validación
Se compararán las alertas de campañas pasadas con observaciones de campo, midiendo:

- aciertos y falsas alarmas;
- problemas no detectados;
- días de anticipación.

Cada evaluación usará solo información anterior a la fecha analizada. Las metas están por definir.

## Hoja de ruta
- [ ] Confirmar alcance, usuario colaborador y fuentes
- [ ] Construir la base del proyecto y cargar lotes
- [ ] Calcular series, anomalías y ranking
- [ ] Integrar el mapa y el tablero
- [ ] Validar con una campaña pasada
- [ ] Extender a otras zonas pampeanas, validando cada una

## Limitaciones
- Una anomalía indica dónde mirar, no la causa.
- Las nubes pueden impedir observaciones ópticas.
- Un historial corto produce resultados preliminares.
- Sin datos de campo no se puede medir el acierto de las alertas.
- Los límites y rindes de lotes reales requieren permiso de su titular.

## Documentación
[Requisitos](PRD.md) · [Arquitectura](ARCHITECTURE.md) · [Tareas](TASKS.md) · [Fuentes](DATA_SOURCES.md) · [Cambios](CHANGELOG.md)

## Licencia
A definir.

## Consulta de Sentinel-2
Con un archivo de lotes cargado, elegí un lote y un período y tocá **Consultar Sentinel-2**.
Requiere internet. Se calculan medianas de NDVI y NDMI con píxeles de vegetación o suelo
(clases SCL 4 y 5); con menos del 60 % válido no se informa valor. Los resultados se guardan en
`data/processed/`. No genera alertas. Para probar: `data/ejemplos/lotes_ejemplo_pergamino.geojson`
(polígonos de ejemplo, no son lotes reales).

## Imágenes y capa SAOCOM
- El mapa muestra el PSM de SAOCOM desde data/raw/saocom/ (.zip o .tif descargado a mano).
- "Ver imágenes" muestra color natural y NDVI de Sentinel-2 (requiere internet).
