import numpy as np
import pandas as pd

from agroalerta.calidad import aplicar_calidad


def serie(ndvi, paso=5, ndmi=None):
    fechas = pd.date_range("2022-01-01", periods=len(ndvi), freq=f"{paso}D")
    return pd.DataFrame({"fecha": fechas.strftime("%Y-%m-%d"), "ndvi": ndvi,
                         "ndmi": ndmi or [0.05] * len(ndvi)})


def marcas(tabla):
    return aplicar_calidad(tabla)["calidad"].tolist()


def test_pico_aislado():
    assert marcas(serie([0.5, 0.8, 0.52, 0.5])) == ["ok", "dudoso", "ok", "ok"]


def test_pico_solo_de_ndmi():
    tabla = serie([0.5, 0.5, 0.5], ndmi=[0.05, 0.25, 0.05])
    resultado = aplicar_calidad(tabla)
    assert resultado.at[1, "calidad"] == "dudoso"
    assert resultado.at[1, "motivo"] == "salto_ndmi"


def test_cosecha_no_marca_las_fechas_siguientes():
    assert marcas(serie([0.6, 0.62, 0.2, 0.18, 0.19, 0.2])) == ["ok"] * 6


def test_caida_en_dos_pasos():
    assert marcas(serie([0.8, 0.55, 0.3, 0.28])) == ["ok"] * 4


def test_salto_en_la_ultima_fecha():
    assert marcas(serie([0.5, 0.52, 0.1])) == ["ok", "ok", "pendiente"]


def test_ultima_fecha_normal_despues_de_un_dudoso():
    assert marcas(serie([0.57, 0.11, 0.59])) == ["ok", "dudoso", "ok"]


def test_huecos_por_nubes():
    assert marcas(serie([0.5, np.nan, 0.9, np.nan, 0.52])) == [
        "ok", "sin_datos", "dudoso", "sin_datos", "ok"]


def test_hueco_largo_no_compara():
    assert marcas(serie([0.5, 0.9], paso=60)) == ["ok", "ok"]


def test_no_usa_datos_posteriores_a_la_confirmacion():
    tabla = serie([0.5, 0.52, 0.1, 0.55, 0.2, 0.22, 0.6])
    completa = aplicar_calidad(tabla)
    for _, fila in completa[completa["confirmado_en"] != ""].iterrows():
        hasta = aplicar_calidad(tabla[tabla["fecha"] <= fila["confirmado_en"]])
        assert hasta.set_index("fecha").at[fila["fecha"], "calidad"] == fila["calidad"]


def test_no_modifica_los_valores():
    tabla = serie([0.5, 0.9, 0.5])
    assert aplicar_calidad(tabla)["ndvi"].tolist() == [0.5, 0.9, 0.5]
