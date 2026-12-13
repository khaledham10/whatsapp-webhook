# reception-reclamations Specification

## Purpose

Recevoir les messages du chat de réclamation, conserver leurs médias par commande et les
transmettre à la suite de la chaîne sans en perdre.

## Requirements

### Requirement: Authentification
Le webhook MUST rejeter (401) tout `POST` dont l'en-tête `X-Signature-256` n'est pas le
HMAC-SHA256 du corps brut avec le secret partagé ; rien n'est alors stocké ni publié.

#### Scenario: Signature invalide
- **WHEN** un `POST` arrive avec une signature fausse ou absente
- **THEN** la réponse est 401, aucun objet ni message n'est créé

### Requirement: Message de réclamation valide
Chaque message MUST porter un identifiant, une date, un n° de commande `BA-AAAA-NNNNNN` et un
type (texte, image, vidéo, audio, document) ; un média MUST joindre son fichier (100 Mo max).

#### Scenario: Commande absente
- **WHEN** un message signé arrive sans n° de commande ou avec un numéro mal formé
- **THEN** la réponse est 400 et rien n'est stocké ni publié

#### Scenario: Fichier trop lourd
- **WHEN** une vidéo de 101 Mo arrive
- **THEN** la réponse est 400

### Requirement: Médias rangés par commande
Le fichier d'un média SHALL être écrit dans le bucket des médias sous `<n° de commande>/`, au
même chemin pour un même message, et supprimé automatiquement après 1 an.

#### Scenario: Photo d'une commande
- **WHEN** une photo du message `m-1` arrive pour `BA-2026-000301`
- **THEN** l'objet `BA-2026-000301/m-1.jpg` existe dans le bucket

#### Scenario: Message renvoyé
- **WHEN** le même message arrive deux fois
- **THEN** un seul objet existe pour ce message

### Requirement: Publication
Le webhook SHALL publier un message Pub/Sub par message reçu, contenant le message et, pour un
média, son lien `gs://`, son type MIME et sa taille ; attributs `order_id`, `message_id`, `type`.

#### Scenario: Texte
- **WHEN** un texte valide arrive
- **THEN** un message est publié sans média et la réponse est 200

#### Scenario: Vocal
- **WHEN** un vocal valide arrive
- **THEN** le message publié porte le lien `gs://` du fichier

### Requirement: Aucune perte
Si l'écriture du média ou la publication échoue, le webhook MUST répondre en erreur serveur (5xx)
pour que l'expéditeur renvoie ; le consommateur dédoublonne par identifiant de message.

#### Scenario: Cloud Storage indisponible
- **WHEN** l'écriture du fichier échoue
- **THEN** la réponse est 5xx et rien n'est publié

### Requirement: Lien du média dans la réponse
Un message accepté SHALL recevoir une réponse 200 en JSON `{"gcs_uri": …}` : le lien `gs://` du
fichier écrit, ou `null` pour un texte.

#### Scenario: Photo acceptée
- **WHEN** une photo valide du message `m-1` arrive pour `BA-2026-000301`
- **THEN** la réponse est 200 avec `gcs_uri` = `gs://<bucket>/BA-2026-000301/m-1.jpg`

#### Scenario: Texte accepté
- **WHEN** un texte valide arrive
- **THEN** la réponse est 200 avec `gcs_uri` = `null`
