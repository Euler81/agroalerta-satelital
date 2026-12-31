import json
import os
from datetime import date
from html import escape
from pathlib import Path

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from agroalerta.ingesta import validar_geojson
from agroalerta import sentinel1
from agroalerta.saocom import (
    CLASES,
    capa,
    clasificar_saocom,
    descargar,
    leer_valor_lote,
    listar_archivos,
)
from agroalerta.sentinel import (
    COLOR_DESCARTADO,
    ESCALA_NDVI,
    buscar_escenas,
    limites,
    recorte,
    serie_lote,
)

# Colores distinguibles también por luminosidad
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
CARPETA_SAOCOM = os.environ.get(
    "AGROALERTA_SAOCOM_DIR", Path(__file__).resolve().parents[1] / "data" / "raw" / "saocom"
)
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


def atribucion(fecha):
    return f"Producto SAOCOM® - ©CONAE - {fecha.year}. Todos los derechos reservados"


def leyenda(items):
    st.markdown(" ".join(
        f"<span style='white-space:nowrap;margin-right:14px'><span style='display:inline-block;"
        f"width:12px;height:12px;background:rgb{color}'></span> {nombre}</span>"
        for nombre, color in items), unsafe_allow_html=True)


saocom = None
if not modo_demo:
    with st.sidebar:
        st.header("SAOCOM · CONAE")
        fecha_nueva = st.date_input("Fecha del mapa", date(2023, 1, 31),
                                    min_value=date(2020, 6, 1))
        if st.button("Descargar mapa"):
            try:
                with st.spinner("Descargando de CONAE..."):
                    descargar(fecha_nueva, CARPETA_SAOCOM)
                st.session_state["mapa_saocom"] = fecha_nueva
            except Exception as error:  # red o fecha sin producto
                st.error(f"No se pudo descargar: {error}")
        disponibles = {a["fecha"]: a for a in listar_archivos(CARPETA_SAOCOM)}
        if disponibles:
            elegida = st.selectbox("Mapa en uso", list(disponibles), key="mapa_saocom",
                                   format_func=lambda f: f.strftime("%d/%m/%Y"))
            saocom = disponibles[elegida]
error_saocom = None


