import json
from dataclasses import asdict
from typing import Protocol

from google.cloud import pubsub_v1

from chat_webhook.claim_message import ClaimMessage
from chat_webhook.media_archive import ArchivedMedia

PUBLISH_TIMEOUT_SECONDS = 10


class PublishError(RuntimeError):
    """Le message n'a pas pu être publié : l'expéditeur doit le renvoyer."""


class MessagePublisher(Protocol):
    def publish(self, message: ClaimMessage, media: ArchivedMedia | None) -> None:
        """Publie le message et attend la confirmation ; lève `PublishError` sinon."""
        ...


def to_pubsub_data(message: ClaimMessage, media: ArchivedMedia | None) -> bytes:
    content = {"message": message.content, "media": asdict(media) if media else None}
    return json.dumps(content, ensure_ascii=False).encode()


def to_pubsub_attributes(message: ClaimMessage) -> dict[str, str]:
    return {"order_id": message.order_id, "message_id": message.id, "type": message.type}


class PubSubPublisher:
    def __init__(self, client: pubsub_v1.PublisherClient, topic_path: str) -> None:
        self._client = client
        self._topic_path = topic_path

    def publish(self, message: ClaimMessage, media: ArchivedMedia | None) -> None:
        future = self._client.publish(
            self._topic_path,
            to_pubsub_data(message, media),
            **to_pubsub_attributes(message),
        )
        try:
            future.result(timeout=PUBLISH_TIMEOUT_SECONDS)
        except Exception as error:
            # Toute erreur de publication (réseau, droits, délai) a la même issue : renvoi.
            raise PublishError("Publication Pub/Sub échouée") from error
