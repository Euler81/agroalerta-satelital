import json

import streamlit as st

from agroalerta.ingesta import validar_geojson

st.set_page_config(page_title="AgroAlerta Satelital")
st.title("AgroAlerta Satelital")

uploaded_file = st.file_uploader("Cargar lotes (GeoJSON)", type=["json", "geojson"])

if uploaded_file is not None:
    try:
        data = json.load(uploaded_file)
        df = validar_geojson(data)
        st.success("Lotes cargados correctamente")
        st.dataframe(df)
    except (ValueError, json.JSONDecodeError) as e:
        st.error(f"Error al cargar archivo: {e}")
else:
    st.subheader("Sin datos cargados")



