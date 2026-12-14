from collections.abc import Iterable, Iterator
from datetime import datetime
from random import Random
from typing import NamedTuple

from operation_generation.tms_envios_generation import BOGOTA, TmsEnvio


class EnvioParaEvento(NamedTuple):
    id_env: int
    recepcion: datetime
    promesa: datetime
    entrega: datetime | None
    ultimo_intento: datetime | None
    reintento: bool
    estado: str
    motivo_fallo: str | None


class _Reservorio:
    def __init__(self, capacidad: int, rng: Random):
        self.capacidad = capacidad
        self.rng = rng
        self.vistos = 0
        self.filas: list[EnvioParaEvento] = []

    def considerar(self, envio: TmsEnvio):
        if not self.capacidad:
            return
        self.vistos += 1
        posicion = self.vistos - 1 if self.vistos <= self.capacidad else self.rng.randrange(self.vistos)
        if posicion >= self.capacidad:
            return

        recepcion = datetime.combine(envio.fec_recep, envio.hra_recp, BOGOTA)
        fecha = envio.fec_intento2 or envio.fec_intento1
        hora = envio.hra_intento2 if envio.fec_intento2 else envio.hra_intento1
        ultimo_intento = datetime.combine(fecha, hora, BOGOTA) if hora is not None else None
        datos = EnvioParaEvento(
            envio.id_env, recepcion, envio.fec_entrg_progm, envio.fec_entrg_real,
            ultimo_intento, envio.fec_intento2 is not None, envio.estado_final, envio.motivo_fall,
        )
        if posicion == len(self.filas):
            self.filas.append(datos)
        else:
            self.filas[posicion] = datos


class MuestrasEventos:
    def __init__(self, calificaciones: int, novedades: int, rng: Random):
        self.rng = rng
        self.cantidad_calificaciones = calificaciones
        self.cantidad_novedades = novedades
        self.entregados = _Reservorio(calificaciones, rng)
        # Reservamos aproximadamente una quinta parte de las novedades para eventos adicionales.
        self.objetivo_envios_con_novedad = novedades - novedades // 5
        self.con_incidencia = _Reservorio(self.objetivo_envios_con_novedad, rng)
        self.regulares = _Reservorio(self.objetivo_envios_con_novedad, rng)

    def recorrer(self, envios: Iterable[TmsEnvio]) -> Iterator[TmsEnvio]:
        for envio in envios:
            if (
                envio.estado_final == "ENTREGADO"
                and envio.fec_entrg_real is not None
                and envio.hra_intento1 is not None
                and (envio.fec_intento1, envio.hra_intento1) >= (envio.fec_recep, envio.hra_recp)
            ):
                self.entregados.considerar(envio)

            if envio.fec_intento2 is not None or envio.motivo_fall is not None:
                self.con_incidencia.considerar(envio)
            else:
                self.regulares.considerar(envio)
            yield envio

    def para_calificaciones(self) -> list[EnvioParaEvento]:
        filas = self.entregados.filas
        if len(filas) < self.cantidad_calificaciones:
            raise ValueError(
                f"Solo hay {len(filas)} entregas elegibles para "
                f"{self.cantidad_calificaciones} calificaciones solicitadas."
            )
        return filas

    def para_novedades(self) -> list[EnvioParaEvento]:
        incidencias = self.con_incidencia.filas
        regulares = self.regulares.filas
        cantidad = min(self.objetivo_envios_con_novedad, len(incidencias) + len(regulares))
        if self.cantidad_novedades and not cantidad:
            raise ValueError("Se necesita al menos un envío para generar novedades.")

        # Preferimos que cerca del 70 % de los envíos escogidos tengan una incidencia.
        con_incidencia = min(len(incidencias), max(round(cantidad * 0.70), cantidad - len(regulares)))
        filas = self.rng.sample(incidencias, con_incidencia)
        filas.extend(self.rng.sample(regulares, cantidad - con_incidencia))
        self.rng.shuffle(filas)
        return filas
