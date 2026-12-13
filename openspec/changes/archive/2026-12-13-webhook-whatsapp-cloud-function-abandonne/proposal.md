> **Abandonné le 2026-12-13** : WhatsApp et Meta retirés, remplacé par
> `2026-12-13-reception-chat-reclamation`.

# Proposal

## Besoin

Le jalon 2 démarre par la porte d'entrée : recevoir les messages WhatsApp envoyés par Meta
(WhatsApp Cloud API), vérifier qu'ils viennent bien de Meta et les transmettre à l'agent sans en
perdre aucun, même si la suite de la chaîne est en panne.

## Ce qui change

- Une Cloud Run function (Python) expose le webhook WhatsApp sur une URL publique.
- `GET` : poignée de main de vérification Meta (verify token → `hub.challenge`), une fois à la configuration.
- `POST` : signature `X-Hub-Signature-256` contrôlée à chaque appel ; appel rejeté si absente ou invalide.
- Chaque message client, quel que soit son type, est publié tel quel dans un topic Pub/Sub,
  **un message Pub/Sub par message WhatsApp**, avec les attributs `phone`, `wamid`, `type`, `timestamp`.
- Les statuts (`sent`, `delivered`, `read`, `failed`) sont journalisés, pas publiés.
- Livraison au moins une fois : si la publication échoue, réponse 5xx pour que Meta relance.
- Infrastructure en Terraform dans le dépôt (fonction, topic, secrets, compte de service dédié),
  commandes Terraform documentées dans le README (créer, synchroniser, mettre à jour).
- CI GitHub Actions : lint et tests.

## Hors périmètre

- L'agent, la réponse au client, le lien numéro → client du back-office.
- Le dédoublonnage par `wamid` (fait par le consommateur).
- L'archivage des conversations (abonnement Pub/Sub → BigQuery, plus tard).
- L'exploitation des statuts de livraison (jalon 8).
- Le déploiement automatique depuis la CI.
- La création de l'app Meta développeur (prérequis).

## Capabilities

### New Capabilities
- `reception-whatsapp`: réception des événements WhatsApp Cloud API — vérification du webhook,
  authentification des appels, publication des messages clients, traitement des statuts.

### Modified Capabilities

## Impact

- Dépôt `whatsapp-webhook` : code de la fonction, tests, Terraform, CI, README.
- GCP `metal-calculus-508111-p8` (`europe-west1`) : Cloud Run function, topic Pub/Sub,
  2 secrets Secret Manager, compte de service.
- Console Meta : URL du webhook et abonnement au champ `messages`.
- `../architecture/README.md` : brique « Webhook WhatsApp » mise à jour après l'apply.
