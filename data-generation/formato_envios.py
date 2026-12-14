from collections.abc import Iterable
from decimal import Decimal
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow as pa
import pyarrow.parquet as pq

from operation_generation.tms_envios_generation import TmsEnvio


TAMANO_LOTE = 50_000
HORA_LOCAL = pa.time64("us")
INSTANTE = pa.timestamp("us", tz="America/Bogota")
ESQUEMA_ENVIOS = pa.schema([
    pa.field("id_env", pa.int32(), nullable=False),
    pa.field("peso_kg", pa.decimal128(6, 2), nullable=False),
    pa.field("fec_recep", pa.date32(), nullable=False),
    pa.field("hra_recp", HORA_LOCAL, nullable=False),
    pa.field("fec_entrg_progm", INSTANTE, nullable=False),
    pa.field("fec_intento1", pa.date32()),
    pa.field("hra_intento1", HORA_LOCAL),
    pa.field("result_intento1", pa.bool_()),
    pa.field("fec_intento2", pa.date32()),
    pa.field("hra_intento2", HORA_LOCAL),
    pa.field("result_intento2", pa.bool_()),
    pa.field("fec_entrg_real", INSTANTE),
    pa.field("vlr_declarado", pa.int32()),
    pa.field("id_remitente", pa.int32(), nullable=False),
    pa.field("id_cond", pa.int32(), nullable=False),
    pa.field("id_zona_dest", pa.int32(), nullable=False),
    pa.field("tipo_paquet", pa.string(), nullable=False),
    pa.field("estado_final", pa.string(), nullable=False),
    pa.field("motivo_fall", pa.string()),
])


def write_envios_parquet(ruta: Path, envios: Iterable[TmsEnvio]):
    # Escribimos por lotes a partir de las filas tipadas del generador.
    # El archivo final solo se reemplaza cuando se ha escrito completo.
    filas = iter(envios)
    with TemporaryDirectory(dir=ruta.parent) as temporal:
        borrador = Path(temporal) / ruta.name
        with pq.ParquetWriter(borrador, ESQUEMA_ENVIOS, compression="zstd") as escritor:
            while lote := list(islice(filas, TAMANO_LOTE)):
                columnas = list(zip(*lote))
                columnas[1] = [Decimal(str(peso)) for peso in columnas[1]]
                arreglos = [
                    pa.array(valores, type=campo.type)
                    for campo, valores in zip(ESQUEMA_ENVIOS, columnas, strict=True)
                ]
                escritor.write_table(pa.Table.from_arrays(arreglos, schema=ESQUEMA_ENVIOS))
        borrador.replace(ruta)
