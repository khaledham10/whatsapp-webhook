"""Lecture et validation d'un message du chat de réclamation (champs `message` et `file`)."""

import json
import re
from dataclasses import dataclass
from typing import Any

JsonObject = dict[str, Any]

MAX_FILE_BYTES = 100 * 1024 * 1024
TEXT = "text"
MEDIA_FAMILIES = {"image": "image/", "video": "video/", "audio": "audio/", "document": ""}
"""Type de message média → préfixe MIME attendu ("" : tout type accepté)."""

ORDER_ID = re.compile(r"BA-\d{4}-\d{6}")
MESSAGE_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
"""L'identifiant entre dans un chemin Cloud Storage : caractères sûrs uniquement."""


class InvalidClaimMessageError(ValueError):
    """La requête ne contient pas un message de réclamation valide."""


@dataclass(frozen=True)
class Attachment:
    content: bytes
    mime_type: str
    filename: str


@dataclass(frozen=True)
class ClaimMessage:
    """Un message valide, avec son contenu JSON tel qu'envoyé par le chat."""

    content: JsonObject
    attachment: Attachment | None

    @property
    def id(self) -> str:
        return self.content["id"]

    @property
    def order_id(self) -> str:
        return self.content["order_id"]

    @property
    def type(self) -> str:
        return self.content["type"]


def parse_claim_message(raw_message: str | None, attachment: Attachment | None) -> ClaimMessage:
    content = _load_json_object(raw_message)
    _check_identity(content)
    _check_body(content, attachment)
    return ClaimMessage(content=content, attachment=attachment)


def _load_json_object(raw_message: str | None) -> JsonObject:
    if not raw_message:
        raise InvalidClaimMessageError("Champ `message` absent")
    try:
        content = json.loads(raw_message)
    except json.JSONDecodeError as error:
        raise InvalidClaimMessageError("Le champ `message` n'est pas du JSON") from error
    if not isinstance(content, dict):
        raise InvalidClaimMessageError("Le champ `message` n'est pas un objet")
    return content


def _check_identity(content: JsonObject) -> None:
    if not _matches(MESSAGE_ID, content.get("id")):
        raise InvalidClaimMessageError("Identifiant de message absent ou invalide")
    if not _matches(ORDER_ID, content.get("order_id")):
        raise InvalidClaimMessageError("N° de commande absent ou mal formé")
    sent_at = content.get("sent_at")
    if not isinstance(sent_at, int) or isinstance(sent_at, bool) or sent_at <= 0:
        raise InvalidClaimMessageError("Date d'envoi absente ou invalide")


def _check_body(content: JsonObject, attachment: Attachment | None) -> None:
    message_type = content.get("type")
    if message_type == TEXT:
        if attachment is not None or not str(content.get("text") or "").strip():
            raise InvalidClaimMessageError("Un texte doit avoir un contenu et aucun fichier")
        return
    if message_type not in MEDIA_FAMILIES:
        raise InvalidClaimMessageError("Type de message inconnu")
    if attachment is None or not attachment.content:
        raise InvalidClaimMessageError("Un média doit joindre son fichier")
    if len(attachment.content) > MAX_FILE_BYTES:
        raise InvalidClaimMessageError("Fichier trop lourd (100 Mo maximum)")
    if not attachment.mime_type.startswith(MEDIA_FAMILIES[message_type]):
        raise InvalidClaimMessageError("Type de fichier incohérent avec le type de message")


def _matches(pattern: re.Pattern[str], value: Any) -> bool:
    return isinstance(value, str) and pattern.fullmatch(value) is not None
