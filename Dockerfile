FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_VIRTUALENVS_CREATE=false

WORKDIR /service

COPY pyproject.toml ./
RUN --mount=type=secret,id=build_ca_certificate,required=false \
    set -eu; \
    if grep -q "BEGIN CERTIFICATE" /run/secrets/build_ca_certificate 2>/dev/null; then \
        cp /run/secrets/build_ca_certificate /usr/local/share/ca-certificates/build-extra-ca.crt; \
        update-ca-certificates; \
    fi; \
    export REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt; \
    export SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt; \
    pip install --no-cache-dir poetry==1.8.4; \
    poetry install --no-root --only main; \
    if [ -f /usr/local/share/ca-certificates/build-extra-ca.crt ]; then \
        rm /usr/local/share/ca-certificates/build-extra-ca.crt; \
        update-ca-certificates; \
    fi

COPY backend ./backend
COPY telegram_bot ./telegram_bot
COPY notification_service ./notification_service
COPY backend/alembic ./alembic
COPY alembic.ini ./
COPY docker/run-with-host-ca.sh /usr/local/bin/run-with-host-ca
RUN chmod 755 /usr/local/bin/run-with-host-ca
