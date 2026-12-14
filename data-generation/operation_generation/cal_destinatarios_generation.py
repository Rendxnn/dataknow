from collections.abc import Iterator
from datetime import datetime, timedelta
from random import Random
from typing import NamedTuple

from catalogos import Catalogos
from operation_generation.calidad import marcar_anomalias
from operation_generation.eventos_envio import EnvioParaEvento


# Generación de calificaciones implementada con apoyo de Codex (IA).
# Cada encuesta parte de una entrega confirmada. Los retrasos y reintentos
# hacen más probable una nota baja. Algunas filas permiten probar nulos,
# calificaciones anteriores a la entrega y duplicados del mismo envío.

CANALES = [codigo for codigo, _ in Catalogos.CANALES_CALIFICACION]
COMENTARIOS = {
    1: "El servicio no cumplió mis expectativas.",
    2: "Tuve dificultades con la entrega.",
    3: "La entrega fue aceptable.",
    4: "Recibí el paquete sin inconvenientes.",
    5: "Muy buen servicio de entrega.",
}


class CalDestinatario(NamedTuple):
    id_calif: int
    fec_calif: datetime
    punt_1_5: int
    comentario_txt: str | None
    id_env: int
    canal_calif: str


def generate_anomalous_cal_destinatario(
    fila: CalDestinatario, entrega: datetime, anterior: CalDestinatario | None,
    indice: int, cantidad_nulos: int,
) -> CalDestinatario:
    if indice < cantidad_nulos:
        return fila._replace(comentario_txt=None)
    if indice % 2 == 1 and anterior is not None:
        return anterior._replace(id_calif=fila.id_calif)
    return fila._replace(fec_calif=entrega - timedelta(minutes=30))


def generate_cal_destinatarios(
    envios: list[EnvioParaEvento], tasa_nulos_no_criticos: float, rng: Random
) -> Iterator[CalDestinatario]:
    cantidad_nulos = round(len(envios) * tasa_nulos_no_criticos)
    anomalias = marcar_anomalias(len(envios), rng)
    anterior = None
    for id_calif, envio in enumerate(envios, start=1):
        entrega = envio.entrega
        if entrega is None:
            raise ValueError(f"El envío {envio.id_env} no tiene una entrega que se pueda calificar.")
        pesos = (2, 4, 9, 25, 60)
        if entrega > envio.promesa or envio.reintento:
            pesos = (12, 17, 24, 28, 19)
        nota = rng.choices((1, 2, 3, 4, 5), weights=pesos, k=1)[0]
        fila = CalDestinatario(
            id_calif, entrega + timedelta(minutes=rng.randint(30, 3 * 24 * 60)),
            nota, COMENTARIOS[nota], envio.id_env, rng.choice(CANALES),
        )
        indice = next(anomalias)
        if indice is None:
            anterior = fila
        else:
            fila = generate_anomalous_cal_destinatario(fila, entrega, anterior, indice, cantidad_nulos)
        yield fila
