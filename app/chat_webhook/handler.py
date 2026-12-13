"""Traitement d'un message reçu, indépendant du framework web.

Ordre : signature (avant toute lecture du formulaire) → validation → archivage → publication.
"""

from dataclasses import dataclass
from http import HTTPStatus

from chat_webhook.claim_message import (
    Attachment,
    ClaimMessage,
    InvalidClaimMessageError,
    parse_claim_message,
)
from chat_webhook.config import Settings
from chat_webhook.logs import ERROR, INFO, WARNING, log_event
from chat_webhook.media_archive import ArchivedMedia, ArchiveError, MediaArchive
from chat_webhook.publisher import MessagePublisher, PublishError
from chat_webhook.signature import is_valid_signature


@dataclass(frozen=True)
class Reception:
    """Issue d'un message : statut HTTP et, s'il est accepté avec un fichier, le média écrit."""

    status: HTTPStatus
    media: ArchivedMedia | None = None


class WebhookHandler:
    def __init__(
        self, settings: Settings, archive: MediaArchive, publisher: MessagePublisher
    ) -> None:
        self._settings = settings
        self._archive = archive
        self._publisher = publisher

    def is_authentic(self, body: bytes, signature: str | None) -> bool:
        if is_valid_signature(body, signature, self._settings.shared_secret):
            return True
        log_event(WARNING, "message_signature_invalid")
        return False

    def receive(self, raw_message: str | None, attachment: Attachment | None) -> Reception:
        """À appeler seulement pour une requête authentique."""
        try:
            message = parse_claim_message(raw_message, attachment)
        except InvalidClaimMessageError as error:
            log_event(WARNING, "message_invalid", error=str(error))
            return Reception(HTTPStatus.BAD_REQUEST)
        return self._forward(message)

    def _forward(self, message: ClaimMessage) -> Reception:
        try:
            media = self._archive_media(message)
            self._publisher.publish(message, media)
        except (ArchiveError, PublishError) as error:
            log_event(ERROR, "message_forward_failed", message_id=message.id, error=repr(error))
            return Reception(HTTPStatus.INTERNAL_SERVER_ERROR)
        log_event(
            INFO,
            "message_published",
            message_id=message.id,
            order_id=message.order_id,
            type=message.type,
            gcs_uri=media.gcs_uri if media else "",
        )
        return Reception(HTTPStatus.OK, media)

    def _archive_media(self, message: ClaimMessage) -> ArchivedMedia | None:
        return self._archive.store(message) if message.attachment else None
