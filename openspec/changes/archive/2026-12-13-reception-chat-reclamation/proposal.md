# Proposal

## Besoin

WhatsApp ne livre pas les vrais messages et garde les médias chez Meta. On remplace Meta par notre
plateforme de chat de réclamation, et les médias doivent être conservés sur GCP pour l'agent.

## Ce qui change

- Le webhook reçoit les messages du chat de réclamation (format à nous), plus ceux de Meta.
- Signature HMAC avec un secret partagé `chat-shared-secret` ; plus de vérification GET Meta.
- Chaque média est rangé dans Cloud Storage sous `<n° de commande>/`, conservé 1 an.
- Pub/Sub reçoit le message et le lien GCS de son média.
- Cloud Run function remplacée par un service Cloud Run `chat-webhook` (HTTP/2, fichiers de 100 Mo).
- Topic renommé `chat-inbound` ; secrets Meta détruits.

## Hors périmètre

- La plateforme de chat (change `plateforme-chat` de `bazar-atlas`).
- La vérification de la commande dans le back-office (faite par le chat).
- Le renommage du dépôt GitHub `whatsapp-webhook`.

## Capabilities

### New Capabilities
- `reception-reclamations`: réception, archivage des médias et publication des messages du chat.

### Modified Capabilities

## Impact

- `function/` devient `app/` (FastAPI, `Dockerfile`), `infra/` réécrit, README, `docs/ressources-gcp.md`.
- Remplace le change non archivé `webhook-whatsapp-cloud-function`, abandonné.
