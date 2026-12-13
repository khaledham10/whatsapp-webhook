# Spec Delta

## ADDED Requirements

### Requirement: Lien du média dans la réponse
Un message accepté SHALL recevoir une réponse 200 en JSON `{"gcs_uri": …}` : le lien `gs://` du
fichier écrit, ou `null` pour un texte.

#### Scenario: Photo acceptée
- **WHEN** une photo valide du message `m-1` arrive pour `BA-2026-000301`
- **THEN** la réponse est 200 avec `gcs_uri` = `gs://<bucket>/BA-2026-000301/m-1.jpg`

#### Scenario: Texte accepté
- **WHEN** un texte valide arrive
- **THEN** la réponse est 200 avec `gcs_uri` = `null`
