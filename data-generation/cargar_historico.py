import argparse
import sys
from pathlib import Path

import psycopg
from psycopg import sql
import pyarrow as pa
import pyarrow.csv as arrow_csv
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
    parser.add_argument(
        "--carga-masiva",
        action="store_true",
        help="Copia por bloques y valida las claves foráneas en conjunto antes de confirmar la transacción.",
    )
    args = parser.parse_args()

    with psycopg.connect() as conexion:
        conteos = cargar_historico(conexion, args.origen, carga_masiva=args.carga_masiva)
        version = conexion.info.parameter_status("server_version")

    evidencia = "\n".join([
        f"PostgreSQL {version}",
        "tabla,filas",
        *(f"{tabla},{cantidad}" for tabla, cantidad in conteos.items()),
    ]) + "\n"
    print(evidencia, end="")
    if args.evidencia:
        args.evidencia.write_text(evidencia, encoding="utf-8")


def cargar_historico(conexion, origen: Path, *, carga_masiva: bool = False) -> dict[str, int]:
    archivos = {
        tabla: origen / f"{tabla}.{'parquet' if tabla == 'tms_envios' else 'csv'}"
        for tabla in ORDEN_CARGA
    }
    for ruta in archivos.values():
        if not ruta.is_file():
            raise FileNotFoundError(f"Falta el archivo de carga {ruta}.")

    tablas = {tabla: sql.Identifier("public", tabla) for tabla in ORDEN_CARGA}
    with conexion.transaction(), conexion.cursor() as cursor:
        modo_bloqueo = sql.SQL("ACCESS EXCLUSIVE" if carga_masiva else "SHARE ROW EXCLUSIVE")
        cursor.execute(sql.SQL("LOCK TABLE {} IN {} MODE").format(
            sql.SQL(", ").join(tablas.values()), modo_bloqueo,
        ))
        for tabla, destino in tablas.items():
            cursor.execute(sql.SQL("SELECT EXISTS (SELECT 1 FROM {})").format(destino))
            if cursor.fetchone()[0]:
                raise ValueError(f"{tabla} ya tiene filas. Usa una base vacía para cargar el histórico.")

        claves_foraneas = leer_claves_foraneas(cursor, tablas) if carga_masiva else []
        for tabla, nombre, _ in claves_foraneas:
            cursor.execute(sql.SQL("ALTER TABLE {} DROP CONSTRAINT {}").format(
                tablas[tabla], sql.Identifier(nombre),
            ))

        for tabla, ruta in archivos.items():
            print(f"Cargando {tabla}...", file=sys.stderr, flush=True)
            if tabla == "tms_envios":
                if carga_masiva:
                    cargar_envios_masivos(cursor, tablas[tabla], ruta)
                else:
                    cargar_envios_parquet(cursor, tablas[tabla], ruta)
            else:
                cargar_csv(cursor, tablas[tabla], ruta)

        if carga_masiva:
            print(f"Validando {len(claves_foraneas)} claves foráneas...", file=sys.stderr, flush=True)
        for tabla, nombre, definicion in claves_foraneas:
            cursor.execute(sql.SQL("ALTER TABLE {} ADD CONSTRAINT {} {}").format(
                tablas[tabla], sql.Identifier(nombre), sql.SQL(definicion),
            ))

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


def leer_claves_foraneas(cursor, tablas):
    # PostgreSQL comprueba cada FK en conjunto al recrearla dentro de la transacción.
    cursor.execute("""
        SELECT tabla.relname, restriccion.conname, pg_get_constraintdef(restriccion.oid)
        FROM pg_constraint AS restriccion
        JOIN pg_class AS tabla ON tabla.oid = restriccion.conrelid
        JOIN pg_namespace AS esquema ON esquema.oid = tabla.relnamespace
        WHERE esquema.nspname = 'public'
          AND tabla.relname = ANY(%s::name[])
          AND restriccion.contype = 'f'
          AND restriccion.convalidated
        ORDER BY tabla.relname, restriccion.conname
    """, (list(tablas),))
    return cursor.fetchall()


def cargar_envios_masivos(cursor, destino, ruta: Path):
    with pq.ParquetFile(ruta) as archivo:
        if archivo.schema_arrow != ESQUEMA_ENVIOS:
            raise ValueError(f"El esquema de {ruta.name} no coincide con TMS_ENVIOS.")
        columnas = sql.SQL(", ").join(map(sql.Identifier, ESQUEMA_ENVIOS.names))
        comando = sql.SQL("COPY {} ({}) FROM STDIN WITH (FORMAT csv)").format(destino, columnas)
        opciones_csv = arrow_csv.WriteOptions(include_header=False)
        with cursor.copy(comando) as carga:
            for lote in archivo.iter_batches(batch_size=TAMANO_LOTE):
                bloque = pa.BufferOutputStream()
                arrow_csv.write_csv(lote, bloque, write_options=opciones_csv)
                carga.write(bloque.getvalue().to_pybytes())


if __name__ == "__main__":
    main()
