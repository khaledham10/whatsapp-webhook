"""Chemin des objets et `GcsMediaArchive` avec un client Cloud Storage simulé."""

import pytest
from google.api_core.exceptions import Forbidden, PreconditionFailed

from chat_webhook.claim_message import Attachment, ClaimMessage
from chat_webhook.media_archive import ArchiveError, GcsMediaArchive, object_name
from conftest import claim


def media(message_type: str, mime_type: str, filename: str) -> ClaimMessage:
    return ClaimMessage(claim(message_type), Attachment(b"bytes", mime_type, filename))


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (media("image", "image/jpeg", "photo.JPEG"), "BA-2026-000301/m-1.jpeg"),
        (media("image", "image/png", "sans-extension"), "BA-2026-000301/m-1.png"),
        (media("video", "video/mp4", "clip.mp4"), "BA-2026-000301/m-1.mp4"),
        (media("audio", "audio/webm;codecs=opus", "vocal.webm"), "BA-2026-000301/m-1.webm"),
        (media("document", "application/x-inconnu", "notes.md"), "BA-2026-000301/m-1.md"),
        (media("document", "application/x-inconnu", "sans-extension"), "BA-2026-000301/m-1.bin"),
    ],
)
def test_object_is_named_by_order_and_message(message, expected):
    assert object_name(message) == expected


class FakeBlob:
    def __init__(self, name: str, error: Exception | None) -> None:
        self.name = name
        self.metadata: dict[str, str] | None = None
        self.uploads: list[dict] = []
        self._error = error

    def upload_from_string(self, data: bytes, **options) -> None:
        self.uploads.append({"data": data, **options})
        if self._error:
            raise self._error


class FakeBucket:
    def __init__(self, error: Exception | None = None) -> None:
        self.name = "demo-chat-media"
        self.blobs: list[FakeBlob] = []
        self._error = error

    def blob(self, name: str) -> FakeBlob:
        self.blobs.append(FakeBlob(name, self._error))
        return self.blobs[-1]


class FakeClient:
    def __init__(self, bucket: FakeBucket) -> None:
        self._bucket = bucket

    def bucket(self, name: str) -> FakeBucket:
        return self._bucket


PHOTO = media("image", "image/jpeg", "photo.jpg")


def test_media_is_written_only_if_absent():
    bucket = FakeBucket()

    archived = GcsMediaArchive(FakeClient(bucket), "demo-chat-media").store(PHOTO)

    [blob] = bucket.blobs
    assert blob.uploads[0]["if_generation_match"] == 0
    assert blob.uploads[0]["content_type"] == "image/jpeg"
    assert set(blob.metadata) == {"sha256"}
    assert archived.gcs_uri == "gs://demo-chat-media/BA-2026-000301/m-1.jpg"
    assert archived.size_bytes == len(b"bytes")


def test_resent_media_already_stored_is_a_success():
    bucket = FakeBucket(PreconditionFailed("objet déjà présent"))

    archived = GcsMediaArchive(FakeClient(bucket), "demo-chat-media").store(PHOTO)

    assert archived.gcs_uri.endswith("BA-2026-000301/m-1.jpg")


def test_storage_failure_is_reported():
    archive = GcsMediaArchive(FakeClient(FakeBucket(Forbidden("refusé"))), "demo-chat-media")

    with pytest.raises(ArchiveError):
        archive.store(PHOTO)
