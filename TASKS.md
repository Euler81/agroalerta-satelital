# Tareas
## Fase 0: confirmar (equipo)
- [x] Elegir partido (Pergamino), cultivo (soja) y campañas (2022/23 vs históricas)
- [ ] Conseguir un asesor o productor que valide el problema
- [ ] Verificar acceso, cobertura y licencia de cada fuente
- [ ] Confirmar plazo (8 semanas) y bases de la convocatoria, si aplica
## Fase 1: base
- [x] Estructura, dependencias y app vacía | Aceptación: instalar, pytest y ruff terminan sin errores; la app abre.
- [ ] Carga y validación de lotes (RF-01) | Aceptación: pruebas con GeoJSON válido e inválido.
- [ ] Series por lote (RF-02) | Aceptación: prueba con faltantes que conserva fuente y fecha.
- [ ] Anomalías (RF-03) | Aceptación: caso sintético detectado sin usar fechas futuras.
- [ ] Semáforo y ranking (RF-04, RF-05) | Aceptación: pruebas de los cuatro estados y del orden.
## Fase 2: producto
- [ ] Mapa y tablero (RF-06)`n- [ ] Modo demostraci�n (RF-07) | Aceptaci�n: el sistema carga los datos de prueba (`tests/data/demo_lotes.geojson`) en el tablero. | Aceptación: mapa y ranking muestran el mismo estado.
- [ ] Unir los módulos y probar de punta a punta | Aceptación: desde archivos de ejemplo se obtiene el tablero completo.
- [ ] Validar con una campaña pasada | Aceptación: informe de aciertos, falsas alarmas y anticipación.
## Fase 3: entrega
- [ ] Probar en una copia limpia del repositorio
- [ ] Probar con datos reales y actualizar README

# Tareas
## Fase 0: confirmar (equipo)
- [ ] Elegir partido, cultivo y campañas
- [ ] Conseguir un asesor o productor que valide el problema
- [ ] Verificar acceso, cobertura y licencia de cada fuente
- [ ] Confirmar plazo y bases de la convocatoria, si aplica
## Fase 1: base
- [ ] Estructura, dependencias y app vacía | Aceptación: instalar, pytest y ruff terminan sin errores; la app abre.
- [ ] Carga y validación de lotes (RF-01) | Aceptación: pruebas con GeoJSON válido e inválido.
- [ ] Series por lote (RF-02) | Aceptación: prueba con faltantes que conserva fuente y fecha.
- [ ] Anomalías (RF-03) | Aceptación: caso sintético detectado sin usar fechas futuras.
- [ ] Semáforo y ranking (RF-04, RF-05) | Aceptación: pruebas de los cuatro estados y del orden.
## Fase 2: producto
- [ ] Mapa y tablero (RF-06)`n- [ ] Modo demostraci�n (RF-07) | Aceptaci�n: el sistema carga los datos de prueba (`tests/data/demo_lotes.geojson`) en el tablero. | Aceptación: mapa y ranking muestran el mismo estado.
- [ ] Unir los módulos y probar de punta a punta | Aceptación: desde archivos de ejemplo se obtiene el tablero completo.
- [ ] Validar con una campaña pasada | Aceptación: informe de aciertos, falsas alarmas y anticipación.
## Fase 3: entrega
- [ ] Probar en una copia limpia del repositorio
- [ ] Probar con datos reales y actualizar README

## Sentinel-2
- [ ] RF-08: verificar la conexión real con lotes de ejemplo | Aceptación: aparece al menos una fecha útil o un mensaje claro.
