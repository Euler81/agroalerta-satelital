"""Historial de un lote desde la consola.

Uso: python -m agroalerta.procesar_lote EJEMPLO-A 2021-11-01 2022-03-31
"""
import argparse
import json

from agroalerta.calidad import aplicar_calidad
from agroalerta.clima import serie_lluvia
from agroalerta.sentinel import serie_lote


def mostrar(nombre):
    return lambda x: print(f"\r{nombre}: {x:.0%}", end="", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("lote")
    p.add_argument("inicio")
    p.add_argument("fin")
    p.add_argument("--archivo", default="data/ejemplos/lotes_ejemplo_pergamino.geojson")
    a = p.parse_args()
    with open(a.archivo, encoding="utf-8") as f:
        lotes = {x["properties"]["lote_id"]: x["geometry"] for x in json.load(f)["features"]}
    geometria = lotes[a.lote]

    tabla = aplicar_calidad(serie_lote(a.lote, geometria, a.inicio, a.fin,
                                       avance=mostrar("Sentinel-2")))
    print()
    print(tabla[["fecha", "ndvi", "ndmi", "pct_valido", "calidad", "motivo"]]
          .to_string(index=False))
    print(tabla["calidad"].value_counts().to_string())

    lluvia = serie_lluvia(geometria, a.inicio, a.fin, avance=mostrar("Lluvia"))
    print(f"\nLluvia: {lluvia.sum():.1f} mm, {lluvia.notna().sum()} de {len(lluvia)} días"
          f" (máximo diario {lluvia.max():.1f} mm)")


if __name__ == "__main__":
    main()
