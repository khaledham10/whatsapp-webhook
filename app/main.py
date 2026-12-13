"""Application ASGI du webhook, servie par hypercorn en HTTP/2 non chiffré (h2c) sur Cloud Run."""

import functools
import os
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from google.cloud import pubsub_v1, storage
from starlette.datastructures import UploadFile

from chat_webhook.claim_message import Attachment
from chat_webhook.config import Settings
from chat_webhook.handler import Reception, WebhookHandler
from chat_webhook.media_archive import GcsMediaArchive
from chat_webhook.publisher import PubSubPublisher

SIGNATURE_HEADER = "X-Signature-256"
MESSAGE_FIELD = "message"
FILE_FIELD = "file"
ALL_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]


@functools.cache
def default_handler() -> WebhookHandler:
    # Construit à la première requête puis réutilisé par l'instance : un client par service.
    settings = Settings.from_env(os.environ)
    archive = GcsMediaArchive(storage.Client(), settings.media_bucket)
    publisher = PubSubPublisher(pubsub_v1.PublisherClient(), settings.pubsub_topic)
    return WebhookHandler(settings, archive, publisher)


def create_app(handler: WebhookHandler | None = None) -> FastAPI:
    """Sans argument : configuration réelle (première requête). Les tests injectent le handler."""
    app = FastAPI(title="chat-webhook", docs_url=None, redoc_url=None, openapi_url=None)

    @app.api_route("/", methods=ALL_METHODS)
    async def webhook(request: Request) -> Response:
        if request.method != "POST":
            return _status(HTTPStatus.METHOD_NOT_ALLOWED)
        current = handler or default_handler()
        # Corps brut lu (et gardé en cache par Starlette) avant le formulaire :
        # la signature porte sur ces octets exacts.
        body = await request.body()
        if not current.is_authentic(body, request.headers.get(SIGNATURE_HEADER)):
            return _status(HTTPStatus.UNAUTHORIZED)
        form = await request.form()
        raw_message = form.get(MESSAGE_FIELD)
        attachment = await _attachment(form.get(FILE_FIELD))
        reception = await run_in_threadpool(
            current.receive, raw_message if isinstance(raw_message, str) else None, attachment
        )
        return _response(reception)

    return app


async def _attachment(upload: object) -> Attachment | None:
    if not isinstance(upload, UploadFile):
        return None
    return Attachment(
        content=await upload.read(),
        mime_type=upload.content_type or "application/octet-stream",
        filename=upload.filename or "",
    )


def _response(reception: Reception) -> Response:
    """Accepté : lien `gs://` du média écrit (null pour un texte). Sinon : statut en texte brut."""
    if reception.status is not HTTPStatus.OK:
        return _status(reception.status)
    gcs_uri = reception.media.gcs_uri if reception.media else None
    return JSONResponse({"gcs_uri": gcs_uri})


def _status(status: HTTPStatus) -> PlainTextResponse:
    return PlainTextResponse(status.phrase, status_code=status)


app = create_app()
