#!/usr/bin/env bash
set -euo pipefail

infra_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
inventory="$(terraform -chdir="$infra_dir" output -json inventory)"
project="$(jq -er '.project_id' <<<"$inventory")"
region="$(jq -er '.region' <<<"$inventory")"
gold="$(jq -er '.datasets.gold' <<<"$inventory")"
silver="$(jq -er '.datasets.silver' <<<"$inventory")"
analyst="$(jq -er '.service_accounts["analyst-test"]' <<<"$inventory")"
table="iam_probe_$(date +%s)_$$"

bq_cmd=(bq --quiet --project_id="$project" --location="$region" --format=prettyjson)
cleanup() {
  local status=$?
  "${bq_cmd[@]}" rm -f -t "$project:$gold.$table" || true
  "${bq_cmd[@]}" rm -f -t "$project:$silver.$table" || true
  return "$status"
}
trap cleanup EXIT

for dataset in "$gold" "$silver"; do
  "${bq_cmd[@]}" query --use_legacy_sql=false \
    "CREATE TABLE \`$project.$dataset.$table\` OPTIONS (expiration_timestamp=TIMESTAMP_ADD(CURRENT_TIMESTAMP(), INTERVAL 1 HOUR)) AS SELECT 1 AS ok"
done

gcloud_as_analyst() {
  gcloud --project="$project" --impersonate-service-account="$analyst" "$@"
}

bq_as_analyst() {
  CLOUDSDK_AUTH_IMPERSONATE_SERVICE_ACCOUNT="$analyst" "${bq_cmd[@]}" "$@"
}

expect_denied() {
  local description="$1" output
  shift
  if output="$("$@" 2>&1)"; then
    echo "Acceso inesperado: $description." >&2
    return 1
  fi
  if ! grep -Eiq 'storage\.objects\.list|bigquery\.tables\.(getData|updateData)|Access Denied: (Table|Dataset)' <<<"${output//$'\n'/ }"; then
    printf 'Falló por un motivo inesperado en %s\n%s\n' "$description" "$output" >&2
    return 1
  fi
  printf 'Acceso denegado correctamente en %s.\n' "$description"
}

printf 'Identidad de prueba: %s\n' "$analyst"
bq_as_analyst query --use_legacy_sql=false \
  "SELECT SESSION_USER() AS identidad, ok FROM \`$project.$gold.$table\`" |
  jq -e --arg analyst "$analyst" 'any(.[]; .identidad == $analyst and .ok == "1")'
echo 'El analista puede consultar Gold en BigQuery.'
gcloud_as_analyst storage ls "gs://$(jq -er '.buckets.gold' <<<"$inventory")/" >/dev/null
echo 'El analista puede listar objetos del bucket Gold.'

expect_denied 'BigQuery Silver' bq_as_analyst query --use_legacy_sql=false \
  "SELECT ok FROM \`$project.$silver.$table\`"
expect_denied 'escritura en BigQuery Gold' bq_as_analyst query --use_legacy_sql=false \
  "UPDATE \`$project.$gold.$table\` SET ok = 2 WHERE TRUE"

for layer in bronze silver; do
  bucket="$(jq -er --arg layer "$layer" '.buckets[$layer]' <<<"$inventory")"
  expect_denied "GCS $layer" gcloud_as_analyst storage ls "gs://$bucket/"
done
