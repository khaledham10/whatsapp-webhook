locals {
  required_apis = [
    "artifactregistry.googleapis.com",
    "iam.googleapis.com",
    "pubsub.googleapis.com",
    "run.googleapis.com",
    "secretmanager.googleapis.com",
    "storage.googleapis.com",
  ]

  # Nom de variable d'environnement lue par le service => id du secret Secret Manager.
  service_secrets = {
    CHAT_SHARED_SECRET = "chat-shared-secret"
  }

  # Image de démarrage, à la création seulement : les vraies images sont déployées hors
  # Terraform (docker push puis gcloud run deploy, voir README).
  bootstrap_image = "us-docker.pkg.dev/cloudrun/container/hello"
}

resource "google_project_service" "required" {
  for_each           = toset(local.required_apis)
  service            = each.value
  disable_on_destroy = false
}

# --- Images du service (construites et poussées hors Terraform, voir README) ---

resource "google_artifact_registry_repository" "images" {
  location      = var.region
  repository_id = var.service_name
  format        = "DOCKER"
  description   = "Images du webhook du chat"

  cleanup_policies {
    id     = "garder-les-10-dernieres"
    action = "KEEP"
    most_recent_versions {
      keep_count = 10
    }
  }

  depends_on = [google_project_service.required]
}

# --- Pub/Sub ---------------------------------------------------------------

resource "google_pubsub_topic" "inbound" {
  name       = var.inbound_topic_name
  depends_on = [google_project_service.required]
}

# --- Secrets (valeurs ajoutées hors Terraform, voir README) ------------------

resource "google_secret_manager_secret" "service" {
  for_each  = local.service_secrets
  secret_id = each.value

  replication {
    auto {}
  }

  depends_on = [google_project_service.required]
}

# --- Médias du chat : <n° de commande>/<id du message>.<ext>, conservés 1 an -----

resource "google_storage_bucket" "media" {
  name                        = "${var.project_id}-chat-media"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  lifecycle_rule {
    condition {
      age = var.media_retention_days
    }
    action {
      type = "Delete"
    }
  }

  depends_on = [google_project_service.required]
}

# --- Compte d'exécution ------------------------------------------------------

resource "google_service_account" "runtime" {
  account_id   = "${var.service_name}-run"
  display_name = "Webhook du chat (exécution)"
}

resource "google_pubsub_topic_iam_member" "runtime_publishes" {
  topic  = google_pubsub_topic.inbound.id
  role   = "roles/pubsub.publisher"
  member = google_service_account.runtime.member
}

# Création seule : un renvoi trouve l'objet déjà écrit, sans droit de lecture ni de suppression.
resource "google_storage_bucket_iam_member" "runtime_writes_media" {
  bucket = google_storage_bucket.media.name
  role   = "roles/storage.objectCreator"
  member = google_service_account.runtime.member
}

resource "google_secret_manager_secret_iam_member" "runtime_reads" {
  for_each  = google_secret_manager_secret.service
  secret_id = each.value.id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.runtime.member
}

# --- Service Cloud Run --------------------------------------------------------

resource "google_cloud_run_v2_service" "webhook" {
  name                = var.service_name
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = false

  template {
    service_account = google_service_account.runtime.email
    timeout         = "300s"

    scaling {
      min_instance_count = 0
      max_instance_count = var.max_instance_count
    }

    containers {
      image = local.bootstrap_image

      # Port nommé h2c : HTTP/2 jusqu'au conteneur, sans la limite de 32 Mo par requête.
      ports {
        name           = "h2c"
        container_port = 8080
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "1Gi"
        }
      }

      env {
        name  = "PUBSUB_TOPIC"
        value = google_pubsub_topic.inbound.id
      }

      env {
        name  = "MEDIA_BUCKET"
        value = google_storage_bucket.media.name
      }

      dynamic "env" {
        for_each = google_secret_manager_secret.service
        content {
          name = env.key
          value_source {
            secret_key_ref {
              secret  = env.value.secret_id
              version = "latest"
            }
          }
        }
      }
    }
  }

  # Image et marqueurs posés par gcloud run deploy : Terraform ne les remet pas en arrière.
  lifecycle {
    ignore_changes = [
      template[0].containers[0].image,
      client,
      client_version,
    ]
  }

  depends_on = [
    google_pubsub_topic_iam_member.runtime_publishes,
    google_storage_bucket_iam_member.runtime_writes_media,
    google_secret_manager_secret_iam_member.runtime_reads,
  ]
}

# L'appel est public : l'authentification est la signature HMAC vérifiée par le service.
resource "google_cloud_run_v2_service_iam_member" "public_invoker" {
  location = google_cloud_run_v2_service.webhook.location
  name     = google_cloud_run_v2_service.webhook.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}
