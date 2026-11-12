FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_VIRTUALENVS_CREATE=false

WORKDIR /service

RUN pip install --no-cache-dir poetry==1.8.4

COPY pyproject.toml ./
RUN poetry install --no-root --only main

COPY backend ./backend
COPY telegram_bot ./telegram_bot
COPY notification_service ./notification_service
COPY backend/alembic ./alembic
COPY alembic.ini ./
