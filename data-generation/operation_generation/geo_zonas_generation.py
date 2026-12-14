from math import cos, hypot, pi, radians, sin
from random import Random
from typing import NamedTuple

from catalogos import Catalogos
from operation_generation.calidad import elegir_cantidad_sana


# Generación de zonas implementada con apoyo de Codex (IA).
# Cada zona se ubica a partir de una bodega simulada en su ciudad. El mismo
# desplazamiento define sus coordenadas, su sector y la distancia en línea recta.
# Las zonas urbanas tienden a quedar más cerca y a tener más tráfico que las
# rurales. Los nombres de las zonas y sus referencias de barrio son sintéticos.


# Puntos aproximados basados en https://www.geodatos.net/coordenadas/colombia.
# Cada punto representa la ubicación simulada de la bodega de esa ciudad.
BODEGAS_SIMULADAS = {
    "BOG": (4.61, -74.08),
    "CLO": (3.43, -76.52),
    "BAQ": (10.97, -74.78),
    "MDE": (6.25, -75.57),
    "BGA": (7.13, -73.12),
    "PEI": (4.81, -75.69),
    "MZL": (5.07, -75.51),
    "CTG": (10.40, -75.49),
    "SMR": (11.24, -74.19),
    "CUC": (7.91, -72.50),
}

# En las ciudades costeras simulamos sectores hacia el interior.
DIRECCIONES_COSTERAS = {
    "BAQ": (-pi / 2, -pi / 6),
    "CTG": (-pi / 3, 0),
    "SMR": (-pi / 3, 0),
}


class GeoZona(NamedTuple):
    id_zona: int
    nomb_zona: str
    id_ciud: str
    barrio_referencia: str | None
    latitud_centroide: float
    longitud_centroide: float
    nivel_trafico_prom: int
    dist_bod_km: float
    tipo_zona: str


def _generate_zone(id_zona: int, rng: Random) -> GeoZona:
    id_ciud, _ = Catalogos.CIUDADES[(id_zona - 1) % len(Catalogos.CIUDADES)]
    latitud_bodega, longitud_bodega = BODEGAS_SIMULADAS[id_ciud]
    tipo_zona = rng.choices(("URB", "RUR"), weights=(80, 20), k=1)[0]
    if tipo_zona == "URB":
        radio_km = rng.uniform(0.5, 6)
        trafico = rng.randint(35, 95)
    else:
        radio_km = rng.uniform(6, 15)
        trafico = rng.randint(10, 70)

    angulo = rng.uniform(*DIRECCIONES_COSTERAS.get(id_ciud, (0, 2 * pi)))
    este_km = radio_km * cos(angulo)
    norte_km = radio_km * sin(angulo)
    latitud = latitud_bodega + norte_km / 111.32
    longitud = longitud_bodega + este_km / (111.32 * cos(radians(latitud_bodega)))

    if abs(norte_km) >= abs(este_km):
        sector = "Norte" if norte_km >= 0 else "Sur"
    else:
        sector = "Oriente" if este_km >= 0 else "Occidente"
    referencia = "Barrio" if tipo_zona == "URB" else "Vereda"

    return GeoZona(
        id_zona=id_zona,
        nomb_zona=f"{id_ciud} {sector} {id_zona:03d}",
        id_ciud=id_ciud,
        barrio_referencia=f"{referencia} {sector} {id_zona:03d}",
        latitud_centroide=round(latitud, 6),
        longitud_centroide=round(longitud, 6),
        nivel_trafico_prom=trafico,
        dist_bod_km=round(hypot(este_km, norte_km), 2),
        tipo_zona=tipo_zona,
    )


def generate_anomalous_geo_zonas(
    primer_id: int, cantidad: int, cantidad_nulos: int, rng: Random
) -> list[GeoZona]:
    filas = []
    for indice, id_zona in enumerate(range(primer_id, primer_id + cantidad)):
        zona = _generate_zone(id_zona, rng)
        if indice < cantidad_nulos:
            zona = zona._replace(barrio_referencia=None)
        else:
            zona = zona._replace(nomb_zona=f"  {zona.nomb_zona}  ")
        filas.append(zona)
    return filas


def generate_geo_zonas(cantidad: int, tasa_nulos_no_criticos: float, rng: Random) -> list[GeoZona]:
    cantidad_sanas = elegir_cantidad_sana(cantidad, rng)
    cantidad_anomalas = cantidad - cantidad_sanas
    cantidad_nulos = min(cantidad_anomalas, round(cantidad * tasa_nulos_no_criticos))
    zonas = [_generate_zone(id_zona, rng) for id_zona in range(1, cantidad_sanas + 1)]
    zonas.extend(
        generate_anomalous_geo_zonas(cantidad_sanas + 1, cantidad_anomalas, cantidad_nulos, rng)
    )
    return zonas
