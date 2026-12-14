from collections.abc import Iterator
from datetime import date, datetime, time, timedelta
from random import Random
from typing import NamedTuple
from zoneinfo import ZoneInfo

from configuracion import Periodo, Simulacion
from operation_generation.calidad import marcar_anomalias
from operation_generation.cli_remitentes_generation import CliRemitente
from operation_generation.plan_operativo import Jornada


# Generación de envíos implementada con apoyo de Codex (IA).
# La jornada fija el conductor y el día del último intento. La recepción
# determina la promesa y los intentos determinan el estado y la entrega real.
# Las inconsistencias deliberadas conservan las claves del envío.

BOGOTA = ZoneInfo("America/Bogota")
TIPOS_PAQUETE = ("DOCUMENTO", "PEQUENO", "MEDIANO", "GRANDE")
PESOS_PAQUETE = (20, 45, 27, 8)
# Peso en kg y valor declarado en COP.
RANGOS_PAQUETE = {
    "DOCUMENTO": (0.05, 0.40, 5_000, 80_000),
    "PEQUENO": (0.15, 3, 20_000, 350_000),
    "MEDIANO": (2, 12, 50_000, 1_200_000),
    "GRANDE": (8, 30, 120_000, 3_000_000),
}


class TmsEnvio(NamedTuple):
    id_env: int
    peso_kg: float
    fec_recep: date
    hra_recp: time
    fec_entrg_progm: datetime
    fec_intento1: date
    hra_intento1: time | None
    result_intento1: bool
    fec_intento2: date | None
    hra_intento2: time | None
    result_intento2: bool | None
    fec_entrg_real: datetime | None
    vlr_declarado: int
    id_remitente: int
    id_cond: int
    id_zona_dest: int
    tipo_paquet: str
    estado_final: str
    motivo_fall: str | None


def _promesa(recepcion: datetime) -> datetime:
    fecha = recepcion.date()
    if recepcion.hour >= 10:
        fecha += timedelta(days=1)
        while fecha.weekday() >= 5:
            fecha += timedelta(days=1)
    return datetime.combine(fecha, time(18), BOGOTA)


def _generate_envio(
    id_env: int,
    jornada: Jornada,
    inicio_periodo: date,
    remitentes: list[CliRemitente],
    simulacion: Simulacion,
    rng: Random,
) -> TmsEnvio:
    fecha = jornada.fecha
    primera_fecha_valida = max(inicio_periodo, jornada.conductor.fec_ingreso_cond)
    dias_antes = rng.choices((0, 1, 2, 3), weights=(46, 40, 10, 4), k=1)[0]
    fecha_recepcion = max(primera_fecha_valida, fecha - timedelta(days=min(dias_antes, fecha.toordinal() - 1)))
    hora_pico = rng.choices((7, 8, 9, 10, 11, 14, 15), weights=(8, 16, 23, 16, 13, 15, 9), k=1)[0]
    hora_recepcion = time(hora_pico, rng.randrange(60))
    recepcion = datetime.combine(fecha_recepcion, hora_recepcion, BOGOTA)
    comienzo = max(datetime.combine(fecha, jornada.inicio, BOGOTA), recepcion)
    fin = datetime.combine(fecha, jornada.fin, BOGOTA)
    minutos = (fin - comienzo) // timedelta(minutes=1)
    ultimo_intento = comienzo + timedelta(minutes=rng.randint(1, minutos))

    segundo = fecha_recepcion < fecha and rng.random() < 0.35
    primer_intento = ultimo_intento
    if segundo:
        primer_dia = fecha - timedelta(days=1)
        primer_intento = datetime.combine(primer_dia, time(18), BOGOTA)

    entregado = rng.random() >= simulacion.tasa_fallo_envio
    estado = "ENTREGADO"
    motivo = None
    if not entregado:
        estado = "DEVUELTO" if rng.random() < 0.25 else "FALLIDO"
        pesos = simulacion.pesos_motivos_fallo
        motivo = rng.choices(tuple(pesos), weights=tuple(pesos.values()), k=1)[0]

    tipo_paquete = rng.choices(TIPOS_PAQUETE, weights=PESOS_PAQUETE, k=1)[0]
    peso_min, peso_max, valor_min, valor_max = RANGOS_PAQUETE[tipo_paquete]
    return TmsEnvio(
        id_env, round(rng.triangular(peso_min, peso_max, peso_min), 2),
        fecha_recepcion, hora_recepcion, _promesa(recepcion),
        primer_intento.date(), primer_intento.time(), entregado and not segundo,
        fecha if segundo else None, ultimo_intento.time() if segundo else None,
        entregado if segundo else None, ultimo_intento if entregado else None,
        rng.randint(valor_min, valor_max), rng.choice(remitentes).id_remitente,
        jornada.conductor.id_cond, jornada.zona.id_zona, tipo_paquete, estado, motivo,
    )


def generate_anomalous_tms_envio(envio: TmsEnvio, indice: int) -> TmsEnvio:
    if indice % 3 == 0:
        return envio._replace(fec_intento1=envio.fec_recep, hra_intento1=time(6))
    if indice % 3 == 1 or envio.estado_final != "ENTREGADO":
        return envio._replace(hra_intento1=None)
    return envio._replace(fec_entrg_real=None)


def generate_tms_envios(
    jornadas: list[Jornada],
    periodo: Periodo,
    remitentes: list[CliRemitente],
    simulacion: Simulacion,
    rng: Random,
) -> Iterator[TmsEnvio]:
    total = sum(jornada.cupo_envios for jornada in jornadas)
    activos = [remitente for remitente in remitentes if remitente.activo]
    if total and not activos:
        raise ValueError("Se necesita al menos un remitente activo para generar envíos.")

    anomalias = marcar_anomalias(total, rng)
    id_env = 0
    for jornada in jornadas:
        for _ in range(jornada.cupo_envios):
            id_env += 1
            envio = _generate_envio(id_env, jornada, periodo.inicio, activos, simulacion, rng)
            indice_anomalo = next(anomalias)
            if indice_anomalo is not None:
                envio = generate_anomalous_tms_envio(envio, indice_anomalo)
            yield envio
