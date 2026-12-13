import json

import pytest

from chat_webhook.claim_message import (
    MAX_FILE_BYTES,
    Attachment,
    InvalidClaimMessageError,
    parse_claim_message,
)
from conftest import claim

PHOTO = Attachment(b"jpeg", "image/jpeg", "photo.jpg")


def parse(content, attachment=None):
    return parse_claim_message(json.dumps(content), attachment)


def test_text_message_is_read():
    message = parse(claim())

    assert (message.id, message.order_id, message.type) == ("m-1", "BA-2026-000301", "text")
    assert message.attachment is None


def test_photo_with_caption_is_read():
    message = parse(claim("image", text="colis abîmé"), PHOTO)

    assert message.attachment == PHOTO
    assert message.content["text"] == "colis abîmé"


@pytest.mark.parametrize("order_id", [None, "", "2026-000301", "BA-2026-301", "../BA-2026-000301"])
def test_missing_or_malformed_order_is_refused(order_id):
    with pytest.raises(InvalidClaimMessageError, match="commande"):
        parse(claim(order_id=order_id))


@pytest.mark.parametrize("message_id", [None, "", "a/b", "x" * 65])
def test_unsafe_message_id_is_refused(message_id):
    with pytest.raises(InvalidClaimMessageError, match="Identifiant"):
        parse(claim(id=message_id))


def test_too_heavy_file_is_refused():
    video = Attachment(b"x" * (MAX_FILE_BYTES + 1), "video/mp4", "clip.mp4")

    with pytest.raises(InvalidClaimMessageError, match="trop lourd"):
        parse(claim("video"), video)


def test_media_without_file_is_refused():
    with pytest.raises(InvalidClaimMessageError, match="fichier"):
        parse(claim("audio", voice=True))


def test_file_must_match_the_message_type():
    with pytest.raises(InvalidClaimMessageError, match="incohérent"):
        parse(claim("video"), PHOTO)


def test_any_file_is_a_valid_document():
    pdf = Attachment(b"%PDF", "application/pdf", "facture.pdf")

    assert parse(claim("document"), pdf).type == "document"


@pytest.mark.parametrize(
    ("content", "attachment"),
    [
        (claim(text=""), None),
        (claim(), PHOTO),
        (claim("sticker"), PHOTO),
        (claim(sent_at="hier"), None),
    ],
)
def test_inconsistent_message_is_refused(content, attachment):
    with pytest.raises(InvalidClaimMessageError):
        parse(content, attachment)


@pytest.mark.parametrize("raw", [None, "", "pas du json", "[1, 2]"])
def test_unreadable_message_field_is_refused(raw):
    with pytest.raises(InvalidClaimMessageError):
        parse_claim_message(raw, None)
