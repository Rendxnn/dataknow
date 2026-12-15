resource "google_storage_bucket" "dags" {
  name                        = "${local.prefix}-airflow"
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

resource "google_composer_environment" "airflow" {
  count = var.enable_composer ? 1 : 0

  name   = "logitrack-${var.environment}-airflow"
  region = var.region
  labels = local.labels

  storage_config {
    bucket = google_storage_bucket.dags.name
  }

  config {
    environment_size = "ENVIRONMENT_SIZE_SMALL"

    node_config {
      service_account = google_service_account.pipeline["composer"].email
    }

    software_config {
      image_version = var.composer_image

      airflow_config_overrides = {
        core-dags_are_paused_at_creation = "True"
      }
    }
  }

  depends_on = [
    google_project_service.api,
    google_project_iam_member.pipeline["composer:roles/composer.worker"],
  ]
}
