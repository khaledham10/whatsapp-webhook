# Conception technique

## Contexte

- Dépôt `whatsapp-webhook` vide (aucun commit). Besoin : voir `proposal.md` ; comportement : `specs/reception-whatsapp/spec.md`.
- Projet GCP `metal-calculus-508111-p8`, région `europe-west1`. Rien de déployé pour le webhook.
- Meta exige une URL HTTPS publique et une réponse rapide ; il renvoie toute notification non acquittée par un 200.
- Outillage aligné sur `bazar-atlas` : Python 3.12, `uv`, `ruff`, `pytest`.
- Hypothèse : l'app Meta développeur (avec numéro de test WhatsApp) existe avant la tâche de configuration Meta.

## Architecture

```mermaid
flowchart LR
    meta[Meta · WhatsApp Cloud API]
    subgraph gcp[GCP · europe-west1]
        fn[whatsapp-webhook<br/>Cloud Run function]
        sm[(Secret Manager<br/>verify token · app secret)]
        topic[[Pub/Sub<br/>whatsapp-inbound]]
        logs[(Cloud Logging<br/>statuts · erreurs)]
    end
    agent[Agent · change futur]

    meta -- GET vérif / POST signé --> fn
    sm -. variables secrètes .-> fn
    fn -- 1 message par wamid --> topic
    fn --> logs
    topic -.-> agent
```

```mermaid
sequenceDiagram
    participant M as Meta
    participant F as Fonction
    participant P as Pub/Sub
    M->>F: POST + X-Hub-Signature-256
    F->>F: HMAC-SHA256(corps brut, app secret)
    alt signature invalide
        F-->>M: 401
    else valide
        F->>F: parcourir entry[].changes[].value
        F->>F: statuses[] → log
        loop chaque messages[]
            F->>P: publish(data, attributs)
        end
        alt toutes confirmées
            F-->>M: 200
        else un échec
            F-->>M: 500 (Meta renvoie)
        end
    end
```

Message publié (un par message WhatsApp) :

| Partie | Contenu |
|---|---|
| `data` (JSON UTF-8) | `{"message": <messages[i] brut>, "metadata": <value.metadata>, "contacts": <value.contacts>}` |
| attributs | `phone` = `messages[i].from`, `wamid` = `messages[i].id`, `type` = `messages[i].type`, `timestamp` = `messages[i].timestamp` |

Organisation du code (une responsabilité par module, logique testable sans GCP). Seul `function/`
est zippé et déployé ; tests et outillage restent à la racine.

| Fichier | Rôle |
|---|---|
| `function/main.py` | point d'entrée `webhook(request)` : construit une fois la config et le client Pub/Sub |
| `function/whatsapp_webhook/handler.py` | couche HTTP : aiguille la méthode, assemble les briques, codes de réponse |
| `function/whatsapp_webhook/signature.py` | vérification HMAC en temps constant (`hmac.compare_digest`) |
| `function/whatsapp_webhook/notification.py` | extraction des messages et statuts depuis l'enveloppe Meta |
| `function/whatsapp_webhook/publisher.py` | publication Pub/Sub derrière un `Protocol`, attente des confirmations |
| `function/whatsapp_webhook/config.py` | lecture des variables d'environnement (topic, secrets) |
| `function/whatsapp_webhook/logs.py` | journaux JSON structurés |
| `function/requirements.txt` | exporté par `uv export`, installé par Cloud Run functions |
| `infra/` | Terraform |

## Décisions

- **Cloud Run functions (2e gén.) plutôt que FastAPI sur Cloud Run** (écart avec l'architecture cible) : deux routes, déploiement depuis les sources, pas d'image à gérer ; tourne sur Cloud Run, migration possible sans changer d'infra. Écarté : FastAPI + image, du travail sans valeur ici.
- **Invocation publique (`allUsers`)** : Meta ne sait pas s'authentifier auprès de Google ; l'authentification est la signature HMAC. Écarté : IAM sur l'appel, incompatible avec Meta.
- **Publier puis acquitter, réponse 5xx sur échec** : aucune perte, au prix de doublons dédoublonnés par `wamid` côté consommateur. Écarté : dédoublonner dans le webhook (perte possible si crash entre enregistrement et publication, état à gérer).
- **Un message Pub/Sub par message WhatsApp** : dédoublonnage et relivraison à la granularité du message. Écarté : l'enveloppe entière (dédoublonnage et relivraison par paquet).
- **Pas d'ordering key Pub/Sub** : Meta ne garantit pas l'ordre ; le `timestamp` en attribut suffit au consommateur, sans risque qu'un message bloqué fige la file d'un client.
- **Secrets en Secret Manager, valeurs hors Terraform** : Terraform crée les secrets et les droits ; les valeurs sont ajoutées par `gcloud secrets versions add`, donc absentes du code et de l'état Terraform. Exposées à la fonction en variables d'environnement secrètes.
- **Compte de service dédié** : `roles/pubsub.publisher` sur le topic, `roles/secretmanager.secretAccessor` sur les deux secrets, rien d'autre.
- **État Terraform dans un bucket GCS** (`gs://metal-calculus-508111-p8-tfstate`, préfixe `whatsapp-webhook`), créé une fois par `gcloud` : l'état survit à la machine. Écarté : état local, perdu ou désynchronisé facilement.
- **Sources de la fonction zippées par Terraform** (`archive_file` → objet GCS) ; `requirements.txt` exporté depuis `uv` (`uv export`), car Cloud Run functions installe depuis ce fichier. Un changement de code change le hash du zip, donc `terraform apply` redéploie.
- **README : commandes Terraform** pour créer (`init` + `apply`), synchroniser (`plan -refresh-only` / `apply -refresh-only`) et mettre à jour (`plan` puis `apply`), plus l'ajout des valeurs de secrets.
- **Journaux structurés** (JSON sur stdout, lus par Cloud Logging) ; jamais le contenu des messages ni le corps brut, seulement `wamid`, `type`, statut et erreurs.

## Risques

- [Signature calculée sur un corps déjà re-sérialisé → toutes les requêtes rejetées] → HMAC sur `request.get_data()` brut ; test avec un corps réel de Meta.
- [Démarrage à froid lent → Meta renvoie, doublons] → doublons acceptés par conception ; `min_instance_count` laissé à 0 pour le coût, à revoir si les relances sont fréquentes.
- [URL publique attaquée en volume → coût] → rejet 401 avant tout appel Pub/Sub ; `max_instance_count` borné (5).
- [Fuite de données personnelles dans les journaux] → journaux limités aux identifiants techniques (voir décision).
