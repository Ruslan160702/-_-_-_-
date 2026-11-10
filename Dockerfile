FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 POETRY_VIRTUALENVS_CREATE=false
WORKDIR /service
RUN pip install --no-cache-dir poetry==1.8.4
COPY pyproject.toml ./
RUN poetry install --no-root --only main
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./
