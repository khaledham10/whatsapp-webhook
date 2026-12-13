import json
import uuid
from dataclasses import dataclass

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from chat_webhook.claim_message import ClaimMessage
from chat_webhook.config import Settings
from chat_webhook.handler import WebhookHandler
from chat_webhook.media_archive import ArchivedMedia, ArchiveError, object_name
from chat_webhook.publisher import PublishError
from chat_webhook.signature import sign
from main import create_app

SHARED_SECRET = "test-shared-secret"
ORDER_ID = "BA-2026-000301"
BUCKET = "demo-chat-media"


def claim(message_type: str = "text", **fields) -> dict:
    content = {
        "id": "m-1",
        "sent_at": 1765540000,
        "order_id": ORDER_ID,
        "type": message_type,
    }
    if message_type == "text":
        content["text"] = "Ma commande est arrivée abîmée"
    return {**content, **fields}


@dataclass(frozen=True)
class Upload:
    content: bytes
    mime_type: str
    filename: str


def multipart_body(message: dict | str | None, upload: Upload | None) -> tuple[bytes, str]:
    """Corps multipart construit à la main : la signature doit porter sur ces octets exacts."""
    boundary = uuid.uuid4().hex
    parts: list[bytes] = []
    if message is not None:
        raw = message if isinstance(message, str) else json.dumps(message)
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="message"\r\n\r\n'.encode()
            + raw.encode()
            + b"\r\n"
        )
    if upload is not None:
        parts.append(
            (
                f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
                f'filename="{upload.filename}"\r\nContent-Type: {upload.mime_type}\r\n\r\n'
            ).encode()
            + upload.content
            + b"\r\n"
        )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def post(
    client: TestClient, body: bytes, content_type: str, signature: str | None
) -> tuple[int, str]:
    headers = {"Content-Type": content_type}
    if signature:
        headers["X-Signature-256"] = signature
    response = client.post("/", content=body, headers=headers)
    return response.status_code, response.text


def signed_post(
    client: TestClient, message: dict | str | None, upload: Upload | None = None
) -> int:
    return signed_response(client, message, upload).status_code


def signed_response(
    client: TestClient, message: dict | str | None, upload: Upload | None = None
) -> Response:
    body, content_type = multipart_body(message, upload)
    signature = f"sha256={sign(body, SHARED_SECRET)}"
    return client.post(
        "/", content=body, headers={"Content-Type": content_type, "X-Signature-256": signature}
    )


class FakeArchive:
    """Archive en mémoire : même chemin que Cloud Storage, idempotente."""

    def __init__(self, *, fails: bool = False) -> None:
        self.objects: dict[str, bytes] = {}
        self._fails = fails

    def store(self, message: ClaimMessage) -> ArchivedMedia:
        if self._fails:
            raise ArchiveError("Écriture Cloud Storage échouée") from TimeoutError("délai")
        assert message.attachment is not None
        name = object_name(message)
        self.objects.setdefault(name, message.attachment.content)
        return ArchivedMedia(
            gcs_uri=f"gs://{BUCKET}/{name}",
            mime_type=message.attachment.mime_type,
            size_bytes=len(message.attachment.content),
        )


class FakePublisher:
    def __init__(self, *, fails: bool = False) -> None:
        self.published: list[tuple[ClaimMessage, ArchivedMedia | None]] = []
        self._fails = fails

    def publish(self, message: ClaimMessage, media: ArchivedMedia | None) -> None:
        if self._fails:
            raise PublishError("Publication Pub/Sub échouée") from TimeoutError("délai")
        self.published.append((message, media))


@pytest.fixture
def settings() -> Settings:
    return Settings(
        pubsub_topic="projects/demo/topics/chat-inbound",
        media_bucket=BUCKET,
        shared_secret=SHARED_SECRET,
    )


@pytest.fixture
def archive() -> FakeArchive:
    return FakeArchive()


@pytest.fixture
def publisher() -> FakePublisher:
    return FakePublisher()


@pytest.fixture
def handler(settings, archive, publisher) -> WebhookHandler:
    return WebhookHandler(settings, archive, publisher)


@pytest.fixture
def client(handler) -> TestClient:
    return TestClient(create_app(handler))


def client_with(settings, archive, publisher) -> TestClient:
    return TestClient(create_app(WebhookHandler(settings, archive, publisher)))
