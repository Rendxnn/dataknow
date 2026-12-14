import csv
from pathlib import Path
from random import Random
from tempfile import NamedTemporaryFile

from catalogos import Catalogos
from configuracion import Configuracion, read_params
from formato_envios import write_envios_parquet
from operation_generation.cal_destinatarios_generation import CalDestinatario, generate_cal_destinatarios
from operation_generation.cli_remitentes_generation import CliRemitente, generate_cli_remitentes
from operation_generation.dir_novedades_generation import DirNovedad, generate_dir_novedades
from operation_generation.eventos_envio import EnvioParaEvento, MuestrasEventos
from operation_generation.geo_zonas_generation import GeoZona, generate_geo_zonas
from operation_generation.gps_rutas_generation import GpsRuta, generate_gps_rutas
from operation_generation.ope_conductores_generation import OpeConductor, generate_ope_conductores
from operation_generation.plan_operativo import Jornada, planificar_jornadas
from operation_generation.tms_envios_generation import generate_tms_envios


BASE_DIR = Path(__file__).resolve().parent


def main(config_path: Path = BASE_DIR / "params.yaml", output_dir: Path = BASE_DIR / "output"):
    config = read_params(config_path)
    rng = Random(config.semilla)
    rng_eventos = Random(f"{config.semilla}:eventos")

    generate_catalogos_csv(output_dir)
    zonas = generate_zonas_csv(config, output_dir, rng)
    remitentes = generate_remitentes_csv(config, output_dir, rng)
    conductores = generate_conductores_csv(config, output_dir, zonas, rng)
    jornadas = planificar_jornadas(
        config.volumen.gps_rutas, config.volumen.tms_envios, config.periodo, conductores, zonas, rng
    )
    envios_calificados, envios_con_novedad = generate_envios_parquet(
        config, output_dir, jornadas, remitentes, rng, rng_eventos
    )
    generate_rutas_csv(config, output_dir, jornadas, rng)
    generate_calificaciones_csv(config, output_dir, envios_calificados, rng_eventos)
    generate_novedades_csv(config, output_dir, envios_con_novedad, rng_eventos)


def generate_catalogos_csv(output_dir: Path):
    catalogos = [
        # TABLAS                  COLUMNAS               FILAS
        ("ope_ciudades", ("id_ciud", "nomb_ciud"), Catalogos.CIUDADES),
        ("tipos_cliente", ("id_tipo_cliente", "nomb_tipo_cliente"), Catalogos.TIPOS_CLIENTES),
        ("tipos_zona", ("id_tipo_zona", "nomb_tipo_zona"), Catalogos.TIPOS_ZONAS),
        ("tipos_documento", ("id_tipo_documento", "nomb_tipo_documento"), Catalogos.TIPOS_DOCUMENTOS),
        ("tipos_vehiculo", ("id_tipo_vehiculo", "nomb_tipo_vehiculo"), Catalogos.TIPOS_VEHICULOS),
        ("tipos_paquete", ("id_tipo_paquete", "nomb_tipo_paquete"), Catalogos.TIPOS_PAQUETES),
        ("estados_envio", ("id_estado_envio", "nomb_estado_envio"), Catalogos.ESTADOS_ENVIO),
        ("motivos_fallo", ("id_motivo_fallo", "nomb_motivo_fallo"), Catalogos.MOTIVOS_FALLO),
        ("canales_calificacion", ("id_canal_calificacion", "nomb_canal_calificacion"), Catalogos.CANALES_CALIFICACION),
        ("tipos_novedad", ("id_tipo_novedad", "nomb_tipo_novedad"), Catalogos.TIPOS_NOVEDADES),
    ]

    output_dir.mkdir(parents=True, exist_ok=True)
    for tabla, columnas, filas in catalogos:
        write_csv(output_dir / f"{tabla}.csv", columnas, filas)


def generate_zonas_csv(config: Configuracion, output_dir: Path, rng: Random) -> list[GeoZona]:
    zonas = generate_geo_zonas(config.volumen.geo_zonas, config.simulacion.tasa_nulos_no_criticos, rng)
    write_csv(output_dir / "geo_zonas.csv", GeoZona._fields, zonas)
    return zonas


def generate_remitentes_csv(config: Configuracion, output_dir: Path, rng: Random) -> list[CliRemitente]:
    remitentes = generate_cli_remitentes(config.volumen.cli_remitentes, rng)
    write_csv(output_dir / "cli_remitentes.csv", CliRemitente._fields, remitentes)
    return remitentes


def generate_conductores_csv(
    config: Configuracion, output_dir: Path, zonas: list[GeoZona], rng: Random
) -> list[OpeConductor]:
    conductores = generate_ope_conductores(config.volumen.ope_conductores, config.periodo, zonas, rng)
    write_csv(output_dir / "ope_conductores.csv", OpeConductor._fields, conductores)
    return conductores


def generate_envios_parquet(
    config: Configuracion,
    output_dir: Path,
    jornadas: list[Jornada],
    remitentes: list[CliRemitente],
    rng: Random,
    rng_eventos: Random,
) -> tuple[list[EnvioParaEvento], list[EnvioParaEvento]]:
    envios = generate_tms_envios(jornadas, config.periodo, remitentes, config.simulacion, rng)
    muestras = MuestrasEventos(config.volumen.cal_destinatarios, config.volumen.dir_novedades, rng_eventos)
    write_envios_parquet(output_dir / "tms_envios.parquet", muestras.recorrer(envios))
    return muestras.para_calificaciones(), muestras.para_novedades()


def generate_rutas_csv(config: Configuracion, output_dir: Path, jornadas: list[Jornada], rng: Random):
    rutas = generate_gps_rutas(jornadas, config.volumen.gps_rutas, rng)
    write_csv(output_dir / "gps_rutas.csv", GpsRuta._fields, rutas)


def generate_calificaciones_csv(
    config: Configuracion, output_dir: Path, envios: list[EnvioParaEvento], rng: Random
):
    calificaciones = generate_cal_destinatarios(envios, config.simulacion.tasa_nulos_no_criticos, rng)
    write_csv(output_dir / "cal_destinatarios.csv", CalDestinatario._fields, calificaciones)


def generate_novedades_csv(
    config: Configuracion, output_dir: Path, envios: list[EnvioParaEvento], rng: Random
):
    novedades = generate_dir_novedades(
        envios, config.volumen.dir_novedades, config.simulacion.tasa_nulos_no_criticos, rng
    )
    write_csv(output_dir / "dir_novedades.csv", DirNovedad._fields, novedades)


def write_csv(ruta, columnas, filas):
    temporal = NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=ruta.parent, delete=False,
    )
    ruta_temporal = Path(temporal.name)
    try:
        with temporal:
            escritor = csv.writer(temporal)
            escritor.writerow(columnas)
            escritor.writerows(filas)
        ruta_temporal.replace(ruta)
    finally:
        ruta_temporal.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
