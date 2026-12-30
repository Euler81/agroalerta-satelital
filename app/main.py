import json
from datetime import date
from html import escape

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from agroalerta.ingesta import validar_geojson
from agroalerta.sentinel import limites, serie_lote

# Colores distinguibles también por luminosidad; el nombre siempre se escribe
ESTADO_COLOR = {
    "Urgente": "#ff7a45",
    "Atención": "#ffd166",
    "Normal": "#3ecf8e",
    "Sin datos": "#aab4ae",
}
DEMO = [
    ("DEMO-URGENTE", "soja", "Urgente", "Desvío fuerte, revisar primero", 0.88, -60.54),
    ("DEMO-ATENCION", "maíz", "Atención", "Cambio que conviene seguir", 0.72, -60.56),
    ("DEMO-NORMAL", "soja", "Normal", "Sin desvíos relevantes", 0.95, -60.58),
    ("DEMO-SIN-DATOS", "trigo", "Sin datos", "Información insuficiente", 0.0, -60.52),
]
CAMPOS = ["lote_id", "cultivo", "estado", "motivo", "confianza"]

st.set_page_config(page_title="AgroAlerta Satelital", page_icon="🛰️", layout="wide")
st.title("AgroAlerta Satelital")
st.markdown("**Pergamino · Soja · Estrés hídrico** — detectar a tiempo, decidir mejor")


def activar_demo():
    st.session_state["modo_demo"] = True


def datos_demo():
    tabla = pd.DataFrame([dict(zip(CAMPOS, fila[:5])) for fila in DEMO])
    features = []
    for fila in DEMO:
        x = fila[5]
        anillo = [[x, -33.90], [x, -33.89], [x + 0.01, -33.89], [x + 0.01, -33.90], [x, -33.90]]
        features.append({
            "type": "Feature",
            "properties": dict(zip(CAMPOS, fila[:5])),
            "geometry": {"type": "Polygon", "coordinates": [anillo]},
        })
    return tabla, {"type": "FeatureCollection", "features": features}


def series_demo(estado):
    """Curvas inventadas y fijas, solo para mostrar el diseño."""
    fechas = pd.date_range("2022-11-01", periods=10, freq="15D")
    base = [0.22, 0.28, 0.38, 0.50, 0.63, 0.72, 0.78, 0.76, 0.68, 0.55]
    caida = {"Urgente": 0.05, "Atención": 0.025, "Normal": 0.0}[estado]
    actual = [v - caida * max(i - 3, 0) for i, v in enumerate(base)]
    return pd.DataFrame({"Campaña actual": actual, "Historial": base}, index=fechas)


modo_demo = st.toggle("Modo demostración", key="modo_demo")
tabla = geojson = None

if modo_demo:
    st.warning("DATOS SINTÉTICOS — Modo demostración activado. No describen lotes reales.")
    tabla, geojson = datos_demo()
else:
    archivo = st.file_uploader("Cargar lotes (GeoJSON)", type=["json", "geojson"])
    if archivo is None:
        st.info("Sin datos cargados")
    else:
        try:
            contenido = json.load(archivo)
            tabla = validar_geojson(contenido)
            geojson = contenido
            tabla["estado"] = "Sin datos"
            tabla["motivo"] = "Todavía no hay detección de anomalías"
            tabla["confianza"] = 0.0
            st.success("Lotes cargados. Estado: Sin datos.")
        except (ValueError, json.JSONDecodeError) as error:
            tabla = None
            st.error(f"Error al cargar archivo: {error}")

if tabla is not None:
    for columna, (estado, color) in zip(st.columns(4), ESTADO_COLOR.items()):
        cantidad = int((tabla["estado"] == estado).sum())
        columna.markdown(
            f"<div style='border:1px solid {color};border-top:6px solid {color};"
            f"border-radius:12px;padding:12px 16px'><div>{estado}</div>"
            f"<div style='font-size:2.2rem;font-weight:700;color:{color}'>{cantidad}</div></div>",
            unsafe_allow_html=True,
        )
else:
    for columna, (numero, texto) in zip(
        st.columns(3),
        [("1", "Cargá tus lotes en GeoJSON"), ("2", "Elegí un lote y un período"),
         ("3", "Consultá Sentinel-2")],
    ):
        columna.markdown(f"### {numero}\n{texto}")
    st.button("Probar demostración", on_click=activar_demo)


