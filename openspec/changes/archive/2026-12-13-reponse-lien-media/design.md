# Conception technique

## Contexte

- `WebhookHandler.receive` renvoie un `HTTPStatus` ; `main.py` le traduit en texte brut.
- Le chemin du média est déjà calculé par `GcsMediaArchive.store` (`ArchivedMedia.gcs_uri`).

## Décisions

- `receive` renvoie un résultat `(status, archived)` : le lien vient de l'écriture réelle. Écarté :
  recalcul dans `main.py`.
- Réponse 200 en `application/json` ; erreurs inchangées (texte brut) : le chat lit le code d'abord.
- Renvoi d'un message déjà écrit : même lien, l'écriture idempotente ne change pas le chemin.

## Risques

- Ancien chat déployé : il ignore le corps de la réponse, rien ne casse.
