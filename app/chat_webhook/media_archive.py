"""Archivage des médias dans Cloud Storage : `<n° de commande>/<id du message>.<extension>`."""

import hashlib
import mimetypes
import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Protocol

from google.api_core.exceptions import PreconditionFailed
from google.cloud import storage

from chat_webhook.claim_message import ClaimMessage

DEFAULT_EXTENSION = "bin"
EXTENSION = re.compile(r"[a-z0-9]{1,8}")
UPLOAD_TIMEOUT_SECONDS = 30


class ArchiveError(RuntimeError):
    """Le média n'a pas pu être écrit : l'expéditeur doit renvoyer le message."""


@dataclass(frozen=True)
class ArchivedMedia:
    gcs_uri: str
    mime_type: str
    size_bytes: int


class MediaArchive(Protocol):
    def store(self, message: ClaimMessage) -> ArchivedMedia:
        """Écrit le fichier du message (idempotent) ; lève `ArchiveError` en cas d'échec."""
        ...


def object_name(message: ClaimMessage) -> str:
    return f"{message.order_id}/{message.id}.{_extension(message)}"


def _extension(message: ClaimMessage) -> str:
    attachment = message.attachment
    assert attachment is not None
    # L'extension du fichier d'origine d'abord : celle déduite du type MIME varie selon le système.
    essence = attachment.mime_type.split(";")[0].strip().lower()
    guessed = PurePosixPath(attachment.filename).suffix or mimetypes.guess_extension(essence) or ""
    extension = guessed.removeprefix(".").lower()
    return extension if EXTENSION.fullmatch(extension) else DEFAULT_EXTENSION


class GcsMediaArchive:
    def __init__(self, client: storage.Client, bucket_name: str) -> None:
        self._bucket = client.bucket(bucket_name)

    def store(self, message: ClaimMessage) -> ArchivedMedia:
        attachment = message.attachment
        assert attachment is not None
        blob = self._bucket.blob(object_name(message))
        blob.metadata = {"sha256": hashlib.sha256(attachment.content).hexdigest()}
        try:
            # if_generation_match=0 : écrit seulement si l'objet n'existe pas encore.
            # Un renvoi du même message trouve l'objet déjà écrit, sans droit de suppression.
            blob.upload_from_string(
                attachment.content,
                content_type=attachment.mime_type,
                if_generation_match=0,
                timeout=UPLOAD_TIMEOUT_SECONDS,
            )
        except PreconditionFailed:
            pass
        except Exception as error:
            # Toute autre erreur (réseau, droits, délai) a la même issue : l'expéditeur renvoie.
            raise ArchiveError("Écriture Cloud Storage échouée") from error
        return ArchivedMedia(
            gcs_uri=f"gs://{self._bucket.name}/{blob.name}",
            mime_type=attachment.mime_type,
            size_bytes=len(attachment.content),
        )
