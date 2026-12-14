from collections.abc import Iterator
from datetime import datetime, timedelta
from random import Random
from typing import NamedTuple

from operation_generation.calidad import marcar_anomalias
from operation_generation.eventos_envio import EnvioParaEvento


# Generación de novedades implementada con apoyo de Codex (IA).
# Cada evento usa las fechas y el resultado del envío. Un mismo envío
# puede tener varias novedades, como corregir la dirección y reprogramar.
# Se incluyen descripciones nulas y errores de orden para probar Silver.

PERFILES_NOVEDAD = {
    "DIR_CORREGIDA": ("Se corrigió la dirección de entrega.", False),
    "REPROGRAMACION": ("Se registró una nueva ventana de entrega.", True),
    "CONTACTO": ("Se contactó al destinatario para confirmar la entrega.", False),
    "DEV_SOLICITADA": ("Se solicitó la devolución al remitente.", True),
    "INCIDENCIA": ("Se registró una incidencia durante la operación.", True),
}


class DirNovedad(NamedTuple):
    id_noved: int
    fec_noved: datetime
    desc_noved: str | None
    req_accion: bool
    id_agente: int
    id_env: int
    tip_noved: str


def _tipo_novedad(envio: EnvioParaEvento, posicion: int, cantidad: int, rng: Random) -> str:
    if posicion == cantidad and envio.estado == "DEVUELTO":
        return "DEV_SOLICITADA"
    if posicion == 1 and envio.motivo_fallo == "DIR_ERR":
        return "DIR_CORREGIDA"
    if posicion == cantidad and envio.reintento:
        return "REPROGRAMACION"
    return rng.choice(("CONTACTO", "INCIDENCIA"))


def generate_anomalous_dir_novedad(
    fila: DirNovedad, envio: EnvioParaEvento, indice: int, cantidad_nulos: int
) -> DirNovedad:
    if indice < cantidad_nulos:
        return fila._replace(desc_noved=None)
    if indice % 2 == 1 and envio.entrega is not None:
        descripcion, requiere_accion = PERFILES_NOVEDAD["REPROGRAMACION"]
        return fila._replace(
            fec_noved=envio.entrega + timedelta(minutes=30),
            desc_noved=descripcion, req_accion=requiere_accion, tip_noved="REPROGRAMACION",
        )
    return fila._replace(fec_noved=envio.recepcion - timedelta(minutes=30))


def generate_dir_novedades(
    envios: list[EnvioParaEvento], cantidad: int, tasa_nulos_no_criticos: float, rng: Random
) -> Iterator[DirNovedad]:
    if not cantidad:
        return

    cantidad_nulos = round(cantidad * tasa_nulos_no_criticos)
    anomalias = marcar_anomalias(cantidad, rng)
    por_envio, adicionales = divmod(cantidad, len(envios))
    id_noved = 0
    for indice_envio, envio in enumerate(envios):
        eventos = por_envio + int(indice_envio < adicionales)
        limite = envio.entrega or envio.ultimo_intento or envio.recepcion + timedelta(hours=1)
        if limite <= envio.recepcion:
            limite = envio.recepcion + timedelta(hours=1)
        for posicion in range(1, eventos + 1):
            id_noved += 1
            tipo = _tipo_novedad(envio, posicion, eventos, rng)
            fecha = envio.recepcion + (limite - envio.recepcion) * posicion / (eventos + 1)
            if tipo == "DEV_SOLICITADA":
                fecha = limite + timedelta(minutes=rng.randint(15, 180))
            descripcion, requiere_accion = PERFILES_NOVEDAD[tipo]
            fila = DirNovedad(
                id_noved, fecha, descripcion, requiere_accion, rng.randint(1, 40), envio.id_env, tipo,
            )
            indice = next(anomalias)
            if indice is not None:
                fila = generate_anomalous_dir_novedad(fila, envio, indice, cantidad_nulos)
            yield fila
