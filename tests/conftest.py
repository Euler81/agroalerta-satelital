# Importar antes las librerías pesadas evita que la primera prueba de la app
# agote su tiempo de espera por la carga en frío.
import folium  # noqa: F401
import pandas  # noqa: F401
import streamlit_folium  # noqa: F401
