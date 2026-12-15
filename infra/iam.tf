resource "google_service_account" "pipeline" {
  for_each = toset(concat(
    ["composer", "extract", "transform", "alert"],
    var.iam_test_operator != null ? ["analyst-test"] : [],
  ))

  account_id   = "lt-${var.environment}-${each.key}"
  display_name = "LogiTrack ${var.environment} ${each.key}"

  depends_on = [google_project_service.api["iam.googleapis.com"]]
}

locals {
  pipeline_project_roles = {
    composer  = ["roles/composer.worker"]
    extract   = ["roles/cloudsql.client", "roles/cloudsql.instanceUser"]
    transform = ["roles/bigquery.jobUser"]
  }
  project_grants = merge(local.pipeline_project_roles, var.iam_test_operator != null ? {
    analyst-test = ["roles/bigquery.jobUser"]
  } : {})
  human_project_roles = merge(
    { for member in setunion(var.engineer_members, var.analyst_members, var.admin_members) : "job:${member}" => {
      role = "roles/bigquery.jobUser", member = member
    } },
    { for grant in setproduct(var.admin_members, toset([
      "roles/bigquery.admin", "roles/cloudsql.admin", "roles/composer.admin",
      "roles/logging.admin", "roles/pubsub.admin", "roles/secretmanager.admin",
    ])) : "${grant[1]}:${grant[0]}" => { role = grant[1], member = grant[0] } },
  )
}

resource "google_project_iam_member" "pipeline" {
  for_each = {
    for grant in flatten([
      for account, roles in local.project_grants : [
        for role in roles : { account = account, role = role }
      ]
    ]) : "${grant.account}:${grant.role}" => grant
  }
  project = var.project_id
  role    = each.value.role
  member  = google_service_account.pipeline[each.value.account].member
}

resource "google_project_iam_member" "human" {
  for_each = local.human_project_roles
  project  = var.project_id
  role     = each.value.role
  member   = each.value.member
}

resource "google_service_account_iam_member" "composer_impersonation" {
  for_each = toset(["extract", "transform", "alert"])

  service_account_id = google_service_account.pipeline[each.key].name
  role               = "roles/iam.serviceAccountTokenCreator"
  member             = google_service_account.pipeline["composer"].member
}

resource "google_service_account_iam_member" "test_impersonation" {
  for_each = var.iam_test_operator == null ? toset([]) : toset(["extract", "analyst-test"])

  service_account_id = google_service_account.pipeline[each.key].name
  role               = "roles/iam.serviceAccountTokenCreator"
  member             = var.iam_test_operator
}

resource "google_service_account_iam_member" "admin_composer" {
  for_each = var.admin_members

  service_account_id = google_service_account.pipeline["composer"].name
  role               = "roles/iam.serviceAccountUser"
  member             = each.value
}

resource "google_storage_bucket_iam_member" "extract_bronze" {
  bucket = google_storage_bucket.layer["bronze"].name
  role   = "roles/storage.objectCreator"
  member = google_service_account.pipeline["extract"].member
}

resource "google_storage_bucket_iam_member" "transform" {
  for_each = google_storage_bucket.layer

  bucket = each.value.name
  role   = each.key == "bronze" ? "roles/storage.objectViewer" : "roles/storage.objectUser"
  member = google_service_account.pipeline["transform"].member
}

resource "google_storage_bucket_iam_member" "engineer" {
  for_each = {
    for grant in setproduct(local.layers, var.engineer_members) :
    "${grant[0]}:${grant[1]}" => { layer = grant[0], member = grant[1] }
  }

  bucket = google_storage_bucket.layer[each.value.layer].name
  role   = "roles/storage.objectUser"
  member = each.value.member
}

resource "google_storage_bucket_iam_member" "admin" {
  for_each = {
    for grant in setproduct(setunion(local.layers, toset(["airflow"])), var.admin_members) :
    "${grant[0]}:${grant[1]}" => { layer = grant[0], member = grant[1] }
  }

  bucket = each.value.layer == "airflow" ? google_storage_bucket.dags.name : google_storage_bucket.layer[each.value.layer].name
  role   = "roles/storage.admin"
  member = each.value.member
}

resource "google_bigquery_dataset_iam_member" "transform" {
  for_each = google_bigquery_dataset.layer

  dataset_id = each.value.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = google_service_account.pipeline["transform"].member
}

resource "google_bigquery_dataset_iam_member" "engineer" {
  for_each = {
    for grant in setproduct(toset(["silver", "gold"]), var.engineer_members) :
    "${grant[0]}:${grant[1]}" => { layer = grant[0], member = grant[1] }
  }

  dataset_id = google_bigquery_dataset.layer[each.value.layer].dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = each.value.member
}

resource "google_bigquery_dataset_iam_member" "analyst" {
  for_each = var.analyst_members

  dataset_id = google_bigquery_dataset.layer["gold"].dataset_id
  role       = "roles/bigquery.dataViewer"
  member     = each.value
}

resource "google_bigquery_dataset_iam_member" "analyst_test" {
  count = var.iam_test_operator == null ? 0 : 1

  dataset_id = google_bigquery_dataset.layer["gold"].dataset_id
  role       = "roles/bigquery.dataViewer"
  member     = google_service_account.pipeline["analyst-test"].member
}

resource "google_pubsub_topic_iam_member" "publisher" {
  topic  = google_pubsub_topic.alerts.name
  role   = "roles/pubsub.publisher"
  member = google_service_account.pipeline["alert"].member
}

resource "google_storage_bucket_iam_member" "analyst" {
  for_each = var.analyst_members

  bucket = google_storage_bucket.layer["gold"].name
  role   = "roles/storage.objectViewer"
  member = each.value
}

resource "google_storage_bucket_iam_member" "analyst_test" {
  count = var.iam_test_operator == null ? 0 : 1

  bucket = google_storage_bucket.layer["gold"].name
  role   = "roles/storage.objectViewer"
  member = google_service_account.pipeline["analyst-test"].member
}
