terraform {
  required_version = ">= 1.9"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }

  # Bucket créé une fois à la main (voir README) : l'état survit à la machine.
  backend "gcs" {
    bucket = "metal-calculus-508111-p8-tfstate"
    prefix = "whatsapp-webhook"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}