def dibujar_mapa():
    mapa = folium.Map(location=[-33.89, -60.57], zoom_start=12, tiles=None)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/"
        "MapServer/tile/{z}/{y}/{x}",
        attr="Tiles © Esri — Esri, Maxar, Earthstar Geographics, GIS User Community",
        name="Esri World Imagery",
    ).add_to(mapa)
    if geojson:
        cajas = []
        for feature, (_, fila) in zip(geojson["features"], tabla.iterrows()):
            color = ESTADO_COLOR[fila["estado"]]
            folium.GeoJson(
                feature,
                style_function=lambda _, c=color: {"color": c, "fillColor": c,
                                                   "weight": 3, "fillOpacity": 0.45},
                tooltip=escape(f"{fila['lote_id']} · {fila['cultivo']} · {fila['estado']}"),
            ).add_to(mapa)
            cajas.append(limites(feature["geometry"]))
        mapa.fit_bounds([[min(c[1] for c in cajas), min(c[0] for c in cajas)],
                         [max(c[3] for c in cajas), max(c[2] for c in cajas)]])
    st_folium(mapa, use_container_width=True, height=480, returned_objects=[])
    st.caption("Fondo satelital de referencia: es un mosaico, no una imagen actual.")


if tabla is None:
    dibujar_mapa()
else:
    col_mapa, col_ranking = st.columns([3, 2])
    with col_mapa:
        st.subheader("Mapa")
        dibujar_mapa()
    with col_ranking:
        st.subheader("Ranking")
        st.dataframe(tabla[["lote_id", "cultivo", "estado"]], hide_index=True,
                     width="stretch")

    st.subheader("Detalle del lote")
    elegido = st.selectbox("Lote", tabla["lote_id"].tolist())
    posicion = tabla["lote_id"].tolist().index(elegido)
    lote = tabla.iloc[posicion]
    confianza = f"{lote['confianza']:.0%}" if lote["confianza"] else "sin evaluar"
    st.write(f"**{lote['estado']}** · {lote['motivo']} · Confianza: {confianza}")

    if modo_demo:
        if lote["estado"] == "Sin datos":
            st.write("Sin series para mostrar.")
        else:
            st.caption("Índice de ejemplo (sintético) frente a un historial inventado.")
            st.line_chart(series_demo(lote["estado"]))
    else:
        izquierda, derecha = st.columns(2)
        inicio = izquierda.date_input("Desde", date(2022, 11, 1), min_value=date(2017, 4, 1))
        fin = derecha.date_input("Hasta", date(2023, 3, 31), min_value=date(2017, 4, 1))
        geometria = geojson["features"][posicion]["geometry"]
        pedido = (json.dumps(geometria, sort_keys=True), str(inicio), str(fin))
        if st.button("Consultar Sentinel-2", type="primary", disabled=inicio > fin):
            barra = st.progress(0.0, text="Leyendo imágenes; puede tardar varios minutos.")
            try:
                st.session_state["serie"] = (
                    pedido,
                    serie_lote(elegido, geometria, inicio, fin, avance=barra.progress),
                )
            except Exception as error:  # red, catálogo o lectura de imágenes
                st.error(f"No se pudo consultar Sentinel-2: {error}")
            barra.empty()
        guardado = st.session_state.get("serie")
        if guardado and guardado[0] == pedido:
            serie = guardado[1]
            utiles = serie.dropna(subset=["ndvi", "ndmi"])
            if utiles.empty:
                st.write("Sin observaciones útiles en ese período (nubes o sin cobertura).")
            else:
                ultima = utiles.iloc[-1]
                a, b, c = st.columns(3)
                a.metric("Última imagen útil", str(ultima["fecha"]))
                b.metric("NDVI", f"{ultima['ndvi']:.2f}")
                c.metric("NDMI", f"{ultima['ndmi']:.2f}")
                grafico = utiles.set_index(pd.to_datetime(utiles["fecha"]))[["ndvi", "ndmi"]]
                st.line_chart(grafico)
                st.caption(f"{len(utiles)} de {len(serie)} fechas útiles. Contiene datos "
                           "Copernicus Sentinel modificados. No es una alerta.")
                st.download_button("Descargar CSV", serie.to_csv(index=False),
                                   "sentinel2.csv", "text/csv")

st.divider()
st.caption("Fuentes · Sentinel-2: disponible a pedido · SAOCOM: pendiente · "
           "Sentinel-1: pendiente. Una alerta indica dónde mirar, no diagnostica la causa.")
