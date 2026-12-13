import pytest

from chat_webhook.config import MissingSettingError, Settings

COMPLETE_ENV = {
    "PUBSUB_TOPIC": "projects/demo/topics/chat-inbound",
    "MEDIA_BUCKET": "demo-chat-media",
    "CHAT_SHARED_SECRET": "shared-secret",
}


def test_settings_are_read_from_environment():
    assert Settings.from_env(COMPLETE_ENV) == Settings(
        pubsub_topic="projects/demo/topics/chat-inbound",
        media_bucket="demo-chat-media",
        shared_secret="shared-secret",
    )


@pytest.mark.parametrize("missing", sorted(COMPLETE_ENV))
def test_missing_variable_is_reported_by_name(missing):
    env = {name: value for name, value in COMPLETE_ENV.items() if name != missing}

    with pytest.raises(MissingSettingError, match=missing):
        Settings.from_env(env)


def test_blank_variable_counts_as_missing():
    with pytest.raises(MissingSettingError, match="CHAT_SHARED_SECRET"):
        Settings.from_env({**COMPLETE_ENV, "CHAT_SHARED_SECRET": "  "})


def test_secret_is_hidden_from_repr():
    assert "shared-secret" not in repr(Settings.from_env(COMPLETE_ENV))
