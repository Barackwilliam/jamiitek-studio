# Container image for hosting the studio, for example on Render's free plan
# (DEC-025). One container runs the web server and the background worker.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# FFmpeg renders and checks videos (DEC-023).
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Static files are collected at build time. The key below exists only for this
# build step; the real DJANGO_SECRET_KEY comes from the host's environment.
ENV DJANGO_STATIC_MANIFEST=true
RUN DJANGO_DEBUG=False DJANGO_SECRET_KEY=build-only-not-secret \
    python manage.py collectstatic --noinput \
    && chmod +x deploy/start.sh \
    && useradd --create-home --uid 1000 studio \
    && mkdir -p /app/media /app/data \
    && chown -R studio:studio /app/media /app/data

USER studio

# Without DATABASE_URL and STORAGE_S3_BUCKET, data stays inside the container,
# and Render's free plan loses it on every restart or redeploy.
ENV PORT=10000 \
    DJANGO_SQLITE_PATH=/app/data/db.sqlite3 \
    DJANGO_MEDIA_ROOT=/app/media
EXPOSE 10000

CMD ["deploy/start.sh"]
