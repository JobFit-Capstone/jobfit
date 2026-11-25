FROM python:3.11-slim AS dependencies

ENV VIRTUAL_ENV=/opt/venv
ENV PATH="${VIRTUAL_ENV}/bin:${PATH}"

RUN python -m venv "${VIRTUAL_ENV}"
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --no-compile -r /tmp/requirements.txt


FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VIRTUAL_ENV=/opt/venv \
    XDG_CACHE_HOME=/tmp/cache
ENV PATH="${VIRTUAL_ENV}/bin:${PATH}"

WORKDIR /app

RUN groupadd --gid 10001 appuser \
    && useradd --create-home --uid 10001 --gid 10001 appuser
COPY --from=dependencies /opt/venv /opt/venv
# Explicit runtime allowlist: local env files, tests, and scripts cannot enter.
COPY --chown=10001:10001 main.py ./
COPY --chown=10001:10001 app ./app
COPY --chown=10001:10001 auth ./auth
COPY --chown=10001:10001 config ./config
COPY --chown=10001:10001 database ./database
COPY --chown=10001:10001 dtos ./dtos
COPY --chown=10001:10001 libraries ./libraries
COPY --chown=10001:10001 models ./models
COPY --chown=10001:10001 repositories ./repositories
COPY --chown=10001:10001 routers ./routers
COPY --chown=10001:10001 services ./services

USER 10001:10001

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
