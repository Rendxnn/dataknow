# LogiTrack. Prueba Técnica para Dataknow.
## Sector seleccionado: Escenario 4. Logística y cadena de suministro.

# Fase 1.

`TMS_ENVIOS` se genera en Parquet. Los otros seis archivos operativos y los diez catálogos se generan en CSV. El cargador procesa un archivo por tabla y transmite los lotes de Parquet directamente a PostgreSQL mediante `COPY`.

Desde la raíz del proyecto:

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python data-generation/main.py
```

Para el contenedor local con PostgreSQL 16, puerto publicado `5433` y base vacía `logitrack`:

```bash
export PGHOST=127.0.0.1 PGPORT=5433 PGDATABASE=logitrack PGUSER=logitrack
psql -X -v ON_ERROR_STOP=1 --single-transaction -f data-generation/schema_creation.sql
.venv/bin/python data-generation/cargar_historico.py --evidencia docs/conteos-carga-origen.txt
```

Configura la contraseña local en el archivo `.pgpass` de PostgreSQL. El cargador comprueba que las tablas estén vacías y revierte la carga completa si falla una tabla.

[Diagrama entidad-relación](docs/diagrama-er.png) · [Conteos verificados de carga](docs/conteos-carga-origen.txt)
