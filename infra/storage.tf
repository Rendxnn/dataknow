resource "google_storage_bucket" "layer" {
  for_each = local.layers

  name                        = "${local.prefix}-${each.key}"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = var.allow_data_destroy
  labels                      = local.labels

  soft_delete_policy {
    retention_duration_seconds = var.environment == "prod" ? 604800 : 0
  }

  depends_on = [google_project_service.api["storage.googleapis.com"]]
}

resource "google_bigquery_dataset" "layer" {
  for_each = toset(["silver", "gold"])

  dataset_id                 = "logitrack_${var.environment}_${each.key}"
  location                   = var.region
  delete_contents_on_destroy = var.allow_data_destroy
  labels                     = local.labels

  depends_on = [google_project_service.api["bigquery.googleapis.com"]]
}
