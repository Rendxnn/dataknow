from random import Random
from typing import NamedTuple

from catalogos import Catalogos
from operation_generation.calidad import elegir_cantidad_sana


# Generación de remitentes implementada con apoyo de Codex (IA).
# El sector guía el nombre ficticio y el plazo de entrega. Cada remitente
# recibe una ciudad del catálogo y una penalidad de 2 % a 8 %. Algunas filas
# llevan un dato inconsistente que PostgreSQL permite y Silver debe detectar.

PERFILES_SECTOR = {
    "ECOMMERCE": ("Tienda", 35),
    "FARMA": ("Laboratorios", 15),
    "RETAIL": ("Comercial", 30),          # Distribución de pesos elegida arbitrariamente
    "TELECOM": ("Redes", 15),
    "OTRO": ("Servicios", 5),
}
CODIGOS_SECTOR = [codigo for codigo, _ in Catalogos.TIPOS_CLIENTES]
PESOS_SECTOR = [PERFILES_SECTOR[codigo][1] for codigo in CODIGOS_SECTOR]

NOMBRES_COMERCIALES = ("Horizonte", "Sendero", "Aurora", "Cumbre", "Brújula", "Mirador")
DISTINTIVOS = ("Andino", "del Norte", "del Valle", "Central", "Pacífico", "del Sol")


class CliRemitente(NamedTuple):
    id_remitente: int
    razon_social: str
    sla_entrg_hrs: int
    penalidad_prc: int
    activo: bool
    tipo_cliente: str
    ciudad_principal: str


def _generate_remitente(id_remitente: int, rng: Random) -> CliRemitente:
    tipo_cliente = rng.choices(CODIGOS_SECTOR, weights=PESOS_SECTOR, k=1)[0]
    prefijo, _ = PERFILES_SECTOR[tipo_cliente]
    nombre = rng.choice(NOMBRES_COMERCIALES)
    distintivo = rng.choice(DISTINTIVOS)
    plazos = (12, 24) if tipo_cliente == "FARMA" else (24, 48)

    return CliRemitente(
        id_remitente=id_remitente,
        razon_social=f"{prefijo} {nombre} {distintivo} {id_remitente:03d} S.A.S.",
        sla_entrg_hrs=rng.choice(plazos),
        penalidad_prc=rng.randint(2, 8),
        activo=rng.random() < 0.95,
        tipo_cliente=tipo_cliente,
        ciudad_principal=rng.choice(Catalogos.CIUDADES)[0],
    )


def generate_anomalous_cli_remitentes(
    primer_id: int, cantidad: int, rng: Random
) -> list[CliRemitente]:
    campos_y_valores = (("razon_social", "   "), ("sla_entrg_hrs", 0), ("penalidad_prc", 12))
    filas = []
    for indice, id_remitente in enumerate(range(primer_id, primer_id + cantidad)):
        remitente = _generate_remitente(id_remitente, rng)
        campo, valor = campos_y_valores[indice % len(campos_y_valores)]
        filas.append(remitente._replace(**{campo: valor}))
    return filas


def generate_cli_remitentes(cantidad: int, rng: Random) -> list[CliRemitente]:
    cantidad_sanas = elegir_cantidad_sana(cantidad, rng)
    remitentes = [_generate_remitente(id_remitente, rng) for id_remitente in range(1, cantidad_sanas + 1)]
    remitentes.extend(
        generate_anomalous_cli_remitentes(cantidad_sanas + 1, cantidad - cantidad_sanas, rng)
    )
    return remitentes
