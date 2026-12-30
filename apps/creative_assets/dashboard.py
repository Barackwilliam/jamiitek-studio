"""The studio dashboard (DEC-039): one big page, like Canva, where a signed-in person sees everything they can make,
their businesses, their recent designs and their photos, and starts any of them in one tap."""

import re

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import urlencode
from django.utils.translation import gettext_lazy as _, ngettext
from django.views.decorators.http import require_http_methods, require_POST

from apps.projects.models import Project

from .design_views import FORMAT_LABELS
from .importing import candidate_images
from .models import ImageImportJob, Poster

TEMPLATE_ID = re.compile(r"^[a-z][a-z0-9-]{0,30}$")
EVENT_TYPES = ("wedding", "sendoff", "kitchen", "pledge", "birthday", "graduation", "savedate", "other")

# Every tile on the dashboard: (group, kind, format, event type, title, size line, preview picture).
PRODUCTS = [
    ("social", "poster", "feed", "", _("Instagram post"), _("Instagram and Facebook · 4:5"), "poster-promo-burst"),
    ("social", "poster", "square", "", _("Square post"), _("1080 × 1080"), "poster-quote-dark"),
    ("social", "poster", "portrait", "", _("WhatsApp Status"), _("Status and Stories · 9:16"), "poster-morning-sun"),
    ("social", "poster", "youtube", "", _("YouTube thumbnail"), _("1280 × 720"), "poster-yt-bold"),
    ("social", "poster", "landscape", "", _("Wide banner"), _("Facebook cover · 16:9"), "poster-yt-number"),
    ("social", "poster", "custom", "", _("Custom size"), _("Any width and height"), "poster-mindset"),
    ("print", "flyer", "a5", "", _("Flyer A5"), _("148 × 210 mm · print PDF"), "flyer-offer"),
    ("print", "flyer", "a4", "", _("Flyer A4"), _("210 × 297 mm · print PDF"), "flyer-school"),
    ("print", "flyer", "a5", "", _("Menu"), _("Restaurant menu · A5"), "flyer-menu-dark", "menu-dark"),
    ("business", "card", "card", "", _("Business card"), _("85 × 55 mm · front and back"), "card-navy"),
    ("business", "profile", "a4", "", _("Business profile"), _("Company profile · A4 pages"), "profile-corporate"),
    ("business", "certificate", "a4l", "", _("Certificate"), _("A4 landscape · print PDF"), "certificate-classic"),
    ("events", "event", "invite", "wedding", _("Wedding invitation"), _("Kadi ya harusi · 5 × 7 in"), "event-classic"),
    ("events", "event", "invite", "sendoff", _("Send-off card"), _("Kadi ya send-off · 5 × 7 in"), "event-royal"),
    ("events", "event", "invite", "kitchen", _("Kitchen party"), _("Invitation · 5 × 7 in"), "event-floral"),
    ("events", "event", "invite", "pledge", _("Pledge card"), _("Kadi ya mchango · 5 × 7 in"), "event-emerald"),
    ("events", "event", "invite", "birthday", _("Birthday card"), _("Siku ya kuzaliwa · 5 × 7 in"), "event-balloons"),
    ("events", "event", "invite", "graduation", _("Graduation card"), _("Mahafali · 5 × 7 in"), "event-modern"),
    ("events", "event", "invite", "savedate", _("Save the date"), _("Tunza tarehe · 5 × 7 in"), "event-arch"),
    ("events", "event", "portrait", "wedding", _("Event card for WhatsApp"), _("Status 9:16 · to share"), "event-photo"),
]
# The template gallery, in rows: (row key, title, [(kind, format, event, template id, label), ...]).
# Pictures: static/img/templates/<kind>-<id>.webp, made from the templates themselves (see the README there).
P, FL, EV, CE = "poster", "flyer", "event", "certificate"
GALLERY_ROWS = [
    ("offers", _("Offers and announcements"), [
        (P, "feed", "", "promo-burst", _("Special offer")), (P, "square", "", "promo-split", _("Discount")),
        (P, "portrait", "", "promo-arrival", _("New stock")), (P, "feed", "", "promo-price", _("Product price")),
        (P, "portrait", "", "promo-neon", _("Night out")), (P, "square", "", "launch", _("Launch")),
        (P, "feed", "", "hiring", _("We are hiring")), (P, "square", "", "notice", _("Notice")),
        (P, "feed", "", "spotlight", _("Spotlight")), (P, "square", "", "split", _("Split")),
        (P, "portrait", "", "story", _("Story")), (P, "square", "", "bold", _("Bold offer")), (P, "feed", "", "minimal", _("Minimal")),
    ]),
    ("greetings", _("Greetings and motivation"), [
        (P, "portrait", "", "morning-sun", _("Good morning")), (P, "square", "", "morning-coffee", _("Morning smile")),
        (P, "square", "", "thank-you", _("Thank you")), (P, "square", "", "quote-dark", _("Dark quote")),
        (P, "feed", "", "quote-paper", _("Paper quote")), (P, "portrait", "", "mindset", _("Believe, start")),
    ]),
    ("holidays", _("Holidays"), [
        (P, "feed", "", "christmas-red", _("Red Christmas")), (P, "portrait", "", "christmas-green", _("Green Christmas")),
        (P, "square", "", "newyear-gold", _("Gold New Year")), (P, "feed", "", "newyear-confetti", _("New Year confetti")),
        (P, "portrait", "", "eid", _("Eid Mubarak")), (P, "feed", "", "easter", _("Easter")), (P, "square", "", "uhuru", _("Independence Day")),
    ]),
    ("faith", _("Church and mosque"), [
        (P, "portrait", "", "prayer", _("Prayer meeting")), (P, "square", "", "verse", _("Verse of the day")),
        (P, "square", "", "jumaa", _("Jumaa Mubarak")), (FL, "a5", "", "church-event", _("Gospel crusade")),
        (FL, "a5", "", "church-service", _("Sunday service")), (FL, "a5", "", "mosque", _("Mosque talk")),
    ]),
    ("youtube", _("YouTube thumbnails"), [
        (P, "youtube", "", "yt-bold", _("How to")), (P, "youtube", "", "yt-face", _("Surprise")),
        (P, "youtube", "", "yt-number", _("Top 5")), (P, "youtube", "", "yt-vlog", _("Vlog")),
        (P, "youtube", "", "yt-tutorial", _("Lesson")), (P, "youtube", "", "yt-news", _("News")),
    ]),
    ("business", _("Business flyers"), [
        (FL, "a5", "", "menu-dark", _("Dark menu")), (FL, "a5", "", "menu-fresh", _("Fresh menu")),
        (FL, "a5", "", "salon", _("Salon")), (FL, "a5", "", "property", _("House for rent")), (FL, "a5", "", "party", _("Party")),
        (FL, "a5", "", "offer", _("Offer flyer")), (FL, "a5", "", "prices", _("Price list")), (FL, "a5", "", "promo", _("Bold promo")),
        (FL, "a5", "", "clean", _("Clean flyer")), (FL, "a5", "", "gradient", _("Gradient flyer")),
    ]),
    ("school", _("School, jobs and courses"), [
        (FL, "a5", "", "school", _("School admission")), (FL, "a5", "", "kids", _("Nursery school")),
        (FL, "a5", "", "tuition", _("Tuition")), (FL, "a5", "", "jobs", _("Job openings")),
        (FL, "a5", "", "course", _("Online course")), (FL, "a5", "", "coaching", _("Coaching")),
    ]),
    ("events", _("Celebrations"), [
        (EV, "invite", "wedding", "classic", _("Classic gold")), (EV, "invite", "wedding", "royal", _("Royal")),
        (EV, "invite", "wedding", "photo", _("Photo invitation")), (EV, "invite", "wedding", "modern", _("Modern")),
        (EV, "invite", "wedding", "floral", _("Soft floral")), (EV, "invite", "pledge", "emerald", _("Emerald")),
        (EV, "invite", "savedate", "arch", _("Save the date arch")), (EV, "invite", "savedate", "photo-date", _("Save the date photo")),
        (EV, "invite", "birthday", "balloons", _("Kids birthday")), (EV, "invite", "birthday", "glam", _("Black and gold")),
        (EV, "invite", "wedding", "boho", _("Boho")), (EV, "invite", "wedding", "deco", _("Art deco")),
        (EV, "invite", "wedding", "garden", _("Garden")), (EV, "invite", "wedding", "monogram", _("Monogram")),
    ]),
    ("certificates", _("Certificates"), [
        (CE, "a4l", "", "classic", _("Classic gold")), (CE, "a4l", "", "navy", _("Modern navy")),
        (CE, "a4l", "", "green", _("Green ribbon")), (CE, "a4l", "", "kids", _("Kids stars")),
        (CE, "a4l", "", "award", _("Award")), (CE, "a4l", "", "completion", _("Clean modern")),
        (CE, "a4l", "", "appreciation", _("Appreciation")), (CE, "a4l", "", "geometric", _("Triangles")),
    ]),
    ("cards", _("Business cards and profiles"), [
        ("card", "card", "", "navy", _("Navy card")), ("card", "card", "", "gold", _("Gold edge card")),
        ("card", "card", "", "photo", _("Photo card")), ("card", "card", "", "minimal", _("Minimal card")),
        ("card", "card", "", "bold", _("Bold card")),
        ("profile", "a4", "", "corporate", _("Corporate profile")), ("profile", "a4", "", "modern", _("Modern profile")),
        ("profile", "a4", "", "classic", _("Classic profile")),
    ]),
]
GALLERY = [item for _key, _title, items in GALLERY_ROWS for item in items]
SEARCH_WORDS = {"poster": "poster post status instagram facebook tangazo youtube thumbnail",
                "flyer": "flyer tangazo bei price print menyu menu",
                "card": "business card kadi ya biashara qr", "profile": "business profile company wasifu kampuni",
                "event": "event card kadi harusi wedding sherehe send-off mchango pledge invitation mwaliko birthday save the date",
                "certificate": "certificate cheti tuzo award shule school"}
