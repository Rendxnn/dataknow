#!/usr/bin/env bash
set -euo pipefail

infra_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
repo_dir="$(dirname "$infra_dir")"
evidence="${1:-$repo_dir/self-docs/conteos-carga-cloud-sql.txt}"
proxy="${CLOUD_SQL_PROXY:-cloud-sql-proxy}"
python="${LOGITRACK_PYTHON:-$repo_dir/.venv/bin/python}"
port="${LOGITRACK_SQL_PORT:-55432}"
expected="${LOGITRACK_CONTEOS_ESPERADOS:-$repo_dir/docs/conteos-carga-origen.txt}"

for command in terraform jq gcloud "$proxy" psql pg_isready "$python"; do
  command -v "$command" >/dev/null || { echo "Falta el ejecutable $command." >&2; exit 1; }
done

inventory="$(terraform -chdir="$infra_dir" output -json inventory)"
project="$(jq -er '.project_id' <<<"$inventory")"
connection="$(jq -er '.sql_connection_name' <<<"$inventory")"
secret="$(jq -er '.sql_admin_secret' <<<"$inventory")"
extractor="$(jq -er '.sql_extractor' <<<"$inventory")"

umask 077
tmp_dir="$(mktemp -d)"
proxy_pid=""
cleanup() {
  if [[ -n "$proxy_pid" ]]; then
    kill "$proxy_pid" 2>/dev/null || true
    wait "$proxy_pid" 2>/dev/null || true
  fi
  rm -rf "$tmp_dir"
}
trap cleanup EXIT

export PGHOST=127.0.0.1 PGPORT="$port" PGSSLMODE=disable PGCONNECT_TIMEOUT=10
export PGDATABASE PGUSER PGPASSFILE
PGDATABASE="$(jq -er '.sql_database' <<<"$inventory")"
PGUSER="$(jq -er '.sql_admin' <<<"$inventory")"
PGPASSFILE="$tmp_dir/pgpass"
unset PGPASSWORD

# El proxy cifra el tramo a GCP. libpq se conecta a su puerto local.
if pg_isready -q -t 1; then
  echo "Ya hay un servidor PostgreSQL en el puerto local $port." >&2
  exit 1
fi

gcloud secrets versions access latest --secret="$secret" --project="$project" --out-file="$tmp_dir/password"
{
  printf '%s:%s:%s:%s:' "$PGHOST" "$PGPORT" "$PGDATABASE" "$PGUSER"
  cat "$tmp_dir/password"
  printf '\n'
} >"$PGPASSFILE"
rm "$tmp_dir/password"

"$proxy" --address "$PGHOST" --port "$PGPORT" "$connection" >"$tmp_dir/proxy.log" 2>&1 &
proxy_pid=$!

for attempt in $(seq 1 30); do
  if ! kill -0 "$proxy_pid" 2>/dev/null; then
    cat "$tmp_dir/proxy.log" >&2
    exit 1
  fi
  if psql -XAtq -w -c 'SELECT 1' > /dev/null 2>"$tmp_dir/psql.log"; then
    break
  fi
  if [[ "$attempt" -eq 30 ]]; then
    cat "$tmp_dir/proxy.log" "$tmp_dir/psql.log" >&2
    exit 1
  fi
  sleep 2
done

has_schema="$(psql -XAt -w -v ON_ERROR_STOP=1 -c "SELECT to_regclass('public.tms_envios') IS NOT NULL")"
if [[ "$has_schema" == "f" ]]; then
  psql -X -w -v ON_ERROR_STOP=1 --single-transaction -f "$repo_dir/data-generation/schema_creation.sql"
fi

psql -X -w -v ON_ERROR_STOP=1 --single-transaction -v extract_role="$extractor" <<'SQL'
CREATE EXTENSION IF NOT EXISTS pgaudit;
GRANT CONNECT ON DATABASE logitrack TO :"extract_role";
GRANT USAGE ON SCHEMA public TO :"extract_role";
GRANT SELECT ON ALL TABLES IN SCHEMA public TO :"extract_role";
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO :"extract_role";
SQL

if [[ -z "${1:-}" ]]; then
  mkdir -p "$repo_dir/self-docs"
fi

echo "Cargando el histórico y validando las relaciones en una transacción."
"$python" "$repo_dir/data-generation/cargar_historico.py" --carga-masiva --evidencia "$evidence"
diff -u <(sed -n '/^tabla,filas$/,$p' "$expected") <(sed -n '/^tabla,filas$/,$p' "$evidence")
printf 'Los conteos de Cloud SQL coinciden con el histórico local.\n'
