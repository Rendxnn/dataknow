from collections.abc import Iterator
from math import ceil, floor
from random import Random


def elegir_cantidad_sana(cantidad: int, rng: Random) -> int:
    minimo_sanas = ceil(cantidad * 0.90)
    maximo_sanas = floor(cantidad * 0.95)
    if minimo_sanas <= maximo_sanas:
        return rng.randint(minimo_sanas, maximo_sanas)

    # En muestras muy pequeñas puede no existir un entero dentro del rango.
    return round(cantidad * 0.925)


def marcar_anomalias(cantidad: int, rng: Random) -> Iterator[int | None]:
    pendientes = cantidad - elegir_cantidad_sana(cantidad, rng)
    indice = 0
    for restantes in range(cantidad, 0, -1):
        if pendientes and rng.randrange(restantes) < pendientes:
            yield indice
            indice += 1
            pendientes -= 1
        else:
            yield None
