import logging
from datetime import timedelta

from django.conf import settings
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .models import WorkerHeartbeat

logger = logging.getLogger(__name__)

WORKER_STALE_AFTER = timedelta(minutes=2)


def home_context(**extra):
    """What the home page shows about the free scan; no database queries,
    so the page stays fast for visitors."""
    from .landing import landing_context
    return {
        **landing_context(),
        "guest_pages": settings.GUEST_SCAN_MAX_PAGES,
        "guest_findings": settings.GUEST_SCAN_FINDINGS_SHOWN,
        "guest_per_day": settings.GUEST_SCANS_PER_IP_PER_DAY,
        **extra,
    }


@require_safe
def home(request):
    if request.user.is_authenticated:
        # Signed in: the studio opens on one dashboard with everything (DEC-039).
        from apps.creative_assets.dashboard import dashboard
        return dashboard(request)
    return render(request, "core/home.html", home_context())


def _database_is_available():
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        logger.exception("Health check: database unavailable")
        return False
    return True


def _worker_status():
    """"ok", "stale" (not seen recently) or "not_seen" (never started)."""
    heartbeat = WorkerHeartbeat.objects.filter(name="default").first()
    if heartbeat is None:
        return "not_seen"
    return "ok" if timezone.now() - heartbeat.last_seen <= WORKER_STALE_AFTER else "stale"


@require_safe
@never_cache
def health(request):
    """Report whether the application and its database can serve requests.

    The web application is healthy when the database works; the worker's
    state is reported separately so a stopped worker is visible without
    marking the website itself as down. No error details, versions or
    configuration are included, because this endpoint is public.
    """
    database_ok = _database_is_available()
    checks = {"database": "ok" if database_ok else "error"}
    if database_ok:
        try:
            checks["worker"] = _worker_status()
        except DatabaseError:
            checks["worker"] = "unknown"
    return JsonResponse(
        {"status": "ok" if database_ok else "error", "checks": checks},
        status=200 if database_ok else 503,
    )
