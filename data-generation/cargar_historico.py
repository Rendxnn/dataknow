import argparse
from pathlib import Path

import psycopg
from psycopg import sql
import pyarrow.parquet as pq

from formato_envios import ESQUEMA_ENVIOS, TAMANO_LOTE


BASE_DIR = Path(__file__).resolve().parent
ORDEN_CARGA = (
    "ope_ciudades", "tipos_cliente", "tipos_zona", "tipos_documento", "tipos_vehiculo",
    "tipos_paquete", "estados_envio", "motivos_fallo", "canales_calificacion", "tipos_novedad",
    "geo_zonas", "cli_remitentes", "ope_conductores", "tms_envios", "gps_rutas",
    "cal_destinatarios", "dir_novedades",
)


def main():
    parser = argparse.ArgumentParser(description="Carga el histórico de LogiTrack desde CSV y Parquet.")
    parser.add_argument("--origen", type=Path, default=BASE_DIR / "output")
    parser.add_argument("--evidencia", type=Path)
    args = parser.parse_args()

    with psycopg.connect() as conexion:
        conteos = cargar_historico(conexion, args.origen)
        version = conexion.info.parameter_status("server_version")

    evidencia = "\n".join([
        f"PostgreSQL {version}",
        "tabla,filas",
        *(f"{tabla},{cantidad}" for tabla, cantidad in conteos.items()),
    ]) + "\n"
    print(evidencia, end="")
    if args.evidencia:
        args.evidencia.write_text(evidencia, encoding="utf-8")


def cargar_historico(conexion, origen: Path) -> dict[str, int]:
    archivos = {
        tabla: origen / f"{tabla}.{'parquet' if tabla == 'tms_envios' else 'csv'}"
        for tabla in ORDEN_CARGA
    }
    for ruta in archivos.values():
        if not ruta.is_file():
            raise FileNotFoundError(f"Falta el archivo de carga {ruta}.")

    tablas = {tabla: sql.Identifier("public", tabla) for tabla in ORDEN_CARGA}
    with conexion.transaction(), conexion.cursor() as cursor:
        cursor.execute(sql.SQL("LOCK TABLE {} IN SHARE ROW EXCLUSIVE MODE").format(
            sql.SQL(", ").join(tablas.values())
        ))
        for tabla, destino in tablas.items():
            cursor.execute(sql.SQL("SELECT EXISTS (SELECT 1 FROM {})").format(destino))
            if cursor.fetchone()[0]:
                raise ValueError(f"{tabla} ya tiene filas. Usa una base vacía para cargar el histórico.")

        for tabla, ruta in archivos.items():
            if tabla == "tms_envios":
                cargar_envios_parquet(cursor, tablas[tabla], ruta)
            else:
                cargar_csv(cursor, tablas[tabla], ruta)

        conteos = {}
        for tabla, destino in tablas.items():
            cursor.execute(sql.SQL("SELECT count(*) FROM {}").format(destino))
            conteos[tabla] = cursor.fetchone()[0]
        return conteos


def cargar_csv(cursor, destino, ruta: Path):
    comando = sql.SQL("COPY {} FROM STDIN WITH (FORMAT csv, HEADER MATCH)").format(destino)
    with ruta.open("rb") as archivo, cursor.copy(comando) as carga:
        while bloque := archivo.read(1024 * 1024):
            carga.write(bloque)


def cargar_envios_parquet(cursor, destino, ruta: Path):
    with pq.ParquetFile(ruta) as archivo:
        if archivo.schema_arrow != ESQUEMA_ENVIOS:
            raise ValueError(f"El esquema de {ruta.name} no coincide con TMS_ENVIOS.")
        columnas = sql.SQL(", ").join(map(sql.Identifier, ESQUEMA_ENVIOS.names))
        comando = sql.SQL("COPY {} ({}) FROM STDIN").format(destino, columnas)
        with cursor.copy(comando) as carga:
            for lote in archivo.iter_batches(batch_size=TAMANO_LOTE):
                columnas_lote = [columna.to_pylist() for columna in lote.columns]
                for fila in zip(*columnas_lote, strict=True):
                    carga.write_row(fila)


if __name__ == "__main__":
    main()
