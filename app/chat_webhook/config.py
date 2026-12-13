from collections.abc import Mapping
from dataclasses import dataclass

PUBSUB_TOPIC = "PUBSUB_TOPIC"
MEDIA_BUCKET = "MEDIA_BUCKET"
CHAT_SHARED_SECRET = "CHAT_SHARED_SECRET"


class MissingSettingError(RuntimeError):
    """Une variable d'environnement obligatoire est absente ou vide."""


@dataclass(frozen=True)
class Settings:
    pubsub_topic: str
    """Chemin complet du topic : projects/<projet>/topics/<topic>."""
    media_bucket: str
    shared_secret: str

    @classmethod
    def from_env(cls, environ: Mapping[str, str]) -> "Settings":
        return cls(
            pubsub_topic=_required(environ, PUBSUB_TOPIC),
            media_bucket=_required(environ, MEDIA_BUCKET),
            shared_secret=_required(environ, CHAT_SHARED_SECRET),
        )

    def __repr__(self) -> str:
        # Le secret ne doit jamais apparaître dans un journal ou une trace.
        return (
            f"Settings(pubsub_topic={self.pubsub_topic!r}, "
            f"media_bucket={self.media_bucket!r}, shared_secret=***)"
        )


def _required(environ: Mapping[str, str], name: str) -> str:
    value = environ.get(name, "").strip()
    if not value:
        raise MissingSettingError(f"Variable d'environnement obligatoire absente : {name}")
    return value
