"""Read-only admin data for JamiiTek's Manage dashboard.

JamiiTek's server calls GET /api/admin/summary/ with the header
``X-Admin-Key: <JAMIITEK_ADMIN_KEY>`` and shows the result inside Manage.
One request returns everything the Manage page needs, so a sleeping Render
service only has to wake once.

The key lives in the environment of both services and never reaches a browser.
When JAMIITEK_ADMIN_KEY is not set the endpoint answers 404, so a deploy
without the key exposes nothing. Nothing here writes to the database.
"""

import hmac
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Count, Max
from django.http import Http404, JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.creative_assets.models import Asset, Poster
from apps.marketing_content.models import ContentDraft, GenerationJob
from apps.media_production.models import VideoRender
from apps.projects.models import Project
from apps.website_analyzer.models import WebsiteAnalysis, WebsiteReport

from .views import _worker_status

RECENT = 25


def _authorised(request):
    expected = getattr(settings, "JAMIITEK_ADMIN_KEY", "")
    if not expected:
        raise Http404
    given = request.headers.get("X-Admin-Key", "")
    return bool(given) and hmac.compare_digest(given.encode(), expected.encode())


def _iso(value):
    return value.isoformat() if value else None


def _by(qs, field):
    return dict(qs.values_list(field).annotate(n=Count("id")))


def _analysis(a):
    # A free guest scan (DEC-027) has no project until the visitor signs up.
    project = a.project
    return {
        "id": a.pk,
        "guest": project is None,
        "project": project.name if project else "",
        "business_name": project.business_name if project else "",
        "owner": project.owner.get_username() if project else "",
        "url": a.start_url,
        "status": a.status,
        "pages": a.pages_succeeded,
        "score": _score(a),
        "report_status": a.report.status if hasattr(a, "report") else None,
        "created_at": _iso(a.created_at),
        "finished_at": _iso(a.finished_at),
    }


def _score(analysis):
    report = getattr(analysis, "report", None)
    if report is None:
        return None
    audit = report.audit or {}
    return audit.get("overall_score")


@require_GET
@never_cache
def admin_summary(request):
    if not _authorised(request):
        return JsonResponse({"error": "forbidden"}, status=403)

    now = timezone.now()
    week = now - timedelta(days=7)
    User = get_user_model()

    users = (
        User.objects.annotate(n_projects=Count("projects", distinct=True),
                              last_project=Max("projects__updated_at"))
        .order_by("-date_joined")[:RECENT]
    )
    analyses = (
        WebsiteAnalysis.objects.select_related("project", "project__owner", "report")
        .order_by("-created_at")[:RECENT]
    )

    try:
        worker = _worker_status()
    except Exception:  # pragma: no cover - reported, never raised
        worker = "unknown"

    return JsonResponse({
        "service": "studio",
        "generated_at": now.isoformat(),
        "worker": worker,
        "stats": {
            "users": User.objects.count(),
            "users_7d": User.objects.filter(date_joined__gte=week).count(),
            "active_users_7d": User.objects.filter(last_login__gte=week).count(),
            "projects": Project.objects.count(),
            "projects_7d": Project.objects.filter(created_at__gte=week).count(),
            "analyses": WebsiteAnalysis.objects.count(),
            "analyses_7d": WebsiteAnalysis.objects.filter(created_at__gte=week).count(),
            "analyses_by_status": _by(WebsiteAnalysis.objects, "status"),
            "guest_scans": WebsiteAnalysis.objects.filter(project__isnull=True).count(),
            "guest_scans_7d": WebsiteAnalysis.objects.filter(
                project__isnull=True, created_at__gte=week).count(),
            "reports": WebsiteReport.objects.count(),
            "reports_by_status": _by(WebsiteReport.objects, "status"),
            "ai_jobs_7d": GenerationJob.objects.filter(created_at__gte=week).count(),
            "ai_jobs_failed_7d": GenerationJob.objects.filter(
                created_at__gte=week, status=GenerationJob.Status.FAILED).count(),
            "drafts": ContentDraft.objects.count(),
            "assets": Asset.objects.count(),
            "posters": Poster.objects.count(),
            "videos": VideoRender.objects.count(),
            "videos_by_status": _by(VideoRender.objects, "status"),
        },
        "recent_users": [{
            "id": u.pk,
            "username": u.get_username(),
            "email": u.email,
            "is_staff": u.is_staff,
            "date_joined": _iso(u.date_joined),
            "last_login": _iso(u.last_login),
            "projects": u.n_projects,
            "last_project_at": _iso(u.last_project),
        } for u in users],
        "recent_analyses": [_analysis(a) for a in analyses],
    })
