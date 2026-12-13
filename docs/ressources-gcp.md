# Ressources GCP du webhook du chat (service Cloud Run)

Ce fichier recense tout ce qui existe dans GCP pour ce dépôt, et **qui agit sous quelle
identité**. Il est à mettre à jour à chaque changement de `infra/`. Les valeurs réelles se lisent
avec `terraform state list` et `terraform state show <ressource>` (depuis `infra/`).

- **Projet** : `metal-calculus-508111-p8` (numéro `418465047217`)
- **Région** : `europe-west1`
- **Statuts** : ✅ créé (date)

## Identités : qui agit, avec quels droits

| Identité | Type | Qui l'utilise | Droits | Portée | Statut |
|---|---|---|---|---|---|
| Ton compte Google | utilisateur | toi, `gcloud`, Terraform sur ton Mac | tes droits sur le projet | projet | — |
| `chat-webhook-run@metal-calculus-508111-p8.iam.gserviceaccount.com` | compte de service | le service, **à l'exécution** (chaque message) | `roles/pubsub.publisher` | topic `chat-inbound` uniquement | ✅ 2026-12-13 |
| | | | `roles/storage.objectCreator` | bucket `…-chat-media` uniquement (création, sans lecture ni suppression) | ✅ 2026-12-13 |
| | | | `roles/secretmanager.secretAccessor` | secret `chat-shared-secret` uniquement | ✅ 2026-12-13 |
| `allUsers` | public | le chat (et n'importe qui) | `roles/run.invoker` | service Cloud Run `chat-webhook` uniquement | ✅ 2026-12-13 |
| `chat-reclamation-run@…` | compte de service | le chat (dépôt `bazar-atlas`, son propre Terraform) | `roles/storage.objectViewer` | bucket `…-chat-media` uniquement (lecture : affiche les médias sans copie) | ✅ 2026-12-13 |
| | | | `roles/secretmanager.secretAccessor` | secret `chat-shared-secret` uniquement | ✅ 2026-12-13 |
| Agent de service Cloud Run (`service-418465047217@serverless-robot-prod…`) | géré par Google | Cloud Run, pour tirer l'image | lecture Artifact Registry (accordé d'office dans le projet) | projet | ✅ |

`allUsers` n'est pas une faille : le service rejette (401) tout appel sans signature HMAC
valide, avant d'écrire ou de publier quoi que ce soit.

## Composants : identité et liens

```mermaid
flowchart LR
    chat([Chat de réclamation]) -- "POST signé · HTTP/2<br/>(allUsers · run.invoker)" --> svc
    toi([Toi : docker push]) --> ar
    subgraph gcp[metal-calculus-508111-p8 · europe-west1]
        ar[(Artifact Registry<br/>chat-webhook)]
        svc[Service Cloud Run chat-webhook<br/>identité : chat-webhook-run]
        media[(Bucket …-chat-media<br/>suppression après 365 j)]
        topic[[Topic chat-inbound]]
        sm[(Secret chat-shared-secret)]
    end
    ar -- image --> svc
    svc -- storage.objectCreator --> media
    svc -- pubsub.publisher --> topic
    svc -- secretAccessor --> sm
```

| Composant | Agit sous l'identité | Lit | Écrit |
|---|---|---|---|
| Service `chat-webhook` | `chat-webhook-run` | secret (au démarrage d'une instance) | médias dans `…-chat-media`, topic `chat-inbound`, journaux |
| `docker push` | ton compte Google | — | images dans le dépôt `chat-webhook` |
| Terraform | ton compte Google | état dans `…-tfstate` | toutes les ressources ci-dessous, l'état |

## Ressources

### Créées à la main (une fois, avec `gcloud`)

| Ressource | Nom | Détail | Statut |
|---|---|---|---|
| Bucket d'état Terraform | `gs://metal-calculus-508111-p8-tfstate` | versionné, accès uniforme, préfixe `whatsapp-webhook/` | ✅ 2026-12-10 |

### Gérées par Terraform (`infra/`)

| Ressource Terraform | Nom dans GCP | Statut |
|---|---|---|
| `google_project_service.required[…]` | 6 APIs (jamais désactivées par `destroy`) | ✅ 2026-12-10 |
| `google_artifact_registry_repository.images` | dépôt Docker `chat-webhook` (garde les 10 dernières images) | ✅ 2026-12-13 |
| `google_secret_manager_secret.service["CHAT_SHARED_SECRET"]` | secret `chat-shared-secret` | ✅ 2026-12-13 |
| `google_storage_bucket.media` | `gs://metal-calculus-508111-p8-chat-media` : accès uniforme, jamais public, objets supprimés après 365 jours | ✅ 2026-12-13 |
| `google_pubsub_topic.inbound` | topic `chat-inbound` | ✅ 2026-12-13 |
| `google_service_account.runtime` | `chat-webhook-run@…` | ✅ 2026-12-13 |
| `google_pubsub_topic_iam_member.runtime_publishes` | `pubsub.publisher` sur le topic | ✅ 2026-12-13 |
| `google_storage_bucket_iam_member.runtime_writes_media` | `storage.objectCreator` sur le bucket des médias | ✅ 2026-12-13 |
| `google_secret_manager_secret_iam_member.runtime_reads[…]` | `secretAccessor` sur le secret | ✅ 2026-12-13 |
| `google_cloud_run_v2_service.webhook` | service `chat-webhook` : port `h2c` (HTTP/2), 1 CPU, 1 Gio, 300 s, 0 à 5 instances | ✅ 2026-12-13 |
| `google_cloud_run_v2_service_iam_member.public_invoker` | `run.invoker` pour `allUsers` | ✅ 2026-12-13 |

Les anciennes ressources WhatsApp ont été détruites le 2026-12-13 :
- la fonction `whatsapp-webhook` et son bucket des sources ;
- le topic `whatsapp-inbound` ;
- les secrets `whatsapp-verify-token` et `whatsapp-app-secret` ;
- les comptes `whatsapp-webhook-run` et `whatsapp-webhook-build`.

L'abonnement `sub_chat` (créé à la main sur `chat-inbound`) remplace `sub_wha`, orphelin.

### Créées hors Terraform

| Ressource | Nom | Créée par |
|---|---|---|
| Images Docker | `europe-west1-docker.pkg.dev/metal-calculus-508111-p8/chat-webhook/chat-webhook:<tag>` | `docker push` puis `gcloud run deploy` (README) |
| Révisions Cloud Run | une par `gcloud run deploy` (image) ou `apply` (configuration) | Cloud Run |

Les droits de `chat-reclamation-run` sur le bucket et le secret sont déclarés dans
`bazar-atlas/infra/terraform/` (ajouts IAM, sans modifier les ressources de ce dépôt).

### Valeur ajoutée hors Terraform

| Secret | Contenu | Ajouté par | Statut |
|---|---|---|---|
| `chat-shared-secret` | chaîne aléatoire, partagée avec le chat | `gcloud secrets versions add` | ✅ 2026-12-13 (version 1) |

## Variables d'environnement du service

| Variable | Source | Lue par |
|---|---|---|
| `PUBSUB_TOPIC` | `google_pubsub_topic.inbound.id` | `config.py` |
| `MEDIA_BUCKET` | `google_storage_bucket.media.name` | `config.py` |
| `CHAT_SHARED_SECRET` | secret `chat-shared-secret`, version `latest` | `config.py` |
