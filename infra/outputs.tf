output "webhook_url" {
  description = "URL appelée par le chat de réclamation."
  value       = google_cloud_run_v2_service.webhook.uri
}

output "image_repository" {
  description = "Dépôt où pousser les images, déployées ensuite avec gcloud run deploy."
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
}

output "inbound_topic" {
  description = "Topic Pub/Sub des messages du chat."
  value       = google_pubsub_topic.inbound.id
}

output "media_bucket" {
  description = "Bucket des médias, rangés par n° de commande."
  value       = google_storage_bucket.media.name
}

output "secret_ids" {
  description = "Secrets dont il faut ajouter la valeur (gcloud secrets versions add)."
  value       = [for secret in google_secret_manager_secret.service : secret.secret_id]
}
