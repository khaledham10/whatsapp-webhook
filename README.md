# chat-webhook

Porte d'entrée de l'agent de réclamations **Bazar Atlas**. Le dépôt garde son ancien nom,
`whatsapp-webhook`, mais WhatsApp et Meta ont été retirés.

Un service Cloud Run reçoit les messages du **chat de réclamation** (`bazar-atlas`,
service `chat-reclamation`) et vérifie leur signature. Elle range chaque média dans Cloud
Storage sous le **n° de commande**, puis publie le message et le lien `gs://` de son média
dans le topic Pub/Sub `chat-inbound`. Elle ne fait aucun traitement métier : l'agent lit le
topic de son côté.

```mermaid
flowchart LR
    chat[Chat de réclamation] -- POST multipart signé --> fn[Service Cloud Run<br/>chat-webhook · HTTP/2]
    sm[(Secret Manager)] -. chat-shared-secret .-> fn
    fn -- 1. fichier --> gcs[(GCS · …-chat-media<br/>&lt;commande&gt;/&lt;message&gt;.ext · 1 an)]
    fn -- 2. message + gs:// --> topic[[Pub/Sub · chat-inbound]]
    topic -.-> agent[Agent]
```

Une requête est un `POST` en `multipart/form-data`, signé par l'en-tête
`X-Signature-256: sha256=<HMAC-SHA256 du corps brut avec le secret partagé>`. Elle contient :

- le champ `message`, en JSON : `{id, sent_at (ms), order_id, type, text?, voice?}`. Le type
  vaut `text`, `image`, `video`, `audio` ou `document` ;
- le champ `file`, pour un média (100 Mo au maximum). Le service est servi en HTTP/2 de
  bout en bout (port `h2c`) : la limite de 32 Mo de Cloud Run en HTTP/1 ne s'applique pas.

| Requête | Réponse |
|---|---|
| Signature absente ou fausse | 401, rien n'est stocké ni publié |
| Message invalide (commande mal formée, fichier manquant ou trop lourd) | 400 |
| Média écrit, message publié | 200, JSON `{"gcs_uri": "gs://…/<commande>/<id>.<ext>"}` (`null` pour un texte) |
| Échec Cloud Storage ou Pub/Sub | 500 : texte à renvoyer, média à joindre de nouveau |
| Autre méthode que `POST` | 405 |

Chaque message publié contient `{"message": …, "media": {gcs_uri, mime_type, size_bytes} | null}`
et les attributs `order_id`, `message_id` et `type`. Les doublons sont possibles (livraison au
moins une fois) : le consommateur les écarte grâce à `message_id`. Un renvoi réécrit le même
objet, sans créer de doublon.

Décisions : `openspec/changes/archive/2026-12-13-reception-chat-reclamation/` ; spec en place : `openspec/specs/reception-reclamations/`.

## Structure

```
app/                       code du service (copié dans l'image)
  main.py                  FastAPI : lit le corps brut, vérifie la signature, lit le formulaire
  hypercorn.toml           serveur HTTP/2 non chiffré (h2c), port 8080
  chat_webhook/            config, signature, message, archive GCS, publication, journaux
Dockerfile                 image du service
tests/                     pytest (requêtes multipart signées, GCS et Pub/Sub simulés)
infra/                     Terraform
```

## Développement

