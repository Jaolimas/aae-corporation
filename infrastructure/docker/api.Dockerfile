FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates gnupg libgomp1 \
 && install -d /usr/share/postgresql-common/pgdg \
 && curl -fsSo /usr/share/postgresql-common/pgdg/apt.asc https://www.postgresql.org/media/keys/ACCC4CF8.asc \
 && echo "deb [signed-by=/usr/share/postgresql-common/pgdg/apt.asc] https://apt.postgresql.org/pub/repos/apt bookworm-pgdg main" > /etc/apt/sources.list.d/pgdg.list \
 && apt-get update && apt-get install -y --no-install-recommends postgresql-client-17 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml ./
COPY backend ./backend
COPY infrastructure/docker/requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock && pip install --no-cache-dir --no-deps -e .
COPY agents ./agents
COPY skills ./skills
COPY orchestration ./orchestration
RUN useradd --create-home --uid 10001 aae && mkdir -p /data/storage /data/backups && chown -R aae /data /app
USER aae
ENV STORAGE_ROOT=/data/storage BACKUP_DIR=/data/backups AAE_ENV=production AAE_EMBEDDED_WORKER=false PYTHONUNBUFFERED=1
CMD ["aae", "serve", "--host", "0.0.0.0", "--trusted-proxy", "*"]
