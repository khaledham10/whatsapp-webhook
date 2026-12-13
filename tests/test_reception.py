"""Scénarios de la spec `reception-reclamations`, de la requête HTTP à la publication."""

import json

import pytest

from chat_webhook.signature import sign
from conftest import (
    FakeArchive,
    FakePublisher,
    Upload,
    claim,
    client_with,
    multipart_body,
    post,
    signed_post,
    signed_response,
)

PHOTO = Upload(b"jpeg-bytes", "image/jpeg", "photo.jpg")


def test_text_is_published_without_media(client, publisher, archive):
    assert signed_post(client, claim()) == 200

    [(message, media)] = publisher.published
    assert (message.id, message.order_id, media) == ("m-1", "BA-2026-000301", None)
    assert archive.objects == {}


def test_photo_is_stored_under_its_order_then_published(client, publisher, archive):
    assert signed_post(client, claim("image", text="colis abîmé"), PHOTO) == 200

    assert archive.objects == {"BA-2026-000301/m-1.jpg": b"jpeg-bytes"}
    [(message, media)] = publisher.published
    assert media.gcs_uri == "gs://demo-chat-media/BA-2026-000301/m-1.jpg"
    assert message.content["text"] == "colis abîmé"


def test_accepted_photo_response_gives_its_link(client):
    response = signed_response(client, claim("image"), PHOTO)

    assert response.status_code == 200
    assert response.json() == {"gcs_uri": "gs://demo-chat-media/BA-2026-000301/m-1.jpg"}


def test_accepted_text_response_has_no_link(client):
    assert signed_response(client, claim()).json() == {"gcs_uri": None}


def test_resent_photo_gets_the_same_link(client):
    first = signed_response(client, claim("image"), PHOTO).json()

    assert signed_response(client, claim("image"), PHOTO).json() == first


def test_voice_note_is_published_with_its_link(client, publisher):
    voice = Upload(b"opus", "audio/webm;codecs=opus", "vocal.webm")

    signed_post(client, claim("audio", voice=True), voice)

    [(message, media)] = publisher.published
    assert media.gcs_uri.endswith("BA-2026-000301/m-1.webm")
    assert message.attachment.mime_type.startswith("audio/webm")


def test_resent_message_keeps_a_single_object(client, publisher, archive):
    signed_post(client, claim("image"), PHOTO)
    signed_post(client, claim("image"), PHOTO)

    assert list(archive.objects) == ["BA-2026-000301/m-1.jpg"]
    assert len(publisher.published) == 2


def test_video_then_image_give_two_objects_in_the_same_folder(client, archive):
    signed_post(client, claim("video", id="m-1"), Upload(b"mp4", "video/mp4", "c.mp4"))
    signed_post(client, claim("image", id="m-2"), PHOTO)

    assert sorted(archive.objects) == ["BA-2026-000301/m-1.mp4", "BA-2026-000301/m-2.jpg"]


@pytest.mark.parametrize("signature", [None, "sha256=deadbeef", "sha256="])
def test_invalid_signature_stores_and_publishes_nothing(client, publisher, archive, signature):
    body, content_type = multipart_body(claim("image"), PHOTO)

    status, _ = post(client, body, content_type, signature)

    assert status == 401
    assert (publisher.published, archive.objects) == ([], {})


def test_signature_of_a_modified_body_is_refused(client):
    body, content_type = multipart_body(claim(), None)
    signature = f"sha256={sign(body, 'test-shared-secret')}"

    assert (
        post(client, body.replace(b"Ma commande", b"Ta commande"), content_type, signature)[0]
        == 401
    )


@pytest.mark.parametrize("order_id", [None, "BA-26-1"])
def test_missing_order_is_a_bad_request(client, publisher, order_id):
    assert signed_post(client, claim(order_id=order_id)) == 400
    assert publisher.published == []


def test_missing_message_field_is_a_bad_request(client):
    assert signed_post(client, None, PHOTO) == 400


def test_storage_failure_is_a_server_error_and_nothing_is_published(settings):
    publisher = FakePublisher()
    client = client_with(settings, FakeArchive(fails=True), publisher)

    assert signed_post(client, claim("image"), PHOTO) == 500
    assert publisher.published == []


def test_publish_failure_is_a_server_error(settings):
    client = client_with(settings, FakeArchive(), FakePublisher(fails=True))

    assert signed_post(client, claim()) == 500


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_only_post_is_accepted(client, method):
    assert client.request(method, "/").status_code == 405


def test_logs_contain_no_message_content(client, capsys):
    signed_post(client, claim(text="mon adresse est secrète"))

    logged = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert logged[-1]["message"] == "message_published"
    assert "secrète" not in json.dumps(logged)
