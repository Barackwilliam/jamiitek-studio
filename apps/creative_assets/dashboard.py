"""The studio dashboard (DEC-039): one big page, like Canva, where a signed-in person sees everything they can make,
their businesses, their recent designs and their photos, and starts any of them in one tap."""

import re

from django import forms
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import urlencode
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_http_methods

from apps.projects.models import Project

from .importing import candidate_images
from .models import ImageImportJob, Poster

TEMPLATE_ID = re.compile(r"^[a-z][a-z0-9-]{0,30}$")
EVENT_TYPES = ("wedding", "sendoff", "kitchen", "pledge", "birthday", "graduation", "other")

# Every tile on the dashboard: (group, kind, format, event type, title, size line, picture style).
PRODUCTS = [
    ("social", "poster", "feed", "", _("Social media post"), _("Instagram and Facebook · 4:5"), "feed"),
    ("social", "poster", "square", "", _("Square post"), _("1080 × 1080"), "square"),
    ("social", "poster", "portrait", "", _("WhatsApp Status"), _("Status and Stories · 9:16"), "story"),
    ("social", "poster", "landscape", "", _("Wide banner"), _("Facebook cover, YouTube · 16:9"), "wide"),
    ("print", "flyer", "a5", "", _("Flyer A5"), _("148 × 210 mm · print PDF"), "flyer"),
    ("print", "flyer", "a4", "", _("Flyer A4"), _("210 × 297 mm · print PDF"), "flyer2"),
    ("business", "card", "card", "", _("Business card"), _("85 × 55 mm · front and back"), "card"),
    ("business", "profile", "a4", "", _("Business profile"), _("Company profile · A4 pages"), "profile"),
    ("events", "event", "invite", "wedding", _("Wedding invitation"), _("Kadi ya harusi · 5 × 7 in"), "wedding"),
    ("events", "event", "invite", "sendoff", _("Send-off card"), _("Kadi ya send-off · 5 × 7 in"), "sendoff"),
    ("events", "event", "invite", "kitchen", _("Kitchen party"), _("Invitation · 5 × 7 in"), "kitchen"),
    ("events", "event", "invite", "pledge", _("Pledge card"), _("Kadi ya mchango · 5 × 7 in"), "pledge"),
    ("events", "event", "invite", "birthday", _("Birthday card"), _("Siku ya kuzaliwa · 5 × 7 in"), "birthday"),
    ("events", "event", "invite", "graduation", _("Graduation card"), _("Mahafali · 5 × 7 in"), "graduation"),
    ("events", "event", "portrait", "wedding", _("Event card for WhatsApp"), _("Status 9:16 · to share"), "eventstory"),
]
# The template gallery: (kind, format, event, template id, label). Pictures: static/img/templates/<kind>-<id>.webp.
GALLERY = [
    ("poster", "feed", "", "spotlight", _("Spotlight")), ("poster", "square", "", "split", _("Split")),
    ("poster", "portrait", "", "story", _("Story")), ("poster", "square", "", "bold", _("Bold offer")),
    ("poster", "feed", "", "minimal", _("Minimal")),
    ("flyer", "a5", "", "offer", _("Offer flyer")), ("flyer", "a5", "", "prices", _("Price list")),
    ("flyer", "a5", "", "promo", _("Bold promo")), ("flyer", "a5", "", "clean", _("Clean flyer")),
    ("flyer", "a5", "", "gradient", _("Gradient flyer")),
    ("card", "card", "", "navy", _("Navy card")), ("card", "card", "", "gold", _("Gold edge card")),
    ("card", "card", "", "photo", _("Photo card")), ("card", "card", "", "minimal", _("Minimal card")),
    ("card", "card", "", "bold", _("Bold card")),
    ("profile", "a4", "", "corporate", _("Corporate profile")), ("profile", "a4", "", "modern", _("Modern profile")),
    ("profile", "a4", "", "classic", _("Classic profile")),
    ("event", "invite", "wedding", "classic", _("Classic gold")), ("event", "invite", "wedding", "royal", _("Royal")),
    ("event", "invite", "wedding", "photo", _("Photo invitation")), ("event", "invite", "wedding", "modern", _("Modern")),
    ("event", "invite", "wedding", "floral", _("Soft floral")), ("event", "invite", "pledge", "emerald", _("Emerald")),
]
SEARCH_WORDS = {"poster": "poster post status instagram facebook tangazo", "flyer": "flyer tangazo bei price print",
                "card": "business card kadi ya biashara qr", "profile": "business profile company wasifu kampuni",
                "event": "event card kadi harusi wedding sherehe send-off mchango pledge invitation mwaliko"}
GALLERY_GROUPS = [("all", _("All")), ("poster", _("Posters")), ("flyer", _("Flyers")), ("card", _("Business cards")),
                  ("profile", _("Business profile")), ("event", _("Celebrations"))]
