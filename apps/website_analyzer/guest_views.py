"""The one-box scan on the home page, for guests and signed-in users."""

from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST, require_safe

from apps.core import ratelimit
from apps.core.views import home_context
from apps.projects.models import Project

from . import guest
from .audit import build_audit
from .jobs import AnalysisAlreadyRunning, request_analysis
from .models import WebsiteAnalysis
from .report import can_write_report
from .url_safety import UnsafeURLError, validate_public_url

MAX_URL_LENGTH = 2048


def _home_with_error(request, url, error, status=400):
    return render(request, "core/home.html", home_context(scan_error=error, scan_url=url), status=status)


@require_POST
def scan_start(request):
    raw = (request.POST.get("url") or "").strip()[:MAX_URL_LENGTH]
    if not raw:
        return _home_with_error(request, raw, _("Enter your website address, for example example.com."))
    try:
        url = validate_public_url(raw).url
    except UnsafeURLError as exc:
        return _home_with_error(request, raw, exc.message)

    if request.user.is_authenticated:
        project = Project.objects.filter(owner=request.user, website_url=url).first()
        if project is None:
            project = Project.objects.create(
                owner=request.user, name=guest.project_name_for(url)[:120], website_url=url
            )
        try:
            analysis = request_analysis(project)
        except AnalysisAlreadyRunning as exc:
            messages.info(request, _("An analysis of this website is already in progress."))
            return redirect(exc.analysis or project)
        messages.success(request, _("Website analysis started."))
        return redirect(analysis)

    token = guest.read_token(request) or guest.new_token()
    try:
        scan = guest.start_guest_scan(url, ratelimit.client_ip(request), token)
    except guest.GuestScanLimited as exc:
        error = (
            _("You have used today's free scans. Create a free account to keep going.")
            if str(exc) == "ip"
            else _("The free scans for today are used up. Create a free account to scan now.")
        )
        return _home_with_error(request, raw, error, status=429)
    response = redirect(scan)
    guest.set_token_cookie(response, token)
    return response


@require_safe
def scan_detail(request, pk):
    if request.user.is_authenticated:
        owned = WebsiteAnalysis.objects.filter(pk=pk, project__owner=request.user).first()
        if owned:
            # After sign-up the guest scan is in the user's project and a full
            # analysis has started; show the newest analysis of that project.
            latest = owned.project.analyses.first() or owned
            return redirect(latest)
    scan = guest.guest_scan_for(request, pk)
    if scan is None:
        raise Http404
    audit = build_audit(scan) if can_write_report(scan) else None
    context = {"scan": scan, "audit": audit}
    if audit:
        context.update(guest.preview(audit))
    return render(request, "website_analyzer/guest_scan.html", context)
