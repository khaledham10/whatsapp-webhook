# Spec Delta

## Purpose

Recevoir les événements envoyés par WhatsApp Cloud API, s'assurer qu'ils viennent de Meta et
transmettre chaque message client à la suite de la chaîne sans en perdre aucun.

## ADDED Requirements

### Requirement: Vérification du webhook
Le webhook SHALL répondre à la requête de vérification de Meta en renvoyant la valeur
`hub.challenge` lorsque `hub.mode` vaut `subscribe` et que `hub.verify_token` est égal au verify
token configuré. Dans tous les autres cas, il MUST refuser la requête (403).

#### Scenario: Token correct
- **WHEN** une requête `GET` arrive avec `hub.mode=subscribe`, le bon `hub.verify_token` et `hub.challenge=1158201444`
- **THEN** la réponse est 200 avec le corps `1158201444`

#### Scenario: Token incorrect
- **WHEN** une requête `GET` arrive avec un `hub.verify_token` différent du token configuré
- **THEN** la réponse est 403 et le challenge n'est pas renvoyé

#### Scenario: Paramètres manquants
- **WHEN** une requête `GET` arrive sans `hub.mode` ou sans `hub.verify_token`
- **THEN** la réponse est 403

### Requirement: Authentification des notifications
Le webhook MUST vérifier, pour chaque `POST`, que l'en-tête `X-Hub-Signature-256` est égal au
HMAC-SHA256 du corps brut calculé avec l'app secret Meta. Un appel sans signature ou avec une
signature invalide MUST être rejeté (401) sans qu'aucun message ne soit publié.

#### Scenario: Signature valide
- **WHEN** un `POST` arrive avec une signature calculée sur son corps avec l'app secret
- **THEN** l'appel est traité

#### Scenario: Signature absente
- **WHEN** un `POST` arrive sans en-tête `X-Hub-Signature-256`
- **THEN** la réponse est 401 et rien n'est publié

#### Scenario: Corps modifié
- **WHEN** un `POST` arrive avec une signature calculée sur un autre corps
- **THEN** la réponse est 401 et rien n'est publié

### Requirement: Publication des messages clients
Le webhook SHALL publier chaque message client contenu dans une notification authentifiée, quel
que soit son type, sous la forme d'un message distinct sur le topic des messages entrants. Le
contenu publié MUST comprendre le message brut et son contexte brut (`metadata`, `contacts`) ;
les attributs MUST être `phone` (numéro de l'expéditeur, tel que Meta le transmet), `wamid`,
`type` et `timestamp`.

#### Scenario: Un message texte
- **WHEN** une notification authentifiée contient un message `text` de `33612345678`
- **THEN** un message est publié avec `phone=33612345678`, le `wamid`, `type=text` et le `timestamp` du message
- **AND** son contenu contient le message brut, `metadata` et `contacts`

#### Scenario: Plusieurs messages dans une notification
- **WHEN** une notification authentifiée contient trois messages
- **THEN** trois messages distincts sont publiés, un par `wamid`

#### Scenario: Message média
- **WHEN** une notification authentifiée contient un message `audio`, `image`, `video` ou `document`
- **THEN** il est publié tel quel, avec son `type`, sans téléchargement du média

### Requirement: Statuts de livraison
Le webhook SHALL journaliser les statuts de livraison (`sent`, `delivered`, `read`, `failed`)
reçus dans une notification authentifiée, et MUST NOT les publier sur le topic des messages entrants.

#### Scenario: Notification de statut
- **WHEN** une notification authentifiée ne contient qu'un statut `delivered`
- **THEN** le statut est journalisé, rien n'est publié et la réponse est 200

### Requirement: Accusé de réception et livraison au moins une fois
Le webhook SHALL répondre 200 seulement après la publication confirmée de tous les messages
clients de la notification. Si une publication échoue, il MUST répondre par une erreur serveur
(5xx) pour que Meta renvoie la notification ; les doublons qui en résultent sont acceptés.

#### Scenario: Publication réussie
- **WHEN** tous les messages d'une notification authentifiée sont publiés
- **THEN** la réponse est 200

#### Scenario: Échec de publication
- **WHEN** la publication d'un des messages d'une notification échoue
- **THEN** la réponse est 5xx et l'erreur est journalisée

#### Scenario: Notification renvoyée par Meta
- **WHEN** Meta renvoie une notification déjà reçue
- **THEN** ses messages sont publiés à nouveau, avec les mêmes `wamid`

### Requirement: Requêtes invalides
Le webhook MUST répondre 400 à un `POST` authentifié dont le corps n'est pas une notification
WhatsApp lisible, et 405 à toute autre méthode HTTP que `GET` et `POST`. Rien n'est publié.

#### Scenario: Corps illisible
- **WHEN** un `POST` correctement signé contient un corps qui n'est pas du JSON
- **THEN** la réponse est 400, l'erreur est journalisée et rien n'est publié

#### Scenario: Méthode non prise en charge
- **WHEN** une requête `PUT` arrive
- **THEN** la réponse est 405
