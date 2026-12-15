locals {
  sql_admin = "logitrack_admin"
}

resource "google_sql_database_instance" "origin" {
  name                = "${local.prefix}-origin"
  database_version    = "POSTGRES_16"
  region              = var.region
  deletion_protection = !var.allow_data_destroy

  settings {
    edition                     = "ENTERPRISE"
    tier                        = var.sql_tier
    availability_type           = var.sql_availability
    disk_size                   = var.sql_disk_gb
    disk_autoresize             = true
    deletion_protection_enabled = !var.allow_data_destroy
    connector_enforcement       = "REQUIRED"
    user_labels                 = local.labels

    ip_configuration {
      ipv4_enabled = true
      ssl_mode     = "ENCRYPTED_ONLY"
    }

    backup_configuration {
      enabled                        = var.environment == "prod"
      point_in_time_recovery_enabled = var.environment == "prod"
    }

    database_flags {
      name  = "cloudsql.iam_authentication"
      value = "on"
    }

    database_flags {
      name  = "cloudsql.enable_pgaudit"
      value = "on"
    }

    database_flags {
      name  = "pgaudit.log"
      value = "read,write"
    }
  }

  depends_on = [google_project_service.api["sqladmin.googleapis.com"]]
}

resource "google_sql_database" "origin" {
  name     = "logitrack"
  instance = google_sql_database_instance.origin.name

  # Al destruir, se retira primero la base para liberar los objetos y permisos de los usuarios.
  depends_on = [google_sql_user.admin, google_sql_user.extract]
}

ephemeral "random_password" "sql_admin" {
  length  = 32
  special = false
}

resource "google_sql_user" "admin" {
  name                = local.sql_admin
  instance            = google_sql_database_instance.origin.name
  password_wo         = ephemeral.google_secret_manager_secret_version.sql_admin.secret_data
  password_wo_version = var.sql_password_revision
}

resource "google_sql_user" "extract" {
  name     = trimsuffix(google_service_account.pipeline["extract"].email, ".gserviceaccount.com")
  instance = google_sql_database_instance.origin.name
  type     = "CLOUD_IAM_SERVICE_ACCOUNT"
}

resource "google_secret_manager_secret" "sql_admin" {
  secret_id = "${local.prefix}-sql-admin"
  labels    = local.labels

  replication {
    auto {}
  }

  depends_on = [google_project_service.api["secretmanager.googleapis.com"]]
}

resource "google_secret_manager_secret_version" "sql_admin" {
  secret                 = google_secret_manager_secret.sql_admin.id
  secret_data_wo         = ephemeral.random_password.sql_admin.result
  secret_data_wo_version = var.sql_password_revision

  lifecycle {
    create_before_destroy = true
  }
}

ephemeral "google_secret_manager_secret_version" "sql_admin" {
  secret  = google_secret_manager_secret.sql_admin.secret_id
  version = google_secret_manager_secret_version.sql_admin.version
}
