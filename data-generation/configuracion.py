from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Periodo:
    inicio: date
    fin: date


@dataclass(frozen=True)
class Volumen:
    ope_conductores: int
    cli_remitentes: int
    geo_zonas: int
    tms_envios: int
    gps_rutas: int
    cal_destinatarios: int
    dir_novedades: int


@dataclass(frozen=True)
class Simulacion:
    tasa_fallo_envio: float
    tasa_nulos_no_criticos: float
    pesos_motivos_fallo: dict[str, int]


@dataclass(frozen=True)
class Configuracion:
    semilla: int
    periodo: Periodo
    volumen: Volumen
    simulacion: Simulacion


def read_params(path: Path = Path(__file__).resolve().with_name("params.yaml")) -> Configuracion:
    try:
        datos = yaml.safe_load(path.read_text(encoding="utf-8"))
        fechas = datos["periodo"]
        return Configuracion(
            semilla=datos["semilla"],
            periodo=Periodo(
                inicio=date.fromisoformat(str(fechas["inicio"])),
                fin=date.fromisoformat(str(fechas["fin"])),
            ),
            volumen=Volumen(**datos["volumen"]),
            simulacion=Simulacion(**datos["simulacion"]),
        )
    except Exception as error:
        raise ValueError(f"No se pudo leer la configuración de {path.name}: {error}") from error
