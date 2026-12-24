"""Free guest scans: about a third of the studio without an account (DEC-027).

A visitor can scan one website without signing up. The scan is a normal
WebsiteAnalysis with no project, limited to GUEST_SCAN_MAX_PAGES pages. The
visitor's browser keeps a random token in a signed cookie; only its SHA-256
is stored, so the scan can be shown to that browser and nobody else.

The guest sees the overall score, the category scores and the most important
problems. The full check list, the written AI report, the business profile
and content creation need an account. When the visitor signs up or logs in,
their guest scans move into new projects of their own, and a full analysis
starts so the complete report is written for them.
"""

import hashlib
import logging
import secrets
from datetime import timedelta
from urllib.parse import urlsplit

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.core import ratelimit

from .jobs import AnalysisAlreadyRunning, request_analysis
from .models import WebsiteAnalysis

logger = logging.getLogger(__name__)

COOKIE_NAME = "studio_guest"
COOKIE_SALT = "studio.guest-scan"
DAY = timedelta(days=1)
STATUS_ORDER = {"problem": 0, "warning": 1}


class GuestScanLimited(Exception):
    """Raised when a visitor, or all guests together, used today's free scans."""


def new_token():
    return secrets.token_urlsafe(32)


def hash_token(token):
    return hashlib.sha256(f"{COOKIE_SALT}|{token}".encode()).hexdigest()


def read_token(request):
    """The guest token from the signed cookie, or None."""
    try:
        return request.get_signed_cookie(
            COOKIE_NAME, default=None, salt=COOKIE_SALT,
            max_age=settings.GUEST_SCAN_KEEP_DAYS * 86400,
        )
    except Exception:  # A tampered or unreadable cookie counts as none.
        return None


def set_token_cookie(response, token):
    response.set_signed_cookie(
        COOKIE_NAME, token, salt=COOKIE_SALT,
        max_age=settings.GUEST_SCAN_KEEP_DAYS * 86400,
        secure=not settings.DEBUG, httponly=True, samesite="Lax",
    )


def start_guest_scan(url, ip, token):
    """Queue a short scan of an already validated URL for a guest."""
    if ratelimit.is_limited("guest-scan-ip", ip, settings.GUEST_SCANS_PER_IP_PER_DAY, DAY):
        raise GuestScanLimited("ip")
    if ratelimit.is_limited("guest-scan-all", "all", settings.GUEST_SCANS_PER_DAY, DAY):
        raise GuestScanLimited("all")
    ratelimit.record("guest-scan-ip", ip)
    ratelimit.record("guest-scan-all", "all")
    return WebsiteAnalysis.objects.create(
        project=None,
        start_url=url,
        max_pages=settings.GUEST_SCAN_MAX_PAGES,
        guest_token_hash=hash_token(token),
    )


def guest_scan_for(request, pk):
    """The guest scan with this id if it belongs to this browser, else None."""
    token = read_token(request)
    if not token:
        return None
    return WebsiteAnalysis.objects.filter(
        pk=pk, project__isnull=True, guest_token_hash=hash_token(token)
    ).first()


def preview(audit, shown=None):
    """What a guest may see of an audit: the scores and the top problems.

    Returns the shown findings, how many findings stay locked, and how many
    checks the full audit holds.
    """
    shown = settings.GUEST_SCAN_FINDINGS_SHOWN if shown is None else shown
    checks = (audit or {}).get("checks", [])
    findings = sorted(
        (c for c in checks if c["status"] in STATUS_ORDER),
        key=lambda c: (STATUS_ORDER[c["status"]], c["ref"]),
    )
    return {
        "findings": findings[:shown],
        "locked_findings": max(len(findings) - shown, 0),
        "passed": sum(c["status"] == "good" for c in checks),
        "total_checks": len(checks),
    }


def project_name_for(url):
    host = (urlsplit(url).hostname or url).lower()
    return host[4:] if host.startswith("www.") else host


def claim_guest_scans(user, token):
    """Move this browser's guest scans into projects owned by `user`.

    Each scan becomes a project of its own, and a full analysis is queued for
    every scan that has finished, so the account gets the complete report.
    Returns the analyses to show next (the full one where it was queued).
    """
    from apps.projects.models import Project

    if not token:
        return []
    results = []
    scans = WebsiteAnalysis.objects.filter(
        project__isnull=True, guest_token_hash=hash_token(token)
    ).order_by("created_at")
    for scan in scans:
        with transaction.atomic():
            project = Project.objects.create(
                owner=user, name=project_name_for(scan.start_url)[:120],
                website_url=scan.start_url,
            )
            claimed = WebsiteAnalysis.objects.filter(
                pk=scan.pk, project__isnull=True
            ).update(project=project, guest_token_hash="")
            if not claimed:
                # Claimed at the same moment by another request.
                project.delete()
                continue
        scan.refresh_from_db()
        shown = scan
        if not scan.is_active:
            try:
                shown = request_analysis(project)
            except AnalysisAlreadyRunning as exc:
                shown = exc.analysis or scan
        results.append(shown)
    return results


def delete_old_guest_scans(now=None):
    """Delete unclaimed guest scans older than GUEST_SCAN_KEEP_DAYS."""
    cutoff = (now or timezone.now()) - timedelta(days=settings.GUEST_SCAN_KEEP_DAYS)
    deleted = WebsiteAnalysis.objects.filter(
        project__isnull=True, created_at__lt=cutoff
    ).exclude(status__in=WebsiteAnalysis.ACTIVE_STATUSES).delete()[0]
    if deleted:
        logger.info("Deleted %s old guest scan rows", deleted)
    return deleted
