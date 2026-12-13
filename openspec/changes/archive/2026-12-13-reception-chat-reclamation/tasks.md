# Tâches

## 1. Code

- [x] 1.1 Paquet `chat_webhook`, `config` sans Meta — tests de configuration
- [x] 1.2 `claim_message` : multipart, validation, 100 Mo — tests commande absente, trop lourd
- [x] 1.3 `media_archive` GCS, chemin par commande — test renvoi même chemin (faux client)
- [x] 1.4 `publisher` et `handler` (sans GET Meta) — tests 401, 400, 200, 5xx
- [x] 1.5 Fixtures régénérées, ruff et pytest verts
- [x] 1.6 FastAPI + hypercorn h2c, `Dockerfile`, 100 Mo — essai local HTTP/2 de 95 et 101 Mo

## 2. Infrastructure

- [x] 2.1 `main.tf` : service Cloud Run h2c, dépôt d'images, bucket 1 an, secret, droits — `validate`
- [x] 2.2 `terraform plan` relu avec l'utilisateur ; l'utilisateur saisit le secret
- [x] 2.3 `terraform apply` (image de démarrage), puis image déployée par `gcloud run deploy` — 401 sans signature

## 3. Documentation et bout en bout

- [x] 3.1 README et `docs/ressources-gcp.md` sans Meta, statuts à jour
- [x] 3.2 Message signé avec photo — objet dans `gs://…/<commande>/`, log `message_published`

## Suite du workflow

- `sync-architecture` ; archiver ; abandonner `webhook-whatsapp-cloud-function`.