ROW_WORDS = {"offers": "ofa punguzo tangazo sale discount", "greetings": "salamu asubuhi motisha nukuu quote asante",
             "holidays": "sikukuu krismasi christmas mwaka mpya new year eid idd pasaka easter uhuru",
             "faith": "kanisa msikiti ibada maombi prayer church mosque jumaa", "youtube": "youtube thumbnail video",
             "business": "biashara menyu saluni nyumba party", "school": "shule watoto kazi kozi tuition jobs course",
             "events": "sherehe harusi birthday", "certificates": "cheti vyeti certificate", "cards": "kadi profile"}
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


def catalog(url_for):
    """The tiles and the template gallery rows, each with its address from url_for(kind, format, event, template).
    The dashboard sends them to the studio for a business; visitors get the editor straight away (DEC-049)."""
    tiles = [{"group": p[0], "kind": p[1], "format": p[2], "event": p[3], "title": p[4], "size": p[5],
              "image": f"img/templates/{p[6]}.webp",
              "url": url_for(p[1], p[2], p[3], p[7] if len(p) > 7 else "")} for p in PRODUCTS]
    rows = []
    for key, title, items in GALLERY_ROWS:
        rows.append({"key": key, "title": title, "items": [
            {"kind": k, "label": label, "image": f"img/templates/{k}-{t}.webp", "shape": "wide" if f in ("youtube", "a4l", "card") else "",
             "search": f"{label} {title} {ROW_WORDS[key]} {SEARCH_WORDS[k]}".lower(), "url": url_for(k, f, e, t)}
            for k, f, e, t, label in items]})
    return tiles, rows


