from chat_webhook.signature import is_valid_signature, sign

BODY = b"--boundary\r\ncontenu\r\n--boundary--\r\n"


def test_valid_signature_is_accepted():
    assert is_valid_signature(BODY, f"sha256={sign(BODY, 'secret')}", "secret")


def test_signature_with_another_secret_is_refused():
    assert not is_valid_signature(BODY, f"sha256={sign(BODY, 'other')}", "secret")


def test_signature_of_a_modified_body_is_refused():
    assert not is_valid_signature(BODY + b" ", f"sha256={sign(BODY, 'secret')}", "secret")


def test_missing_or_malformed_header_is_refused():
    assert not is_valid_signature(BODY, None, "secret")
    assert not is_valid_signature(BODY, sign(BODY, "secret"), "secret")
