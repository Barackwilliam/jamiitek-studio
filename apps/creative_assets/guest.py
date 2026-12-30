"""Trying the studio without an account (DEC-047).

A visitor opens any template and edits it straight away. Nothing is stored on the server for them: the design
is kept in their own browser (IndexedDB, DEC-042), no picture is uploaded and no AI is used. After a few changes,
or when they save or download, a small window asks them to create a free account or log in. Once they are in,
the claim address below gives the design a business in their account and opens it again, exactly as they left it.
"""

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.http import urlencode
from django.utils.translation import gettext as _
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_safe

from apps.projects.models import Project

from .dashboard import design_url
from .design_views import LOCAL_ID, TEMPLATE_ID, _editor, kind_and_format


def _passed(request):
    """The kind, size, event and template asked for, with anything unknown dropped."""
    kind, fmt = kind_and_format(request.GET)
    event = request.GET.get("event", "")
    template = request.GET.get("template", "")
    return kind, fmt, event, template if TEMPLATE_ID.match(template) else ""


@require_safe
@ensure_csrf_cookie
def try_studio(request):
    kind, fmt, event, template = _passed(request)
    if request.user.is_authenticated:
        # People with an account use their own businesses, as before.
        params = {"kind": kind, "format": fmt, "event": event, "template": template}
        return redirect(f"{reverse('core:studio_start')}?{urlencode({k: v for k, v in params.items() if v})}")
    return _editor(request, None, None, None, kind, fmt, event, template, request.GET.get("local", ""))


@login_required
@require_safe
def claim(request):
    """Open the design a visitor made before they had an account, now inside a business of theirs.
    The design itself is on their device; the editor moves it to this business when it opens."""
    kind, fmt, event, template = _passed(request)
    local = request.GET.get("local", "")
    project = request.user.projects.order_by("-updated_at").first()
    if project is None:
        name = _("Your Business")
        project = Project.objects.create(owner=request.user, name=name, business_name="")
    target = design_url(project, kind, fmt, event, template)
    if LOCAL_ID.match(local):
        target += "&" + urlencode({"local": local, "claim": "1"})
    return redirect(target)