GROUPS = [("all", _("All")), ("social", _("Social media")), ("print", _("Flyers")), ("business", _("Business")),
          ("events", _("Celebrations"))]


def _start_url(kind, fmt, event="", business=None, template=""):
    params = {"kind": kind, "format": fmt}
    if event:
        params["event"] = event
    if template:
        params["template"] = template
    if business:
        params["business"] = business
    return f"{reverse('core:studio_start')}?{urlencode(params)}"


def design_url(project, kind, fmt, event="", template=""):
    params = {"kind": kind, "format": fmt}
    if event in EVENT_TYPES:
        params["event"] = event
    if template and TEMPLATE_ID.match(template):
        params["template"] = template
    return f"{reverse('creative_assets:design_new', args=[project.pk])}?{urlencode(params)}"


def dashboard(request):
    """Shown at the studio's home address to anyone signed in."""
    projects = list(request.user.projects.all())
    current = None
    wanted = request.GET.get("business", "")
    if wanted.isdigit():
        current = next((p for p in projects if p.pk == int(wanted)), None)
    if current is None and projects:
        current = projects[0]
    designs = list(Poster.objects.filter(project__owner=request.user).select_related("project")
                   .order_by("-updated_at")[:24])
    photos, website_photos, importing, analysis = [], 0, False, None
    if current:
        photos = list(current.assets.filter(rights_confirmed=True).order_by("kind", "-created_at")[:12])
        importing = current.image_imports.filter(status__in=ImageImportJob.ACTIVE_STATUSES).exists()
        if current.website_url:
            analysis = current.analyses.first()
            if not photos and not importing:
                have = set(current.assets.values_list("source_url", flat=True))
                website_photos = len([c for c in candidate_images(current) if c["url"] not in have])
    tiles = [{"group": g, "kind": k, "format": f, "event": e, "title": t, "size": s, "art": a,
              "url": _start_url(k, f, e, current.pk if current else None)} for g, k, f, e, t, s, a in PRODUCTS]
    gallery = [{"kind": k, "label": label, "image": f"img/templates/{k}-{t}.webp", "search": f"{label} {SEARCH_WORDS[k]}".lower(),
                "url": _start_url(k, f, e, current.pk if current else None, t)} for k, f, e, t, label in GALLERY]
    counts = {p.pk: 0 for p in projects}
    for d in Poster.objects.filter(project__owner=request.user).values_list("project_id", flat=True):
        counts[d] = counts.get(d, 0) + 1
    for p in projects:
        p.design_count = counts.get(p.pk, 0)
    return render(request, "creative_assets/dashboard.html", {
        "projects": projects, "current": current, "designs": designs, "tiles": tiles, "groups": GROUPS,
        "photos": photos, "website_photos": website_photos, "importing": importing, "analysis": analysis,
        "kinds": Poster.Kind.choices, "gallery": gallery, "gallery_groups": GALLERY_GROUPS,
    })


class QuickBusinessForm(forms.Form):
    business_name = forms.CharField(label=_("Business or event name"), max_length=200)
    business_details = forms.CharField(
        label=_("A few words: what you do, phone number, where you are (optional)"), required=False,
        max_length=2000, widget=forms.Textarea(attrs={"rows": 3}))


@login_required
@require_http_methods(["GET", "POST"])
def dashboard_start(request):
    """A dashboard tile: open the studio for the chosen business, or ask who the design is for first."""
    kind = request.GET.get("kind") or request.POST.get("kind") or "poster"
    if kind not in Poster.KIND_FORMATS:
        kind = "poster"
    fmt = request.GET.get("format") or request.POST.get("format") or ""
    if fmt not in Poster.KIND_FORMATS[kind]:
        fmt = Poster.KIND_FORMATS[kind][0]
    event = request.GET.get("event") or request.POST.get("event") or ""
    template = request.GET.get("template") or request.POST.get("template") or ""
    business = request.GET.get("business") or request.POST.get("business") or ""
    if business.isdigit():
        project = get_object_or_404(Project, pk=int(business), owner=request.user)
        return redirect(design_url(project, kind, fmt, event, template))
    form = QuickBusinessForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        name = form.cleaned_data["business_name"].strip()
        project = Project.objects.create(owner=request.user, name=name[:120], business_name=name,
                                         business_details=form.cleaned_data["business_details"].strip())
        return redirect(design_url(project, kind, fmt, event, template))
    return render(request, "creative_assets/dashboard_start.html", {
        "form": form, "kind": kind, "format": fmt, "event": event, "template": template,
        "projects": request.user.projects.all(),
        "title": next((t for _g, k, f, e, t, _s, _a in PRODUCTS if k == kind and f == fmt and e == event),
                      dict(Poster.Kind.choices).get(kind)),
    })
