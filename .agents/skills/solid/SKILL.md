---
name: solid
description: Principes SOLID appliqués à l'architecture Python/FastAPI de ce projet (routers, services, modèles, schémas, dépendances). Utiliser à chaque conception ou implémentation (design, apply), à chaque revue d'architecture, et quand l'utilisateur parle de SOLID, de couplage, de responsabilités ou d'extensibilité.
---

Applique ces principes quand tu conçois ou écris du code. En revue, cite le fichier et la
ligne, le principe enfreint, le risque concret et la correction proposée. SOLID sert la
lisibilité et le changement : ne crée pas d'abstraction sans besoin réel (YAGNI prime).

## Couches du projet (rappel)

```
api/ (routers)  -->  services/  -->  models (SQLAlchemy)
     |                  |
  schemas (Pydantic)   errors (exceptions métier)
```

- Un router ne contient **aucune règle métier** et aucune requête SQL : il valide, délègue
  à un service, convertit en schéma de sortie.
- Un service ne connaît **ni HTTP, ni FastAPI** (pas de `HTTPException`, pas de `Request`) :
  il lève des exceptions métier, traduites en codes HTTP par les handlers de `main.py`.
- Les modèles SQLAlchemy ne sortent jamais de l'API : toujours un schéma Pydantic.

## S — Responsabilité unique

Une classe ou un module n'a **qu'une raison de changer**.
- Séparer lecture (`queries`) et écriture (`actions`), persistance (models) et contrat (schemas).
- Signal d'alerte : un fichier qui importe à la fois FastAPI, SQLAlchemy et des règles métier.

## O — Ouvert/fermé

Ajouter un comportement en **ajoutant** du code, pas en modifiant une cascade de `if`.
- Un nouveau type d'action ou d'anomalie = une nouvelle entrée (Enum + fonction/stratégie),
  pas un `if kind == ...` de plus dans cinq endroits.
- Utiliser des dictionnaires de dispatch ou du polymorphisme quand les cas se multiplient.

## L — Substitution de Liskov

Un sous-type doit pouvoir remplacer son parent sans surprise.
- Un schéma qui hérite d'un autre (`AmountIn(ReasonIn)`) ne fait qu'**ajouter** des champs,
  il ne relâche ni ne contredit les contraintes du parent.
- Une implémentation alternative (faux service en test) respecte le même contrat :
  mêmes exceptions, mêmes types de retour.

## I — Ségrégation des interfaces

Les clients ne dépendent que de ce qu'ils utilisent.
- Schémas de sortie ciblés (`OrderSummaryOut` pour une liste, `OrderOut` pour le détail)
  plutôt qu'un schéma géant.
- Si une abstraction est nécessaire, préférer de petits `typing.Protocol` à une grosse classe
  de base.

## D — Inversion des dépendances

Le code de haut niveau dépend d'abstractions injectées, pas de détails construits sur place.
- Injecter via `Depends` (session, settings, services) ; ne jamais instancier un engine ou lire
  l'environnement au milieu d'une fonction métier.
- Les services reçoivent la `Session` en paramètre : c'est ce qui permet aux tests de la
  remplacer (`dependency_overrides`).
- Configuration centralisée dans `Settings` (pydantic-settings), jamais de `os.environ` épars.

## Checklist avant de rendre la main

1. Aucun router ne contient de règle métier ni de SQL.
2. Aucun service n'importe FastAPI.
3. Ajouter un nouveau cas ne demande pas de modifier plusieurs `if` existants.
4. Les dépendances (session, config) sont injectées, pas créées sur place.
5. Aucune abstraction sans au moins deux usages réels ou un besoin de test.
