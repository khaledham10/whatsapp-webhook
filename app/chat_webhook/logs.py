"""Journaux structurés : une ligne JSON sur stdout, lue par Cloud Logging.

Règle : uniquement des identifiants techniques (message, commande, type, lien, erreur).
Jamais le contenu d'un message, un nom ou le corps brut d'une requête.
"""

import json
import sys

INFO = "INFO"
WARNING = "WARNING"
ERROR = "ERROR"


def log_event(severity: str, event: str, **fields: str | int) -> None:
    line = {"severity": severity, "message": event, **fields}
    print(json.dumps(line, ensure_ascii=False), file=sys.stdout, flush=True)