def dibujar_mapa():
    global error_saocom
    mapa = folium.Map(location=[-33.89, -60.57], zoom_start=12, tiles=None)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/"
        "MapServer/tile/{z}/{y}/{x}",
        attr="Tiles © Esri — Esri, Maxar, Earthstar Geographics, GIS User Community",
        name="Esri World Imagery",
    ).add_to(mapa)

    imagen = None
    if geojson and saocom:
        try:
            imagen = capa([f["geometry"] for f in geojson["features"]], saocom["ruta"])
        except Exception as error:  # archivo dañado o incompleto
            error_saocom = str(error)
    if imagen:
        folium.raster_layers.ImageOverlay(
            image=imagen[0], bounds=imagen[1], opacity=0.55,
            name=f"SAOCOM {saocom['fecha']:%d/%m/%Y} (píxel de ~1 km)",
        ).add_to(mapa)

    if geojson:
        cajas = []
        for feature, (_, fila) in zip(geojson["features"], tabla.iterrows()):
            color = ESTADO_COLOR[fila["estado"]]
            folium.GeoJson(
                feature,
                style_function=lambda _, c=color: {"color": c, "fillColor": c,
                                                   "weight": 3,
                                                   "fillOpacity": 0.05 if imagen else 0.45},
                tooltip=escape(f"{fila['lote_id']} · {fila['cultivo']} · {fila['estado']}"),
            ).add_to(mapa)
            cajas.append(limites(feature["geometry"]))
        mapa.fit_bounds([[min(c[1] for c in cajas), min(c[0] for c in cajas)],
                         [max(c[3] for c in cajas), max(c[2] for c in cajas)]],
                        padding=(80, 80) if imagen else (0, 0))

    if imagen:
        folium.LayerControl().add_to(mapa)
    st_folium(mapa, use_container_width=True, height=480, returned_objects=[])
    st.caption("Fondo satelital de referencia: es un mosaico, no una imagen actual.")
    if imagen:
        leyenda([(nombre, color) for _, nombre, color in CLASES])
        st.caption(f"Capa SAOCOM del {saocom['fecha']:%d/%m/%Y}: humedad de suelo comparada "
                   f"con el historial. {atribucion(saocom['fecha'])}.")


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

                st.subheader("Imágenes Sentinel-2")
                dia = st.selectbox("Fecha de la imagen", utiles["fecha"].tolist()[::-1])
                fila = utiles[utiles["fecha"] == dia].iloc[0]
                clave = (pedido[0], fila["escena"])
                if st.button("Ver imágenes"):
                    try:
                        with st.spinner("Descargando el recorte..."):
                            escena = next(e for e in buscar_escenas(geometria, dia, dia)
                                          if e["id"] == fila["escena"])
                            st.session_state["imagenes"] = (clave, recorte(escena, geometria))
                    except Exception as error:  # red, catálogo o lectura de imágenes
                        st.error(f"Imagen no disponible: {error}")
                vistas = st.session_state.get("imagenes")
                if vistas and vistas[0] == clave:
                    natural, indice = vistas[1]
                    izq, der = st.columns(2)
                    izq.image(natural, caption=f"Color natural · {dia}", width="stretch")
                    der.image(indice, caption=f"NDVI · {dia}", width="stretch")
                    leyenda([(f"NDVI {valor}", color) for valor, color in ESCALA_NDVI]
                            + [("No usado: nubes, sombras, agua u otros", COLOR_DESCARTADO)])
                    st.caption(f"Contorno blanco: el lote. Píxeles válidos en el lote: "
                               f"{fila['pct_valido']:.0f} %. Contiene datos Copernicus "
                               "Sentinel modificados.")

        st.subheader("Radar · Sentinel-1")
        if st.button("Consultar Sentinel-1", disabled=inicio > fin):
            barra = st.progress(0.0, text="Leyendo radar; puede tardar varios minutos.")
            try:
                st.session_state["radar"] = (
                    pedido,
                    sentinel1.serie_lote(elegido, geometria, inicio, fin, avance=barra.progress),
                )
            except Exception as error:  # red, permiso o lectura
                st.error(f"No se pudo consultar Sentinel-1: {error}")
            barra.empty()
        radar = st.session_state.get("radar")
        if radar and radar[0] == pedido:
            tabla_radar = radar[1]
            utiles_radar = tabla_radar.dropna(subset=["vv_db", "vh_db"])
            if utiles_radar.empty:
                st.write("Sin observaciones de radar útiles en ese período.")
            else:
                ultima = utiles_radar.iloc[-1]
                a, b, c = st.columns(3)
                a.metric("Última pasada útil", str(ultima["fecha"]))
                b.metric("VV (dB)", f"{ultima['vv_db']:.1f}")
                c.metric("VH (dB)", f"{ultima['vh_db']:.1f}")
                st.line_chart(utiles_radar.set_index(
                    pd.to_datetime(utiles_radar["fecha"]))[["vv_db", "vh_db"]])
                if utiles_radar["orbita"].nunique() > 1:
                    st.caption("Hay órbitas distintas: parte de los saltos puede deberse al "
                               "ángulo de observación.")
                st.caption("Retrodispersión del radar; por sí sola no mide humedad ni "
                           "confirma anegamiento. Sentinel-1 RTC (Catalyst, Microsoft), "
                           "CC BY 4.0. Contiene datos Copernicus Sentinel modificados.")
                st.download_button("Descargar CSV de radar", tabla_radar.to_csv(index=False),
                                   "sentinel1.csv", "text/csv")
                if st.button("Ver imagen de radar"):
                    try:
                        with st.spinner("Descargando el recorte..."):
                            st.session_state["imagen_radar"] = (
                                (pedido, ultima["escena"]),
                                sentinel1.imagen_escena(geometria, ultima["fecha"],
                                                        ultima["escena"]),
                            )
                    except Exception as error:
                        st.error(f"Imagen no disponible: {error}")
                vista = st.session_state.get("imagen_radar")
                if vista and vista[0] == (pedido, ultima["escena"]):
                    st.image(vista[1], width=600, caption=f"Radar VV · {ultima['fecha']} · "
                             "oscuro: poca señal (suele incluir agua en calma)")

        st.subheader("Humedad de suelo · SAOCOM")
        if saocom is None:
            st.write("Sin dato SAOCOM: descargá un mapa desde el panel lateral.")
        else:
            try:
                percentil = leer_valor_lote(geometria, saocom["ruta"])
            except Exception as error:  # archivo dañado o incompleto
                percentil, error_saocom = None, str(error)
            if error_saocom:
                st.error(f"No se pudo leer el archivo SAOCOM: {error_saocom}")
            elif percentil is None:
                st.write("Sin dato SAOCOM en la ubicación del lote.")
            else:
                tipo = " · interpolado (krigeado)" if saocom["krigeado"] else ""
                st.write(f"Fecha del archivo: {saocom['fecha']:%d/%m/%Y} · Percentil: "
                         f"{percentil:.0f} · Clase: {clasificar_saocom(percentil)}{tipo}")
                st.caption("Independiente del período de Sentinel-2. Píxel de ~1 km. "
                           f"{atribucion(saocom['fecha'])}.")

st.divider()
estado_saocom = (f"archivo descargado del {saocom['fecha']:%d/%m/%Y}"
                 if saocom and not error_saocom else "sin archivo cargado")
st.caption(f"Fuentes · Sentinel-2: disponible a pedido · SAOCOM: {estado_saocom} · "
           "Sentinel-1: disponible a pedido. Una alerta indica dónde mirar, no diagnostica "
           "la causa.")
