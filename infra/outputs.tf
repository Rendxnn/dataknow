output "inventory" {
  description = "Identificadores para CLI, carga y orquestación."
  value = {
    project_id          = var.project_id
    region              = var.region
    environment         = var.environment
    buckets             = { for layer, bucket in google_storage_bucket.layer : layer => bucket.name }
    datasets            = { for layer, dataset in google_bigquery_dataset.layer : layer => dataset.dataset_id }
    dags_bucket         = google_storage_bucket.dags.name
    composer            = one(google_composer_environment.airflow[*].name)
    composer_image      = one(google_composer_environment.airflow[*].config[0].software_config[0].image_version)
    composer_dag_prefix = one(google_composer_environment.airflow[*].config[0].dag_gcs_prefix)
    sql_instance        = google_sql_database_instance.origin.name
    sql_connection_name = google_sql_database_instance.origin.connection_name
    sql_database        = google_sql_database.origin.name
    sql_admin           = google_sql_user.admin.name
    sql_extractor       = google_sql_user.extract.name
    sql_admin_secret    = google_secret_manager_secret.sql_admin.secret_id
    alert_topic         = google_pubsub_topic.alerts.name
    log_metric          = google_logging_metric.pipeline_errors.name
    service_accounts    = { for key, account in google_service_account.pipeline : key => account.email }
  }
}
