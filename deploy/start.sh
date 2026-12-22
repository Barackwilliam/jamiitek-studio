#!/bin/sh
# Start the studio in one container (DEC-025): apply migrations, run the
# background worker next to the web server, then serve the site.
set -e

python manage.py migrate --noinput

if [ "${RUN_WORKER_IN_WEB:-true}" = "true" ]; then
    # Restart the worker if it ever exits, so queued jobs keep moving.
    (
        while true; do
            python manage.py run_worker || true
            echo "Worker stopped; restarting in 5 seconds."
            sleep 5
        done
    ) &
fi

# One process with a few threads keeps memory within a 512 MB free instance.
exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT:-10000}" \
    --workers "${WEB_CONCURRENCY:-1}" \
    --threads "${GUNICORN_THREADS:-4}" \
    --timeout "${GUNICORN_TIMEOUT:-60}" \
    --access-logfile - \
    --forwarded-allow-ips "*" \
    --access-logformat '%(t)s "%(r)s" %(s)s %(b)s %(L)ss'
