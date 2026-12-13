# syntax=docker/dockerfile:1
# Image du webhook du chat, pour Cloud Run (HTTP/2 de bout en bout).
#   docker build --platform linux/amd64 -t chat-webhook .

FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS build

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

FROM python:3.12-slim-bookworm

RUN useradd --create-home --uid 1000 app
WORKDIR /srv
COPY --from=build /srv/.venv /srv/.venv
COPY app/ /srv/app/

ENV PATH="/srv/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/srv/app

USER app
EXPOSE 8080
CMD ["hypercorn", "--config", "/srv/app/hypercorn.toml", "main:app"]
