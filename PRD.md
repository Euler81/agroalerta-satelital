# PRD: AgroAlerta Satelital
## Problema
Productores y asesores necesitan saber qué lotes revisar primero ante falta de agua.
(Hipótesis: validar con usuarios.)
## Objetivo
Prototipo que ordene lotes por urgencia para Pergamino, soja, campañas pasadas.
## Usuarios
Principal: asesor agronómico. Secundarios: productores, cooperativas, aseguradoras.
## Requisitos del MVP
- RF-01 Cargar lotes en GeoJSON | Criterio de aceptación: carga un archivo válido y rechaza uno inválido con un mensaje claro.
- RF-02 Serie temporal por lote (vegetación, humedad, lluvia) | Aceptación: muestra fecha y fuente; los faltantes quedan visibles.
- RF-03 Detectar anomalías contra el historial | Aceptación: identifica las anomalías de un caso sintético conocido.
- RF-04 Semáforo: normal, atención, urgente, sin datos | Aceptación: una prueba cubre los cuatro estados.
- RF-05 Ranking con motivo y confianza | Aceptación: orden reproducible y cada fila explica qué cambió.
- RF-06 Mapa con los estados | Aceptación: los colores coinciden con el ranking.
- RF-07 Modo demostración | Criterio de aceptación: un interruptor, apagado
  por defecto, carga datos sintéticos y muestra el aviso "DATOS SINTÉTICOS".

## Fuera de alcance
Diagnóstico de plagas o enfermedades, predicción de rinde, recomendación de insumos o riego,
app móvil, envío de mensajes, cobertura nacional. (El anegamiento queda para etapas posteriores).
## Criterios de éxito
Medir en campañas pasadas: aciertos, falsas alarmas y días de anticipación. Metas: a definir.
## Restricciones (plazo, presupuesto, licencias, privacidad)
Plazo y presupuesto: 8 semanas. Licencias: revisar cada fuente antes de usarla.
Privacidad: los límites y rindes de los lotes requieren permiso.
## Riesgos
| Riesgo | Mitigación |
|---|---|
| Nubes en imágenes ópticas | Sumar radar y mostrar "sin datos" |
| Falta de datos de campo | Conseguir un asesor colaborador antes de validar |
| Falsas alarmas (siembra, rotación, plagas) | Registrar fecha y cultivo; mostrar confianza |
| Resolución insuficiente en lotes chicos | Definir un tamaño mínimo tras probar |
| Cobertura o acceso de SAOCOM | Verificar antes de depender de esos datos |
## Sin confirmar
- Usuario colaborador y datos de validación.
- Bases, fechas y requisitos de la convocatoria, si se presenta a una.
- Disponibilidad del nombre.

# PRD: AgroAlerta Satelital
## Problema
Productores y asesores necesitan saber qué lotes revisar primero ante falta o exceso de agua.
(Hipótesis: validar con usuarios.)
## Objetivo
Prototipo que ordene lotes por urgencia para un partido, un cultivo (soja o maíz) y campañas pasadas.
## Usuarios
Principal: asesor agronómico. Secundarios: productores, cooperativas, aseguradoras.
## Requisitos del MVP
- RF-01 Cargar lotes en GeoJSON | Criterio de aceptación: carga un archivo válido y rechaza uno inválido con un mensaje claro.
- RF-02 Serie temporal por lote (vegetación, humedad, lluvia) | Aceptación: muestra fecha y fuente; los faltantes quedan visibles.
- RF-03 Detectar anomalías contra el historial | Aceptación: identifica las anomalías de un caso sintético conocido.
- RF-04 Semáforo: normal, atención, urgente, sin datos | Aceptación: una prueba cubre los cuatro estados.
- RF-05 Ranking con motivo y confianza | Aceptación: orden reproducible y cada fila explica qué cambió.
- RF-06 Mapa con los estados | Aceptación: los colores coinciden con el ranking.
## Fuera de alcance
Diagnóstico de plagas o enfermedades, predicción de rinde, recomendación de insumos o riego,
app móvil, envío de mensajes, cobertura nacional.
## Criterios de éxito
Medir en campañas pasadas: aciertos, falsas alarmas y días de anticipación. Metas: a definir.
## Restricciones (plazo, presupuesto, licencias, privacidad)
Plazo y presupuesto: sin confirmar. Licencias: revisar cada fuente antes de usarla.
Privacidad: los límites y rindes de los lotes requieren permiso.
## Riesgos
| Riesgo | Mitigación |
|---|---|
| Nubes en imágenes ópticas | Sumar radar y mostrar "sin datos" |
| Falta de datos de campo | Conseguir un asesor colaborador antes de validar |
| Falsas alarmas (siembra, rotación, plagas) | Registrar fecha y cultivo; mostrar confianza |
| Resolución insuficiente en lotes chicos | Definir un tamaño mínimo tras probar |
| Cobertura o acceso de SAOCOM | Verificar antes de depender de esos datos |
## Sin confirmar
- Partido, cultivo y campañas.
- Usuario colaborador y datos de validación.
- Bases, fechas y requisitos de la convocatoria, si se presenta a una.
- Disponibilidad del nombre.

## Agregado al alcance
- RF-08 Consulta Sentinel-2 por lote | Aceptación: muestra fecha, fuente, NDVI, NDMI y píxeles válidos, sin asignar alertas.
