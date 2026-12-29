import json

import folium
import streamlit as st
from streamlit_folium import st_folium

from agroalerta.ingesta import validar_geojson

st.set_page_config(page_title="AgroAlerta Satelital", layout="wide")
st.title("AgroAlerta Satelital")

uploaded_file = st.file_uploader("Cargar lotes (GeoJSON)", type=["json", "geojson"])

m = folium.Map(location=[-33.89, -60.57], zoom_start=12)
folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attr="Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community",
    name="Esri World Imagery"
).add_to(m)

if uploaded_file is not None:
    try:
        data = json.load(uploaded_file)
        df = validar_geojson(data)
        st.success("Lotes cargados correctamente")
        
        folium.GeoJson(
            data,
            name="Lotes",
            popup=folium.GeoJsonPopup(fields=["lote_id", "cultivo"])
        ).add_to(m)
        
        st.dataframe(df)
    except (ValueError, json.JSONDecodeError) as e:
        st.error(f"Error al cargar archivo: {e}")
else:
    st.subheader("Sin datos cargados")

st.info("Fondo satelital de referencia (no representa datos actuales)")
st_folium(m, width=1200, height=600)
