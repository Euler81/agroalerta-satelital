import json

import folium
import numpy as np
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from agroalerta.ingesta import validar_geojson

st.set_page_config(page_title='AgroAlerta Satelital', layout='wide')
st.title('AgroAlerta Satelital')

modo_demo = st.toggle('Modo demostración', value=False)

# Datos de demostración
DEMO_LOTES = pd.DataFrame([
    {'lote_id': 'DEMO-NORMAL', 'cultivo': 'soja', 'estado': 'Normal', 'motivo': 'Sin desvíos relevantes', 'confianza': 0.95},
    {'lote_id': 'DEMO-ATENCION', 'cultivo': 'maíz', 'estado': 'Atención', 'motivo': 'Cambio que conviene seguir', 'confianza': 0.72},
    {'lote_id': 'DEMO-URGENTE', 'cultivo': 'soja', 'estado': 'Urgente', 'motivo': 'Desvío fuerte, revisar primero', 'confianza': 0.88},
    {'lote_id': 'DEMO-SIN-DATOS', 'cultivo': 'trigo', 'estado': 'Sin datos', 'motivo': 'No hay información suficiente para evaluar', 'confianza': 0.00},
])

DEMO_GEOJSON = {
    'type': 'FeatureCollection',
    'features': [
        {'type': 'Feature', 'properties': {'lote_id': 'DEMO-NORMAL', 'cultivo': 'soja', 'estado': 'Normal', 'motivo': 'Sin desvíos relevantes', 'confianza': 0.95}, 'geometry': {'type': 'Polygon', 'coordinates': [[[-60.58, -33.90], [-60.58, -33.89], [-60.57, -33.89], [-60.57, -33.90], [-60.58, -33.90]]]}},
        {'type': 'Feature', 'properties': {'lote_id': 'DEMO-ATENCION', 'cultivo': 'maíz', 'estado': 'Atención', 'motivo': 'Cambio que conviene seguir', 'confianza': 0.72}, 'geometry': {'type': 'Polygon', 'coordinates': [[[-60.56, -33.90], [-60.56, -33.89], [-60.55, -33.89], [-60.55, -33.90], [-60.56, -33.90]]]}},
        {'type': 'Feature', 'properties': {'lote_id': 'DEMO-URGENTE', 'cultivo': 'soja', 'estado': 'Urgente', 'motivo': 'Desvío fuerte, revisar primero', 'confianza': 0.88}, 'geometry': {'type': 'Polygon', 'coordinates': [[[-60.54, -33.90], [-60.54, -33.89], [-60.53, -33.89], [-60.53, -33.90], [-60.54, -33.90]]]}},
        {'type': 'Feature', 'properties': {'lote_id': 'DEMO-SIN-DATOS', 'cultivo': 'trigo', 'estado': 'Sin datos', 'motivo': 'No hay información suficiente para evaluar', 'confianza': 0.00}, 'geometry': {'type': 'Polygon', 'coordinates': [[[-60.52, -33.90], [-60.52, -33.89], [-60.51, -33.89], [-60.51, -33.90], [-60.52, -33.90]]]}}
    ]
}

ESTADO_COLOR = {'Normal': '#2ecc71', 'Atención': '#f1c40f', 'Urgente': '#e74c3c', 'Sin datos': '#95a5a6'}

# Flujo de datos
df_actual = None
geojson_actual = None

if modo_demo:
    st.warning('DATOS SINTÉTICOS — Modo demostración activado.')
    df_actual = DEMO_LOTES.copy()
    geojson_actual = DEMO_GEOJSON
else:
    uploaded_file = st.file_uploader('Cargar lotes (GeoJSON)', type=['json', 'geojson'])
    if uploaded_file is not None:
        try:
            data = json.load(uploaded_file)
            df = validar_geojson(data)
            df['estado'] = 'Sin datos'
            df['motivo'] = ''
            df['confianza'] = 0.0
            df_actual = df
            geojson_actual = data
            st.success('Lotes cargados. Estado: Sin datos.')
        except (ValueError, json.JSONDecodeError) as e:
            st.error(f'Error al cargar archivo: {e}')
    else:
        st.info('Sin datos cargados')

st.divider()

if df_actual is not None and len(df_actual) > 0:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric('Normal', int((df_actual['estado'] == 'Normal').sum()))
    c2.metric('Atención', int((df_actual['estado'] == 'Atención').sum()))
    c3.metric('Urgente', int((df_actual['estado'] == 'Urgente').sum()))
    c4.metric('Sin datos', int((df_actual['estado'] == 'Sin datos').sum()))
else:
    st.info('Cargue GeoJSON o active demo para ver indicadores.')

st.divider()
c_mapa, c_rank = st.columns([2, 1])

with c_mapa:
    st.subheader('Mapa')
    m = folium.Map(location=[-33.89, -60.57], zoom_start=13)
    folium.TileLayer(tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', attr='Esri', name='Esri World Imagery').add_to(m)
    if geojson_actual:
        for feature in geojson_actual['features']:
            p = feature['properties']
            color = ESTADO_COLOR.get(p.get('estado', 'Sin datos'), '#95a5a6')
            folium.GeoJson(feature, style_function=lambda x, c=color: {'fillColor': c, 'color': c}, popup=f"{p.get('lote_id')}: {p.get('estado')}").add_to(m)
    st_folium(m, width=700, height=400)
    st.caption('Fondo satelital de referencia.')

with c_rank:
    st.subheader('Ranking')
    if df_actual is not None:
        st.dataframe(df_actual[['lote_id', 'cultivo', 'estado']], hide_index=True, use_container_width=True)

st.divider()
st.subheader('Detalle del lote')
if df_actual is not None:
    sel = st.selectbox('Lote', df_actual['lote_id'].unique())
    lote = df_actual[df_actual['lote_id'] == sel].iloc[0]
    st.write(f"Estado: {lote['estado']} - Motivo: {lote['motivo']} (Confianza: {lote['confianza']:.0%})")
    
    # Simulación de datos temporales
    fechas = pd.date_range(end=pd.Timestamp.today(), periods=10)
    data = pd.DataFrame({
        'Fecha': fechas,
        'Índice Verde': np.random.uniform(0.3, 0.9, 10),
        'Humedad': np.random.uniform(0.1, 0.4, 10)
    }).set_index('Fecha')
    
    st.line_chart(data)
    
    if modo_demo:
        st.info('Nota: Los datos y gráficos mostrados son de demostración.')

