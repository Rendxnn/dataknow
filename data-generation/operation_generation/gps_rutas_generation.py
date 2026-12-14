from collections.abc import Iterator
from datetime import date, time
from itertools import islice
from random import Random
from typing import NamedTuple

from operation_generation.calidad import marcar_anomalias
from operation_generation.plan_operativo import Jornada


# Generación de rutas implementada con apoyo de Codex (IA).
# Las rutas parten de las mismas jornadas que los envíos. Las horas de
# operación y el vehículo determinan la distancia, y el cupo de envíos
# orienta las paradas. Las bicicletas no tienen consumo de combustible.

# Velocidad operativa aproximada en km/h y consumo en litros por 100 km.
PERFILES_VEHICULO = {
    "MOTO": ((12, 28), 3.2),
    "BICI": ((8, 16), None),
    "VAN": ((10, 25), 10.5),
    "CAMION": ((9, 22), 19.0),
}


class GpsRuta(NamedTuple):
    id_ruta: int
    fec_ruta: date
    hra_inic: time
    hra_fin: time
    km_recorridos: float
    num_paradas_plan: int
    num_paradas_real: int
    desviacion_ruta_km: float
    consumo_combustible: float | None
    id_cond: int | None


def _generate_ruta(id_ruta: int, jornada: Jornada, rng: Random) -> GpsRuta:
    vehiculo = jornada.conductor.tipo_vehi_cond
    # Una ruta con vehículo desconocido mantiene distancia y deja el consumo sin informar.
    rango_velocidad, consumo_por_cien = PERFILES_VEHICULO.get(vehiculo, ((10, 22), None))
    horas = jornada.fin.hour - jornada.inicio.hour
    factor_trafico = 1 - jornada.zona.nivel_trafico_prom / 350
    km = round(horas * rng.uniform(*rango_velocidad) * factor_trafico, 2)
    plan = max(1, round(jornada.cupo_envios * rng.uniform(0.70, 0.95)))
    realizadas = max(0, min(plan, round(plan * rng.uniform(0.75, 1))))
    return GpsRuta(
        id_ruta, jornada.fecha, jornada.inicio, jornada.fin, km,
        plan, realizadas, round(km * rng.uniform(0, 0.18), 2),
        round(km * consumo_por_cien / 100, 1) if consumo_por_cien is not None else None,
        jornada.conductor.id_cond,
    )


def generate_anomalous_gps_ruta(ruta: GpsRuta, indice: int) -> GpsRuta:
    if indice % 3 == 0:
        return ruta._replace(hra_fin=ruta.hra_inic)
    if indice % 3 == 1:
        return ruta._replace(id_cond=None)
    return ruta._replace(num_paradas_plan=0, num_paradas_real=max(1, ruta.num_paradas_real))


def generate_gps_rutas(jornadas: list[Jornada], cantidad: int, rng: Random) -> Iterator[GpsRuta]:
    anomalias = marcar_anomalias(cantidad, rng)
    for id_ruta, jornada in enumerate(islice(jornadas, cantidad), start=1):
        ruta = _generate_ruta(id_ruta, jornada, rng)
        indice_anomalo = next(anomalias)
        if indice_anomalo is not None:
            ruta = generate_anomalous_gps_ruta(ruta, indice_anomalo)
        yield ruta
