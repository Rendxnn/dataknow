#!/usr/bin/env bash
set -euo pipefail

infra_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
environment="${1:-}"
mode="${2:-}"
if [[ "$environment" != "dev" && "$environment" != "prod" && "$environment" != "bootstrap" ]] ||
   [[ -n "$mode" && "$mode" != "--yes" ]] || [[ "$#" -gt 2 ]]; then
  echo "Uso: $0 {dev|prod|bootstrap} [--yes]" >&2
  exit 2
fi

umask 077
tmp_dir="$(mktemp -d)"
trap 'rm -rf "$tmp_dir"' EXIT

apply_plan() {
  if [[ "$mode" != "--yes" ]]; then
    local approval
    read -r -p "Escribe $environment para aplicar este plan: " approval
    [[ "$approval" == "$environment" ]] || { echo "Operación cancelada." >&2; exit 1; }
  fi
  terraform -chdir="$1" apply -input=false -no-color "$2"
}

check_unprotect_plan() {
  if ! terraform -chdir="$1" show -json "$2" |
    jq -e 'all(.resource_changes[]?; .change.actions == ["no-op"] or .change.actions == ["update"] or .mode == "ephemeral")' >/dev/null; then
    echo "El plan para levantar protecciones debe contener solo actualizaciones. Revisa que usas las mismas variables del despliegue." >&2
    exit 1
  fi
}

if [[ "$environment" == "bootstrap" ]]; then
  bucket="$(terraform -chdir="$infra_dir/bootstrap" output -raw bucket)"
  # Consulta los estados activos. El bucket guarda sus versiones antiguas hasta que se purga.
  gcloud storage ls --recursive "gs://$bucket/" >"$tmp_dir/objects"
  while IFS= read -r object; do
    if [[ "$object" == gs://*.tflock ]]; then
      echo "Hay un bloqueo Terraform activo. Espera al proceso que lo mantiene." >&2
      exit 1
    fi
    if [[ "$object" == gs://*.tfstate ]]; then
      if ! gcloud storage cat "$object" | jq -e '(.resources | length) == 0' >/dev/null; then
        echo "Hay recursos o no se pudo revisar $object. Primero destruye ese ambiente." >&2
        exit 1
      fi
    fi
  done <"$tmp_dir/objects"

  terraform -chdir="$infra_dir/bootstrap" plan -input=false -no-color \
    -var=allow_state_purge=true -out="$tmp_dir/unprotect.tfplan"
  check_unprotect_plan "$infra_dir/bootstrap" "$tmp_dir/unprotect.tfplan"
  apply_plan "$infra_dir/bootstrap" "$tmp_dir/unprotect.tfplan"
  terraform -chdir="$infra_dir/bootstrap" plan -destroy -input=false -no-color \
    -var=allow_state_purge=true -out="$tmp_dir/destroy.tfplan"
  apply_plan "$infra_dir/bootstrap" "$tmp_dir/destroy.tfplan"
  terraform -chdir="$infra_dir/bootstrap" state list
  exit 0
fi

terraform -chdir="$infra_dir" init -reconfigure -input=false -backend-config="$environment.backend.hcl"
inventory="$(terraform -chdir="$infra_dir" output -json inventory)"
[[ "$(jq -er '.environment' <<<"$inventory")" == "$environment" ]]

composer="$(jq -r '.composer != null' <<<"$inventory")"
args=(-var-file="$environment.tfvars" -var=allow_data_destroy=true -var="enable_composer=$composer")
terraform -chdir="$infra_dir" plan -input=false -no-color "${args[@]}" -out="$tmp_dir/unprotect.tfplan"
check_unprotect_plan "$infra_dir" "$tmp_dir/unprotect.tfplan"
apply_plan "$infra_dir" "$tmp_dir/unprotect.tfplan"
terraform -chdir="$infra_dir" plan -destroy -input=false -no-color "${args[@]}" -out="$tmp_dir/destroy.tfplan"
apply_plan "$infra_dir" "$tmp_dir/destroy.tfplan"
terraform -chdir="$infra_dir" state list
