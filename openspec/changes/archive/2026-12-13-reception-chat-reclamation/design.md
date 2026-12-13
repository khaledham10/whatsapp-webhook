# Conception technique

## Contexte

- Fonction déployée `whatsapp-webhook` (Terraform, `infra/`), remplacée. Besoin : `proposal.md`.
- Cloud Run limite une requête HTTP/1 à 32 Mo ; en HTTP/2 de bout en bout (port `h2c`), pas de limite.
- L'appelant est notre chat (`bazar-atlas`), local pour l'instant ; la fonction reste publique.

## Architecture

```mermaid
flowchart LR
    chat[Chat de réclamation<br/>bazar-atlas]
    subgraph gcp[GCP · europe-west1]
        fn[chat-webhook<br/>service Cloud Run · h2c]
        sm[(Secret Manager<br/>chat-shared-secret)]
        gcs[(GCS …-chat-media<br/>&lt;commande&gt;/&lt;message&gt;.ext · 1 an)]
        topic[[Pub/Sub chat-inbound]]
    end
    agent[Agent · change futur]
    chat -- POST multipart signé · HTTP/2 --> fn
    sm -. variable secrète .-> fn
    fn -- 1. fichier --> gcs
    fn -- 2. message + gs:// --> topic
    topic -.-> agent
    agent -. lit .-> gcs
```

## Format

`multipart/form-data` : champ `message` (JSON `{id, sent_at (ms), order_id, type, text?, voice?}`,
`text` = légende d'un média) et champ `file` pour un média.

## Modules (`app/`)

| Module | Rôle |
|---|---|
| `chat_webhook/config.py` | `CHAT_SHARED_SECRET`, `MEDIA_BUCKET`, `TOPIC` |
| `chat_webhook/signature.py` | inchangé |
| `chat_webhook/claim_message.py` | lecture multipart, validation → `ClaimMessage`, `Attachment` |
| `chat_webhook/media_archive.py` | `MediaArchive` (Protocol), `GcsMediaArchive` |
| `chat_webhook/publisher.py` | données et attributs Pub/Sub adaptés |
| `chat_webhook/handler.py` | signature, puis validation → archive → publication (sans framework) |
| `main.py` | FastAPI : corps brut lu avant le formulaire ; servi par hypercorn (h2c) |

## Décisions

- Chemin `<commande>/<id message>.<ext>` : un renvoi réécrit le même objet. Écarté : id aléatoire.
- Lien `gs://` : l'agent lit avec IAM. Écarté : URL signée (expire, peut fuiter).
- Cycle de vie *delete* à 365 j sur le bucket : rétention appliquée sans code.
- HMAC conservé (`X-Signature-256`) : même mécanisme testé. Écarté : IAM (choix utilisateur).
- Topic renommé : nouvelle URL, `sub_wha` à recréer sur `chat-inbound`.
- Service Cloud Run (conteneur) : HTTP/2 jusqu'au conteneur, 100 Mo. Écarté : fonction (32 Mo max).
- FastAPI + hypercorn (h2c) : même stack que `bazar-atlas`. Écarté : Flask (limite WSGI 16 Mo à régler).
- Image poussée dans le dépôt Artifact Registry `chat-webhook` puis déployée par `gcloud run deploy`.
  Terraform crée le service avec une image de démarrage et ignore ensuite l'image. Écarté :
  `-var image` (Terraform rejoué à chaque version).
- Timeout 300 s, 1 Gio : fichier de 100 Mo tenu en mémoire pour la signature.

## Risques

- URL publique : appels non signés refusés mais facturés ; `max_instance_count` reste à 5.
- Destruction de l'ancienne fonction et des secrets Meta : irréversible, confirmée au `plan`.
- Requêtes de 100 Mo tenues en mémoire : 1 Gio par instance, 5 instances max.
