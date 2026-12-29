# AGENTS.md: reglas para agentes de IA

## Proyecto
AgroAlerta Satelital: detecta anomalías por lote (estrés hídrico y anegamiento) con datos
satelitales y meteorológicos, y prioriza dónde revisar primero.

## Leer en este orden
PRD.md, ARCHITECTURE.md, DATA_SOURCES.md, TASKS.md

## Estructura (prevista; todavía no hay código)
    app/              tablero Streamlit
    src/agroalerta/   ingesta, indicadores, anomalías, prioridad
    tests/            pruebas y datos sintéticos rotulados
    data/raw/         datos descargados (no se versionan)

## Comandos (válidos cuando se complete la Fase 1; entorno: Python 3.12)
    Instalar:  python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
    Ejecutar:  PYTHONPATH=src streamlit run app/main.py
    Probar:    PYTHONPATH=src pytest
    Lint:      ruff check .
En Windows, activar con .venv\Scripts\activate y definir PYTHONPATH aparte.

## Forma de trabajo
- Una tarea de TASKS.md por vez, en una rama, con su prueba.
- Antes de marcarla como hecha, ejecutar pruebas y lint y mostrar la salida textual.
- Probar también que el programa se ejecuta, no solo los tests.
- Informar lo que falló o quedó sin verificar.

## Reglas del dominio
- Una anomalía indica dónde revisar; no diagnostica la causa.
- Cada alerta muestra fecha del dato, fuente y nivel de confianza.
- Sin datos suficientes, el estado es "sin datos", nunca "normal".
- Los datos sintéticos se usan solo en pruebas y demos, y se rotulan en pantalla.
- Calcular la historia de cada lote solo con fechas anteriores a la evaluada.

## Preguntar antes de
Borrar archivos, cambiar el alcance o las dependencias, hacer merge a la rama principal,
reescribir historial, publicar o gastar dinero.

## Nunca
- Inventar datos, resultados o requisitos.
- Debilitar o eliminar pruebas para que pasen.
- Usar push --force.
- Versionar secretos, datos personales o archivos pesados.
- Publicar ubicaciones o datos de lotes reales sin permiso de su titular.
