import csv
from pathlib import Path

import yaml

from constants import Constants


BASE_DIR = Path(__file__).resolve().parent


def read_params():
    path = BASE_DIR / "params.yaml"
    config = yaml.safe_load(path.read_text(encoding="UTF-8"))
    return config


def generate_constant_rows(output_dir: Path):
    catalogos = [
        ("ope_ciudades", ("id_ciud", "nomb_ciud"), Constants.CIUDADES),
        ("tipos_cliente", ("id_tipo_cliente", "nomb_tipo_cliente"), Constants.TIPOS_CLIENTES),
        ("tipos_zona", ("id_tipo_zona", "nomb_tipo_zona"), Constants.TIPOS_ZONAS),
        ("tipos_documento", ("id_tipo_documento", "nomb_tipo_documento"), Constants.TIPOS_DOCUMENTOS),
        ("tipos_vehiculo", ("id_tipo_vehiculo", "nomb_tipo_vehiculo"), Constants.TIPOS_VEHICULOS),
        ("tipos_paquete", ("id_tipo_paquete", "nomb_tipo_paquete"), Constants.TIPOS_PAQUETES),
        ("estados_envio", ("id_estado_envio", "nomb_estado_envio"), Constants.ESTADOS_ENVIO),
        ("motivos_fallo", ("id_motivo_fallo", "nomb_motivo_fallo"), Constants.MOTIVOS_FALLO),
        (
            "canales_calificacion",
            ("id_canal_calificacion", "nomb_canal_calificacion"),
            Constants.CANALES_CALIFICACION,
        ),
        ("tipos_novedad", ("id_tipo_novedad", "nomb_tipo_novedad"), Constants.TIPOS_NOVEDADES),
    ]

    output_dir.mkdir(parents=True, exist_ok=True)
    for tabla, columnas, filas in catalogos:
        ruta = output_dir / f"{tabla}.csv"
        with ruta.open("w", encoding="utf-8", newline="") as archivo:
            escritor = csv.writer(archivo)
            escritor.writerow(columnas)
            escritor.writerows(filas)


def main():
    config = read_params()
    generate_constant_rows(BASE_DIR / "output")


if __name__ == "__main__":
    main()
