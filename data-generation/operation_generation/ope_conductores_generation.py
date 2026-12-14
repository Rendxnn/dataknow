from datetime import date, timedelta
from hashlib import sha256
from random import Random
from typing import NamedTuple

from catalogos import Catalogos
from configuracion import Periodo
from operation_generation.calidad import elegir_cantidad_sana
from operation_generation.geo_zonas_generation import GeoZona


# Generación de conductores implementada con apoyo de Codex (IA).
# Cada conductor tiene una ciudad base y puede recibir una zona de esa ciudad.
# El tipo de zona influye en el vehículo. La fecha de ingreso permitirá
# filtrar asignaciones anteriores al alta. Los nombres y documentos son sintéticos.

NOMBRES = ("Ana", "Andrés", "Camila", "Daniel", "Elena", "Felipe", "Laura", "Mateo", "Sara", "Sergio")
APELLIDOS = ("Acosta", "Castro", "Díaz", "Herrera", "López", "Mora", "Rojas", "Ruiz", "Suárez", "Vargas")

VEHICULOS = ("MOTO", "BICI", "VAN", "CAMION")
PESOS_VEHICULO_URBANO = (55, 25, 15, 5)
PESOS_VEHICULO_RURAL = (45, 5, 35, 15)


class OpeConductor(NamedTuple):
    id_cond: int
    nomb_cond: str
    apell_cond: str
    num_doc_hash_cond: str
    fec_ingreso_cond: date
    activo: bool
    calif_prom_acum: float | None
    id_zona_asig: int | None
    id_ciud_base: str
    tip_doc_cond: str
    tipo_vehi_cond: str | None


def _generate_conductor(
    id_cond: int, periodo: Periodo, zonas_por_ciudad: dict[str, list[GeoZona]], rng: Random
) -> OpeConductor:
    ciudad, _ = rng.choice(Catalogos.CIUDADES)
    candidatas = zonas_por_ciudad.get(ciudad)
    zona = rng.choice(candidatas) if candidatas and rng.random() < 0.90 else None
    pesos_vehiculo = PESOS_VEHICULO_URBANO
    if zona is not None and zona.tipo_zona == "RUR":
        pesos_vehiculo = PESOS_VEHICULO_RURAL

    if periodo.inicio == date.min or rng.random() < 0.20:
        dias_periodo = (periodo.fin - periodo.inicio).days
        fecha_ingreso = periodo.inicio + timedelta(days=rng.randint(0, dias_periodo))
        calificacion = None
    else:
        dias_antiguedad = rng.randint(1, min(5 * 365, periodo.inicio.toordinal() - 1))
        fecha_ingreso = periodo.inicio - timedelta(days=dias_antiguedad)
        calificacion = round(rng.triangular(1, 5, 4.5), 2)

    documento_sintetico = f"logitrack-conductor-{id_cond}".encode("ascii")
    return OpeConductor(
        id_cond=id_cond,
        nomb_cond=rng.choice(NOMBRES),
        apell_cond=rng.choice(APELLIDOS),
        num_doc_hash_cond=sha256(documento_sintetico).hexdigest()[:11],
        fec_ingreso_cond=fecha_ingreso,
        activo=rng.random() < 0.95,
        calif_prom_acum=calificacion,
        id_zona_asig=zona.id_zona if zona is not None else None,
        id_ciud_base=ciudad,
        tip_doc_cond=rng.choices(("CC", "CE", "PAS"), weights=(90, 7, 3), k=1)[0],
        tipo_vehi_cond=rng.choices(VEHICULOS, weights=pesos_vehiculo, k=1)[0],
    )


def generate_anomalous_ope_conductores(
    primer_id: int,
    cantidad: int,
    periodo: Periodo,
    zonas_por_ciudad: dict[str, list[GeoZona]],
    rng: Random,
) -> list[OpeConductor]:
    campos_y_valores = (("nomb_cond", "   "), ("calif_prom_acum", 5.7), ("tipo_vehi_cond", None))
    filas = []
    for indice, id_cond in enumerate(range(primer_id, primer_id + cantidad)):
        conductor = _generate_conductor(id_cond, periodo, zonas_por_ciudad, rng)
        campo, valor = campos_y_valores[indice % len(campos_y_valores)]
        filas.append(conductor._replace(**{campo: valor}))
    return filas


def generate_ope_conductores(
    cantidad: int, periodo: Periodo, zonas: list[GeoZona], rng: Random
) -> list[OpeConductor]:
    zonas_por_ciudad: dict[str, list[GeoZona]] = {}
    for zona in zonas:
        zonas_por_ciudad.setdefault(zona.id_ciud, []).append(zona)

    cantidad_sanas = elegir_cantidad_sana(cantidad, rng)
    conductores = [
        _generate_conductor(id_cond, periodo, zonas_por_ciudad, rng)
        for id_cond in range(1, cantidad_sanas + 1)
    ]
    conductores.extend(
        generate_anomalous_ope_conductores(
            cantidad_sanas + 1, cantidad - cantidad_sanas, periodo, zonas_por_ciudad, rng
        )
    )
    return conductores
