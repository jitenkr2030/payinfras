# PayInfras API image.
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production

WORKDIR /app

# System dependencies for psycopg / cryptography.
# psycopg[binary] ships its own libpq, so this line is only needed if you
# later switch to the non-binary psycopg build or add other native deps.
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements/base.txt /app/requirements/base.txt
RUN pip install --no-cache-dir -r /app/requirements/base.txt gunicorn

COPY . /app/

RUN python manage.py collectstatic --noinput || true

EXPOSE 8000

# Default to gunicorn; the dev override starts runserver.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "4", "config.wsgi:application"]