def _greeting(now):
    hour = now.hour
    if 5 <= hour < 12:
        return _("Good morning, let's make something")
    if 12 <= hour < 17:
        return _("Good afternoon, let's make something")
    return _("Good evening, let's make something")


def _spotlight(now, biz):
    """The four live tiles under the search (DEC-044): a seasonal pick, new certificates, weddings, any size."""
    if now.month == 12 and now.day >= 10 or now.month == 1 and now.day <= 15:
        season = ("poster", "square", "", "newyear-gold", _("Trending now"), _("New Year %(year)s") % {"year": now.year + (now.month == 12)})
    elif now.month in (3, 4):
        season = ("poster", "feed", "", "easter", _("Trending now"), _("Easter"))
    else:
        season = ("poster", "portrait", "", "morning-sun", _("Popular"), _("Good morning posts"))
    tiles = [season,
             ("certificate", "a4l", "", "award", _("New"), _("Certificates")),
             ("event", "invite", "savedate", "arch", _("Weddings"), _("Invitation cards"))]
    out = [{"label": label, "title": title, "image": f"img/templates/{kind}-{tpl}.webp",
            "url": _start_url(kind, fmt, event, biz, tpl)} for kind, fmt, event, tpl, label, title in tiles]
    out.append({"label": _("Any size"), "title": _("Your own size"), "image": "",
                "url": _start_url("poster", "custom", "", biz)})
    return out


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
    biz = current.pk if current else None
    now = timezone.localtime()
    tiles, rows = catalog(lambda kind, fmt, event, template: _start_url(kind, fmt, event, biz, template))
    counts = {p.pk: 0 for p in projects}
    for d in Poster.objects.filter(project__owner=request.user).values_list("project_id", flat=True):
        counts[d] = counts.get(d, 0) + 1
    for p in projects:
        p.design_count = counts.get(p.pk, 0)
    saved_total = sum(counts.values())
    return render(request, "creative_assets/dashboard.html", {
        "projects": projects, "current": current, "designs": designs, "saved_total": saved_total, "tiles": tiles, "groups": GROUPS,
        "photos": photos, "website_photos": website_photos, "importing": importing, "analysis": analysis,
        "kinds": Poster.Kind.choices, "rows": rows,
        "device": {"kinds": dict(Poster.Kind.choices), "formats": {k: str(v) for k, v in FORMAT_LABELS.items()},
                   "editor": reverse("creative_assets:design_new", args=[999999])}, "template_count": len(GALLERY),
        "greeting": _greeting(now), "spotlight": _spotlight(now, biz),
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
        "title": next((p[4] for p in PRODUCTS if p[1] == kind and p[2] == fmt and p[3] == event),
                      dict(Poster.Kind.choices).get(kind)),
    })


@login_required
@require_POST
def delete_saved_online(request):
    """Delete every design this person saved on the server before designs moved to their device
    (DEC-043). Each one is deleted on its own so its picture file leaves storage too."""
    removed = 0
    for poster in Poster.objects.filter(project__owner=request.user):
        poster.delete()
        removed += 1
    messages.success(request, ngettext("%(count)d design deleted from the server.",
                                       "%(count)d designs deleted from the server.", removed) % {"count": removed})
    return redirect(reverse("core:home") + "#designs")
