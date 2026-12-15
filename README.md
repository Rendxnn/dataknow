# LogiTrack. Prueba Técnica para Dataknow.

## Sector seleccionado: Escenario 4. Logística y cadena de suministro.

Elegí este escenario porque ya había trabajado con un cliente de logística y me interesaba llevar esa experiencia al diseño del pipeline. En [THOUGHT_PROCESS.md](THOUGHT_PROCESS.md) dejé las dudas y las decisiones que fui tomando.

## Cómo organicé el proyecto

- `data-generation/` contiene el esquema de PostgreSQL, los catálogos, la generación por tabla y el cargador del histórico.
- `infra/` contiene Terraform y los scripts para cargar el origen, verificar el despliegue y desmontarlo.
- `docs/` contiene el diagrama entidad-relación y los conteos de referencia de la carga local.
- `pipelines/` y `orchestration/` quedan para las transformaciones y el DAG de Airflow.

## Fase 1. Generación y carga del histórico

Usé PostgreSQL para representar el origen y catálogos separados para que las claves foráneas validen cada tipo. Generé los datos en Python con una semilla fija en `params.yaml`, manteniendo relaciones entre envíos, conductores, rutas y zonas e incluyendo anomalías controladas para probar la limpieza. `TMS_ENVIOS` sale en Parquet y las otras 16 tablas en CSV.

Desde la raíz del proyecto, con el entorno virtual creado, instalé las dependencias y generé los archivos en `data-generation/output/`.

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python data-generation/main.py
```

Primero probé el esquema y la carga en PostgreSQL local. Después repetí la carga con `COPY` en Cloud SQL y comparé los conteos de las 17 tablas.

## Fase 2. Infraestructura en GCP

Usé Terraform para poder revisar y repetir el despliegue. Cloud SQL queda como origen, Cloud Storage guarda los archivos de las capas, BigQuery se usa para las tablas analíticas y Composer queda listo para orquestar el pipeline. `dev` y `prod` tienen sus propios archivos de variables y prefijos de estado en GCS. Probé el ciclo completo en `dev`.

Con las credenciales de GCP configuradas, primero se ejecutan `init`, `plan` y `apply` en `infra/bootstrap` para crear el bucket de estado. Luego se repite el flujo en `infra/` usando `dev.backend.hcl` en el `init` y `dev.tfvars` en el `plan`. Con Cloud SQL Auth Proxy disponible, `infra/scripts/cargar-origen.sh` carga el histórico y `infra/scripts/verificar.sh` comprueba los servicios. Para desmontar el entorno se ejecuta `infra/scripts/destruir.sh dev` y luego `infra/scripts/destruir.sh bootstrap`.
