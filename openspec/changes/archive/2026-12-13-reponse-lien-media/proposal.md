# Proposal

## Besoin

Le chat ne garde plus de copie des fichiers : il affiche les médias depuis GCS. Il doit donc
connaître le lien `gs://` écrit par le webhook.

## Ce qui change

- Une réponse 200 renvoie en JSON le lien `gs://` du média, ou `null` pour un texte.
- Les réponses d'erreur ne changent pas.

## Hors périmètre

- Le stockage du chat (change `plateforme-chat` de `bazar-atlas`).
- Le format publié dans Pub/Sub.

## Capabilities

### New Capabilities

### Modified Capabilities
- `reception-reclamations`: la réponse d'un message accepté porte le lien du média.

## Impact

- `app/main.py`, `app/chat_webhook/handler.py` ; README (tableau des réponses).
