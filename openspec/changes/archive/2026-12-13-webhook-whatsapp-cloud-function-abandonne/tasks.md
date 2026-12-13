# Tâches

## 1. Socle du projet

- [x] 1.1 `pyproject.toml` (Python 3.12, `functions-framework`, `google-cloud-pubsub` ; dev : `pytest`, `ruff`) et config `ruff`/`pytest` alignées sur bazar-atlas — `uv sync` passe
- [x] 1.2 Arborescence `main.py` + paquet `whatsapp_webhook/` + `tests/`, `.gitignore` (Terraform, venv) — `uv run pytest` s'exécute (0 test)
- [x] 1.3 `whatsapp_webhook/config.py` : lecture de `PUBSUB_TOPIC`, `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_APP_SECRET`, erreur claire si absente — tests unitaires

## 2. Vérification et authentification

- [x] 2.1 `GET` de vérification (token correct → challenge, sinon 403) — tests des 3 scénarios « Vérification du webhook »
- [x] 2.2 `whatsapp_webhook/signature.py` : HMAC-SHA256 sur le corps brut, comparaison en temps constant — tests « Authentification des notifications » avec un corps Meta réel signé
- [x] 2.3 Méthodes autres que `GET`/`POST` → 405 — test « Méthode non prise en charge »

## 3. Lecture des notifications et publication

- [x] 3.1 `whatsapp_webhook/notification.py` : extraction des messages (avec `metadata`, `contacts`) et des statuts depuis `entry[].changes[].value` ; corps illisible → erreur dédiée — tests avec fixtures JSON Meta (texte, audio, image, plusieurs messages, statut seul)
- [x] 3.2 `whatsapp_webhook/publisher.py` : interface de publication + implémentation Pub/Sub (data JSON, attributs `phone`, `wamid`, `type`, `timestamp`), attente de toutes les confirmations — tests avec un faux publieur
- [x] 3.3 `main.py` : assemblage `POST` (401 / 400 / statuts journalisés / publication / 200 ou 5xx) — tests de tous les scénarios « Publication », « Statuts », « Accusé de réception », « Corps illisible »
- [x] 3.4 Journaux JSON structurés sans contenu de message — test vérifiant qu'aucun texte client n'apparaît dans les journaux
- [x] 3.5 Essai local : `uv run functions-framework --target=webhook` + `curl` signé — réponse 200 et publication vers l'émulateur Pub/Sub ou un faux publieur

## 4. Infrastructure Terraform

- [x] 4.1 Bucket d'état `gs://metal-calculus-508111-p8-tfstate` créé par `gcloud` (documenté) et backend GCS (préfixe `whatsapp-webhook`) — `terraform init` réussit
- [x] 4.2 `infra/` : APIs requises, topic `whatsapp-inbound`, secrets `whatsapp-verify-token` et `whatsapp-app-secret` (sans valeur), compte de service et ses droits minimaux — `terraform validate` et `terraform plan` sans erreur
- [x] 4.3 Fonction 2e gén. (`europe-west1`, Python 3.12, entrée `webhook`, sources zippées avec `requirements.txt` exporté par `uv export`, variables secrètes, `max_instance_count = 5`, invocation `allUsers`), URL en output — `terraform plan` sans erreur
- [x] 4.4 Valeurs des secrets ajoutées (`gcloud secrets versions add`) puis `terraform apply` — `curl` sur l'URL : `GET` avec le bon token renvoie le challenge, `POST` non signé renvoie 401

## 5. CI et documentation

- [ ] 5.1 GitHub Actions : `ruff check`, `ruff format --check`, `pytest`, `terraform fmt -check` et `terraform validate` — workflow vert sur une branche
- [ ] 5.2 README : rôle du webhook, schéma, essai local, prérequis (gcloud, Terraform, uv, app Meta), commandes Terraform pour **créer** (bucket d'état, `init`, secrets, `apply`), **synchroniser** (`plan -refresh-only`, `apply -refresh-only`) et **mettre à jour** (`plan`, `apply` après changement de code ou d'infra) — relecture : chaque commande exécutée une fois avec succès

## 6. Branchement Meta (manuel)

- [x] 6.1 Console Meta : URL de la fonction + verify token, abonnement au champ `messages` ; étapes notées dans le README — Meta affiche le webhook comme vérifié
- [ ] 6.2 Essai de bout en bout : message texte puis vocal envoyés au numéro de test — deux messages visibles dans un abonnement Pub/Sub de test (`gcloud pubsub subscriptions pull`) avec les bons attributs

## Suite du workflow

- Lancer le skill `sync-architecture` (brique « Webhook WhatsApp » ✅, écart Cloud Function tranché).
- Archiver le change (`/openspec-archive-change`).
- Changes suivants : agent « où est ma commande » (dédoublonnage par `wamid`), archivage des conversations.
