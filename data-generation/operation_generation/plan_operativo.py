from datetime import date, time, timedelta
from random import Random
from typing import NamedTuple

from configuracion import Periodo
from operation_generation.geo_zonas_generation import GeoZona
from operation_generation.ope_conductores_generation import OpeConductor


class Jornada(NamedTuple):
    fecha: date
    conductor: OpeConductor
    zona: GeoZona
    inicio: time
    fin: time
    cupo_envios: int


def planificar_jornadas(
    cantidad_rutas: int,
    cantidad_envios: int,
    periodo: Periodo,
    conductores: list[OpeConductor],
    zonas: list[GeoZona],
    rng: Random,
) -> list[Jornada]:
    if not cantidad_rutas and not cantidad_envios:
        return []

    zonas_por_id = {zona.id_zona: zona for zona in zonas}
    zonas_por_ciudad: dict[str, list[GeoZona]] = {}
    for zona in zonas:
        zonas_por_ciudad.setdefault(zona.id_ciud, []).append(zona)

    # El estado del maestro se usa como filtro para asignar la operación simulada.
    elegibles = [
        conductor for conductor in conductores
        if conductor.activo and conductor.id_ciud_base in zonas_por_ciudad
    ]
    por_fecha = []
    for dia in range((periodo.fin - periodo.inicio).days + 1):
        fecha = periodo.inicio + timedelta(days=dia)
        disponibles = [conductor for conductor in elegibles if conductor.fec_ingreso_cond <= fecha]
        if disponibles:
            por_fecha.append((fecha, disponibles))

    candidatas = [(fecha, conductor) for fecha, lista in por_fecha for conductor in lista]
    cantidad = cantidad_rutas or min(cantidad_envios, len(candidatas))
    if not cantidad or cantidad > len(candidatas):
        raise ValueError("No hay suficientes jornadas de conductor y fecha para el volumen configurado.")

    # Cuando el volumen lo permite, reservamos una jornada para cada fecha disponible.
    base = [(fecha, rng.choice(lista)) for fecha, lista in por_fecha] if cantidad >= len(por_fecha) else []
    reservadas = {(fecha, conductor.id_cond) for fecha, conductor in base}
    restantes = [par for par in candidatas if (par[0], par[1].id_cond) not in reservadas]
    seleccion = base + rng.sample(restantes, cantidad - len(base))
    seleccion.sort(key=lambda par: (par[0], par[1].id_cond))

    pesos = [2 if fecha.month in (11, 12) else 1 for fecha, _ in seleccion]
    peso_total = sum(pesos)
    acumulado = repartidos = 0
    jornadas = []
    for (fecha, conductor), peso in zip(seleccion, pesos):
        acumulado += peso
        asignados = cantidad_envios * acumulado // peso_total
        zona = zonas_por_id.get(conductor.id_zona_asig)
        if zona is None:
            zona = rng.choice(zonas_por_ciudad[conductor.id_ciud_base])
        jornadas.append(Jornada(
            fecha, conductor, zona,
            time(rng.randint(7, 9)), time(rng.randint(16, 19)), asignados - repartidos,
        ))
        repartidos = asignados
    return jornadas
