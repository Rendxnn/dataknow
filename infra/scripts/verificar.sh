#!/usr/bin/env bash
set -euo pipefail

infra_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
inventory="$(terraform -chdir="$infra_dir" output -json inventory)"
project="$(jq -er '.project_id' <<<"$inventory")"
region="$(jq -er '.region' <<<"$inventory")"

printf '\n## Buckets de datos y DAGs\n'
while IFS= read -r bucket; do
  gcloud storage buckets describe "gs://$bucket" --project="$project" \
    --format='yaml(name,location,uniform_bucket_level_access,public_access_prevention)'
done < <(jq -r '.buckets[], .dags_bucket' <<<"$inventory")

printf '\n## Datasets de BigQuery\n'
while IFS= read -r dataset; do
  bq --project_id="$project" --location="$region" --format=prettyjson show "$dataset" |
    jq '{dataset: .datasetReference.datasetId, location}'
done < <(jq -r '.datasets[]' <<<"$inventory")

printf '\n## Cloud SQL y base de datos\n'
instance="$(jq -er '.sql_instance' <<<"$inventory")"
gcloud sql instances describe "$instance" --project="$project" --format=json |
  jq -e 'select(.state == "RUNNABLE" and .settings.connectorEnforcement == "REQUIRED") |
    {name, region, state, databaseVersion, connectionName,
     settings: (.settings | {connectorEnforcement, ipConfiguration, databaseFlags, deletionProtectionEnabled})}'
gcloud sql databases describe "$(jq -er '.sql_database' <<<"$inventory")" \
  --instance="$instance" --project="$project" --format='yaml(name,instance,charset)'
gcloud sql users list --instance="$instance" --project="$project" --format='table(name,type)'

printf '\n## Airflow\n'
gcloud composer environments describe "$(jq -er '.composer' <<<"$inventory")" \
  --location="$region" --project="$project" --format=json |
  jq -e 'select(.state == "RUNNING") |
    {name, state, dagGcsPrefix: .config.dagGcsPrefix, imageVersion: .config.softwareConfig.imageVersion,
     serviceAccount: .config.nodeConfig.serviceAccount}'

printf '\n## Pub/Sub, Cloud Logging y Secret Manager\n'
gcloud pubsub topics describe "$(jq -er '.alert_topic' <<<"$inventory")" \
  --project="$project" --format='yaml(name,labels)'
gcloud logging metrics describe "$(jq -er '.log_metric' <<<"$inventory")" \
  --project="$project" --format='yaml(name,filter,metricDescriptor.valueType)'
gcloud secrets versions list "$(jq -er '.sql_admin_secret' <<<"$inventory")" \
  --project="$project" --format='table(name,state)'

printf '\n## Auditoría y cuentas de servicio\n'
gcloud projects get-iam-policy "$project" --format=json |
  jq -e '[.auditConfigs[] |
    select(.service == "storage.googleapis.com" or .service == "cloudsql.googleapis.com") |
    select((.auditLogConfigs | map(.logType)) | contains(["DATA_READ", "DATA_WRITE"])) |
    .service] | sort | select(. == ["cloudsql.googleapis.com", "storage.googleapis.com"])'
while IFS= read -r account; do
  gcloud iam service-accounts describe "$account" --project="$project" --format='value(email)'
done < <(jq -r '.service_accounts[]' <<<"$inventory")
