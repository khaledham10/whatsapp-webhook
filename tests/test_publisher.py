import json
from concurrent.futures import Future

import pytest

from chat_webhook.claim_message import Attachment, ClaimMessage
from chat_webhook.media_archive import ArchivedMedia
from chat_webhook.publisher import PublishError, PubSubPublisher, to_pubsub_data
from conftest import claim

TOPIC = "projects/demo/topics/chat-inbound"
VOICE = ClaimMessage(claim("audio", voice=True), Attachment(b"opus", "audio/ogg", "vocal.ogg"))
VOICE_MEDIA = ArchivedMedia("gs://demo-chat-media/BA-2026-000301/m-1.ogg", "audio/ogg", 4)


class RecordingClient:
    def __init__(self, *, error: Exception | None = None) -> None:
        self.calls: list[tuple[str, bytes, dict[str, str]]] = []
        self._error = error

    def publish(self, topic: str, data: bytes, **attributes: str) -> Future:
        self.calls.append((topic, data, attributes))
        future: Future = Future()
        if self._error:
            future.set_exception(self._error)
        else:
            future.set_result("msg-1")
        return future


def test_data_carries_the_message_and_its_gcs_link():
    data = json.loads(to_pubsub_data(VOICE, VOICE_MEDIA))

    assert data["message"] == VOICE.content
    assert data["media"] == {
        "gcs_uri": "gs://demo-chat-media/BA-2026-000301/m-1.ogg",
        "mime_type": "audio/ogg",
        "size_bytes": 4,
    }


def test_text_has_no_media():
    assert json.loads(to_pubsub_data(ClaimMessage(claim(), None), None))["media"] is None


def test_message_is_published_with_its_attributes():
    client = RecordingClient()

    PubSubPublisher(client, TOPIC).publish(VOICE, VOICE_MEDIA)

    [(topic, _, attributes)] = client.calls
    assert topic == TOPIC
    assert attributes == {"order_id": "BA-2026-000301", "message_id": "m-1", "type": "audio"}


def test_publish_failure_is_reported():
    with pytest.raises(PublishError):
        PubSubPublisher(RecordingClient(error=TimeoutError()), TOPIC).publish(VOICE, VOICE_MEDIA)