Prérequis : [uv](https://docs.astral.sh/uv/), Docker.

```bash
uv sync                          # dépendances
uv run pytest                    # tests
uv run ruff check . && uv run ruff format --check .
docker build --platform linux/amd64 -t chat-webhook .
```

### Essai local

Le plus simple est d'utiliser le chat de `bazar-atlas`, pointé sur le service déployé. En local,
le conteneur a besoin d'un topic et d'un bucket réels, ou des émulateurs :

```bash
docker run --rm -p 8080:8080 -e PUBSUB_TOPIC=projects/demo/topics/chat-inbound \
  -e MEDIA_BUCKET=<bucket> -e CHAT_SHARED_SECRET=sec chat-webhook
curl --http2-prior-knowledge -i localhost:8080/    # 405, en HTTP/2
```

## Déploiement (Terraform)

Inventaire des ressources GCP et des identités : [`docs/ressources-gcp.md`](docs/ressources-gcp.md).

Prérequis : [Terraform](https://developer.hashicorp.com/terraform/install) ≥ 1.9,
[gcloud](https://cloud.google.com/sdk/docs/install) connecté
(`gcloud auth application-default login`).

Projet `metal-calculus-508111-p8`, région `europe-west1`. Toutes les commandes Terraform se
lancent depuis `infra/`. Les commandes `gcloud` passent `--project` explicitement, pour ne pas
dépendre du projet actif de `gcloud config`.

```bash
P=metal-calculus-508111-p8
```

### Créer (première fois)

```bash
# 1. Bucket de l'état Terraform (une seule fois par projet)
gcloud storage buckets create gs://metal-calculus-508111-p8-tfstate \
  --project=$P --location=europe-west1 \
  --uniform-bucket-level-access
gcloud storage buckets update gs://metal-calculus-508111-p8-tfstate --versioning --project=$P

cd infra
terraform init

# 2. APIs, dépôt d'images et secret d'abord : le service ne démarre pas sans secret
terraform apply \
  -target=google_project_service.required \
  -target=google_artifact_registry_repository.images \
  -target=google_secret_manager_secret.service

# 3. Valeur du secret partagé avec le chat (jamais dans le code ni dans l'état Terraform)
openssl rand -hex 32 | tr -d '\n' | gcloud secrets versions add chat-shared-secret --data-file=- --project=$P

# 4. Tout le reste : le service démarre avec une image de démarrage (« hello » de Google)
terraform apply
terraform output webhook_url
```

Puis déployer la vraie image (section « Déployer une image »).

### Synchroniser (l'état Terraform avec ce qui existe vraiment dans GCP)

À faire si quelque chose a été changé à la main dans la console, ou avant une mise à jour
pour voir les écarts :

```bash
terraform plan -refresh-only     # montre les écarts entre l'état et GCP
terraform apply -refresh-only    # enregistre la réalité dans l'état, sans rien modifier dans GCP
terraform plan                   # puis : ce que Terraform remettrait comme décrit dans le code
```

### Déployer une image

Hors Terraform, après chaque changement de code (`app/`), depuis la racine du dépôt.
Terraform ignore l'image du service : un `terraform apply` ultérieur ne la remet pas en arrière.

```bash
IMAGE_REPO=europe-west1-docker.pkg.dev/$P/chat-webhook
TAG=$(date +%Y%m%d-%H%M%S)
gcloud auth print-access-token | docker login -u oauth2accesstoken --password-stdin https://europe-west1-docker.pkg.dev
docker build --platform linux/amd64 -t $IMAGE_REPO/chat-webhook:$TAG .
docker push $IMAGE_REPO/chat-webhook:$TAG
# Nouvelle révision : seule l'image change, le reste (port h2c, secret, compte…) vient de Terraform
gcloud run deploy chat-webhook --image=$IMAGE_REPO/chat-webhook:$TAG \
  --region=europe-west1 --project=$P
```

### Mettre à jour l'infrastructure

```bash
cd infra
terraform plan    # relire
terraform apply
```

Changer la valeur du secret (le service lit `latest` à chaque démarrage d'instance) :

```bash
openssl rand -hex 32 | tr -d '\n' | gcloud secrets versions add chat-shared-secret --data-file=- --project=$P
gcloud run services update chat-webhook --region=europe-west1 --project=$P \
  --update-labels=secret-renouvele=$(date +%s)   # nouvelle révision, nouvelles instances
# puis redéployer le chat, qui lit aussi le secret au démarrage
```

### Vérifier le déploiement

```bash
URL=$(terraform output -raw webhook_url)
curl -i --http2 -X POST "$URL" -F message='{}'     # 401 : non signé, en HTTP/2
gcloud storage ls gs://$P-chat-media/      # un dossier par n° de commande
```

Abonnement de lecture sur le topic, pour voir les messages publiés :

```bash
gcloud pubsub subscriptions create chat-inbound-debug --topic=chat-inbound --project=$P
gcloud pubsub subscriptions pull chat-inbound-debug --project=$P --auto-ack --limit=10 \
  --format="table(message.attributes, message.publishTime)"
```
