import hashlib
import hmac

SIGNATURE_PREFIX = "sha256="


def is_valid_signature(body: bytes, signature_header: str | None, secret: str) -> bool:
    """Vérifie l'en-tête `X-Signature-256` : HMAC-SHA256 du corps brut avec le secret partagé.

    La signature est vérifiée sur les octets reçus, jamais sur un contenu relu puis réécrit.
    """
    if not signature_header or not signature_header.startswith(SIGNATURE_PREFIX):
        return False
    received_digest = signature_header.removeprefix(SIGNATURE_PREFIX)
    return hmac.compare_digest(received_digest, sign(body, secret))


def sign(body: bytes, secret: str) -> str:
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
