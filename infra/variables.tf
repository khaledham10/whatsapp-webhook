variable "project_id" {
  description = "Projet GCP qui héberge le webhook."
  type        = string
  default     = "metal-calculus-508111-p8"
}

variable "region" {
  description = "Région du service et des ressources régionales."
  type        = string
  default     = "europe-west1"
}

variable "service_name" {
  description = "Nom du service Cloud Run (et préfixe des ressources associées)."
  type        = string
  default     = "chat-webhook"
}

variable "inbound_topic_name" {
  description = "Topic Pub/Sub où sont publiés les messages du chat."
  type        = string
  default     = "chat-inbound"
}

variable "media_retention_days" {
  description = "Durée de conservation des médias (politique de confidentialité, section 7)."
  type        = number
  default     = 365
}

variable "max_instance_count" {
  description = "Plafond d'instances : borne le coût si l'URL publique est attaquée."
  type        = number
  default     = 5
}
