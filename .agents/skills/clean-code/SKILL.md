---
name: clean-code
description: Règles de clean code pour écrire ou relire du code Python (FastAPI, Pydantic, SQLAlchemy) dans ce projet. Utiliser à chaque implémentation (apply), refactoring ou revue de code, et quand l'utilisateur parle de lisibilité, nommage, duplication ou « code propre ».
---

Applique ces règles au code que tu écris ou modifies. En revue, cite le fichier et la ligne,
la règle enfreinte et la correction proposée. Ne réécris pas du code hors du périmètre demandé :
signale-le seulement.

## Nommage

- Un nom dit **ce que c'est** ou **ce que ça fait**, sans commentaire pour l'expliquer :
  `refunded_cents`, pas `amount2` ; `find_customer_orders`, pas `process`.
- Vocabulaire du domaine, le même partout : commande, remboursement, avoir, réexpédition.
  Un concept = un mot (pas `order` ici et `purchase` ailleurs).
- Unités dans le nom quand elles comptent : `*_cents`, `*_days`.
- Booléens en question : `is_shipped`, `has_invoice`.
- Pas d'abréviations obscures ni de préfixes de type (`str_name`, `lst_orders`).

## Fonctions

- **Une seule chose**, à un seul niveau d'abstraction. Si tu dois écrire « et » pour la décrire,
  découpe-la.
- Courtes : viser moins de 20 lignes ; au-delà, extraire des fonctions nommées.
- Peu d'arguments (3 au plus) ; sinon un objet (modèle Pydantic, dataclass).
- Pas d'argument booléen qui change le comportement (`send(order, True)`) : deux fonctions.
- Pas d'effet de bord caché : une fonction `get_*` ne modifie rien.
- Retour anticipé (guard clauses) plutôt que des `if` imbriqués.

## Duplication (DRY) et simplicité (KISS, YAGNI)

- Une règle métier ou une conversion à **un seul endroit** (ex. centimes → euros).
- Mais pas d'abstraction prématurée : on factorise à la deuxième ou troisième répétition réelle.
- Pas de code « pour plus tard », de paramètre inutilisé ou de branche morte.

## Erreurs

- Exceptions métier explicites (`NotFoundError`, `BusinessRuleError`), jamais de `None`
  ou de code de retour magique pour signaler une erreur.
- Ne jamais avaler une exception (`except Exception: pass`). Attraper le plus précis possible.
- Valider aux frontières (entrées API via Pydantic) ; l'intérieur fait confiance aux types.
- Vérifier toutes les règles **avant** d'écrire en base.

## Commentaires

- Le code s'explique par ses noms. Un commentaire dit **pourquoi**, jamais **quoi**.
- Pas de code commenté, pas de TODO sans changement OpenSpec associé.
- Docstring courte sur les fonctions publiques d'un service quand l'intention n'est pas évidente.

## Structure et style Python

- Type hints partout ; `Annotated` pour les dépendances et contraintes FastAPI.
- Constantes nommées au lieu de nombres magiques (`ANOMALY_RATE = 0.12`).
- Imports en haut, triés (ruff) ; pas d'import circulaire.
- Préférer les structures immuables et les fonctions pures dans la logique métier.
- `ruff check` et `ruff format --check` doivent passer.

## Tests

- Un test vérifie **un comportement**, nommé comme une phrase :
  `test_refund_above_paid_amount_is_refused`.
- Structure Arrange / Act / Assert, sans logique (pas de boucle ni de `if`).
- Tester le comportement observable (API, services), pas les détails d'implémentation.
- Tout bug corrigé reçoit d'abord un test qui le reproduit.

## Checklist avant de rendre la main

1. Les noms se lisent comme le métier.
2. Aucune fonction ne fait deux choses.
3. Aucune duplication de règle métier.
4. Aucune erreur silencieuse.
5. Tests verts, ruff vert, aucun code mort.
