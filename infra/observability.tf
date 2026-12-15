resource "google_pubsub_topic" "alerts" {
  name   = "logitrack-${var.environment}-alerts"
  labels = local.labels

  depends_on = [google_project_service.api["pubsub.googleapis.com"]]
}

resource "google_logging_metric" "pipeline_errors" {
  name        = "logitrack_${var.environment}_pipeline_errors"
  description = "Entradas ERROR o superiores del entorno de Airflow de LogiTrack."
  filter      = "resource.type=\"cloud_composer_environment\" AND resource.labels.environment_name=\"logitrack-${var.environment}-airflow\" AND severity>=ERROR"

  metric_descriptor {
    metric_kind = "DELTA"
    value_type  = "INT64"
    unit        = "1"
  }

  depends_on = [google_project_service.api["logging.googleapis.com"]]
}
