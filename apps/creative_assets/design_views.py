"""Poster design studio (DEC-035): an in-browser editor where owners change everything on a poster,
or design one from scratch. Editing happens in the browser (Fabric.js), so every change shows at once;
the server only stores the design and the finished picture.
"""

import hashlib
import io
import json
import re

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _lazy
from django.views.decorators.http import require_http_methods, require_POST, require_safe
from PIL import Image, UnidentifiedImageError

from apps.content_packs.models import ContentPack
from apps.marketing_content.validation import find_unsupported_claims
from apps.projects.models import Project

from .images import InvalidImage, process_image
from .importing import ImportAlreadyRunning, candidate_images, request_import
from .models import Asset, ImageImportJob, Poster

EDITOR_FORMATS = tuple(Poster.SIZES)
MAX_PICTURE_BYTES = 15 * 1024 * 1024
MAX_DESIGN_BYTES = 2_000_000
MAX_OBJECTS = 400
MAX_TOTAL_OBJECTS = 2400
MAX_IMPORT = 8
PHONE_IN_TEXT = re.compile(r"(?<![\d+])(?:\+?255[\s-]?|0)[67]\d{2}[\s-]?\d{3}[\s-]?\d{3}(?!\d)")
EMAIL_IN_TEXT = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
TEXT_TYPES = {"textbox", "i-text", "itext", "text", "fabrictext"}
DEFAULT_LAYOUT = {"feed": "spotlight", "square": "split", "portrait": "story", "landscape": "spotlight"}
FORMAT_LABELS = {
    "feed": _lazy("Feed 4:5"), "square": _lazy("Square 1:1"), "portrait": _lazy("Status 9:16"), "landscape": _lazy("Wide 16:9"),
    "a5": _lazy("A5 · 148 × 210 mm"), "a4": _lazy("A4 · 210 × 297 mm"), "card": _lazy("85 × 55 mm"),
    "invite": _lazy("Print card 5 × 7 in"),
}
# What each studio is called, for the editor title and the chooser (DEC-038).
KIND_TITLES = {
    Poster.Kind.POSTER: _lazy("Poster studio"), Poster.Kind.FLYER: _lazy("Flyer studio"),
    Poster.Kind.CARD: _lazy("Business card studio"), Poster.Kind.PROFILE: _lazy("Business profile studio"),
    Poster.Kind.EVENT: _lazy("Event card studio"),
}


def _project(request, project_pk):
    return get_object_or_404(Project, pk=project_pk, owner=request.user)


def _pack_for(project, pack_id=None, poster=None):
    packs = ContentPack.objects.filter(project=project)
    if poster is not None:
        found = packs.filter(posters=poster).first()
        if found:
            return found
    if pack_id and str(pack_id).isdigit():
        return packs.filter(pk=int(pack_id)).first()
    return None


def _facts(project, pack):
    if pack and pack.facts:
        return pack.facts
    from apps.content_packs.writing import pack_facts  # Avoid an import cycle at start-up.
    return pack_facts(project)


def _business_name(project, pack):
    if pack:
        from apps.content_packs.pipeline import business_name
        return business_name(pack)
    return project.business_name or project.name


def business_info(project, pack=None):
    """What the templates may print: only the business's own facts (website, profile, what the owner typed)."""
    from apps.business_profiles.models import FactKey
    facts = _facts(project, pack)

    def all_of(key, limit):
        out = []
        for fact in facts:
            if fact["key"] == key and fact["value"] not in out:
                out.append(fact["value"])
        return out[:limit]

    def first(key):
        values = all_of(key, 1)
        return values[0] if values else ""

    phones, email = all_of(FactKey.PHONE, 2), first(FactKey.EMAIL)
    details = project.business_details or ""
    # Without a website the owner's own words are the only source: pick out a phone number and email they typed.
    if not phones:
        phones = [" ".join(m.split()) for m in PHONE_IN_TEXT.findall(details)][:2]
    if not email:
        found = EMAIL_IN_TEXT.search(details)
        email = found.group(0) if found else ""
    website = project.website_url or ""
    for prefix in ("https://", "http://"):
        if website.startswith(prefix):
            website = website[len(prefix):]
    return {
        "name": _business_name(project, pack),
        "description": first(FactKey.DESCRIPTION)[:600] or (project.business_details or "")[:600],
        "offerings": [o[:80] for o in all_of(FactKey.OFFERING, 8)],
        "prices": [p[:80] for p in all_of(FactKey.PRICE, 8)],
        "phones": phones,
        "email": email,
        "address": first(FactKey.ADDRESS)[:160],
        "hours": first(FactKey.OPENING_HOURS)[:120],
        "social": all_of(FactKey.SOCIAL, 3),
        "website": website.rstrip("/")[:80],
    }


def _import_active(project):
    return project.image_imports.filter(status__in=ImageImportJob.ACTIVE_STATUSES).exists()


def _library(project):
    photos = project.assets.filter(rights_confirmed=True, kind=Asset.Kind.IMAGE)
    logos = project.assets.filter(rights_confirmed=True, kind=Asset.Kind.LOGO)
    return (
        [{"id": a.pk, "url": a.file_url(), "thumb": a.thumbnail_url()} for a in photos[:60]],
        [{"id": a.pk, "url": a.file_url(), "thumb": a.thumbnail_url()} for a in logos[:10]],
    )


def _editor(request, project, poster, pack, kind, fmt):
    from apps.content_packs.pipeline import _brand_color, _chips
    photos, logos = _library(project)
    brand = (poster.brand_color if poster else "") or _brand_color(project)
    formats = Poster.KIND_FORMATS[kind]
    data = {
        "kind": kind,
        "format": fmt,
        "formats": list(formats),
        "sizes": {key: Poster.SIZES[key] for key in formats},
        "print": {key: Poster.PRINT[key] for key in formats if key in Poster.PRINT},
        "pageLimits": Poster.MULTI_PAGE.get(kind),
        "posterId": poster.pk if poster else None,
        "packId": pack.pk if pack else None,
        "design": poster.design if poster else None,
        "start": {
            "layout": (poster.layout if poster and poster.layout else DEFAULT_LAYOUT.get(fmt, "spotlight")),
            "headline": poster.headline if poster else "",
            "subtext": poster.subtext if poster else "",
            "cta": poster.call_to_action if poster else "",
            "photo": poster.background.file_url() if poster and poster.background_id else "",
            "logo": poster.logo.file_url() if poster and poster.logo_id else (logos[0]["url"] if logos else ""),
            "blank": poster is None and kind == Poster.Kind.POSTER,
        },
        "brand": brand,
        "name": _business_name(project, pack),
        "biz": business_info(project, pack),
        "chips": _chips(pack) if pack else [],
        "photos": photos,
        "logos": logos,
        "importing": _import_active(project),
        "urls": {
            "save": reverse("creative_assets:design_save", args=[project.pk]),
            "upload": reverse("creative_assets:design_upload", args=[project.pk]),
            "photos": reverse("creative_assets:design_photos", args=[project.pk]),
        },
    }
    back = pack.get_absolute_url() if pack else reverse("creative_assets:create", args=[project.pk])
    labels = dict(FORMAT_LABELS)
    if kind == Poster.Kind.EVENT:
        labels.update({"square": _("WhatsApp square"), "portrait": _("WhatsApp Status")})
    return render(request, "creative_assets/design_studio.html", {
        "project": project, "poster": poster, "pack": pack, "data": data, "back_url": back,
        "studio_title": KIND_TITLES[kind], "kind": kind,
        "format_choices": [(f, labels[f]) for f in formats],
    })


@login_required
@require_safe
def design_new(request, project_pk):
    project = _project(request, project_pk)
    kind = request.GET.get("kind") or Poster.Kind.POSTER
    if kind not in Poster.KIND_FORMATS:
        kind = Poster.Kind.POSTER
    formats = Poster.KIND_FORMATS[kind]
    fmt = request.GET.get("format") or (Poster.Format.SQUARE if kind == Poster.Kind.POSTER else formats[0])
    if fmt not in formats:
        fmt = formats[0]
    return _editor(request, project, None, _pack_for(project, request.GET.get("pack")), kind, fmt)


@login_required
@require_safe
def design_edit(request, project_pk, pk):
    project = _project(request, project_pk)
    poster = get_object_or_404(Poster.objects.select_related("background", "logo"), pk=pk, project=project)
    kind = poster.kind if poster.kind in Poster.KIND_FORMATS else Poster.Kind.POSTER
    return _editor(request, project, poster, _pack_for(project, poster=poster), kind, poster.format)


@login_required
@require_safe
def design_photos(request, project_pk):
    """The editor asks for new photos while the website's photos are being brought in."""
    project = _project(request, project_pk)
    photos, logos = _library(project)
    return JsonResponse({"photos": photos, "logos": logos, "importing": _import_active(project)})


CHOICES = [
    {"kind": "poster", "title": _lazy("Social media poster"), "text": _lazy("Feed, Status and WhatsApp posts."),
     "sizes": [("feed", _lazy("Feed 4:5")), ("square", _lazy("Square")), ("portrait", _lazy("Status 9:16"))]},
    {"kind": "flyer", "title": _lazy("Flyer"), "text": _lazy("Offers, price lists and events, ready to print."),
     "sizes": [("a5", "A5"), ("a4", "A4")]},
    {"kind": "card", "title": _lazy("Business card"), "text": _lazy("Front and back, 85 × 55 mm, with a QR code."),
     "sizes": [("card", _lazy("Design my card"))]},
    {"kind": "profile", "title": _lazy("Business profile"),
     "text": _lazy("A company profile of several A4 pages to print or send as PDF."),
     "sizes": [("a4", _lazy("Design my profile"))]},
    {"kind": "event", "title": _lazy("Event card"),
     "text": _lazy("Weddings, send-offs, kitchen parties, contribution cards, birthdays and more."),
     "sizes": [("invite", _lazy("Print card 5 × 7 in")), ("portrait", _lazy("WhatsApp Status")),
               ("square", _lazy("WhatsApp square"))]},
]


@login_required
@require_http_methods(["GET", "POST"])
def design_choose(request, project_pk):
    """After the website report (or without a website): the owner picks what to make (DEC-038)."""
    project = _project(request, project_pk)
    candidates = []
    if project.website_url:
        have = set(project.assets.values_list("source_url", flat=True))
        candidates = [c for c in candidate_images(project) if c["url"] not in have]
    if request.method == "POST":
        if request.POST.get("rights") == "on" and candidates:
            logos = [c["url"] for c in candidates if c["is_logo"]][:1]
            photos = [c["url"] for c in candidates if not c["is_logo"]][:MAX_IMPORT - len(logos)]
            try:
                request_import(project, logos + photos)
            except (ImportAlreadyRunning, ValueError):
                pass
        kind, _sep, fmt = request.POST.get("pick", "").partition(":")
        if kind in Poster.KIND_FORMATS and fmt in Poster.KIND_FORMATS[kind]:
            return redirect(f"{reverse('creative_assets:design_new', args=[project.pk])}?kind={kind}&format={fmt}")
        return redirect("creative_assets:create", project.pk)
    analysis = project.analyses.first() if project.website_url else None
    return render(request, "creative_assets/create.html", {
        "project": project,
        "choices": CHOICES,
        "website_photos": len(candidates),
        "has_photos": project.assets.filter(rights_confirmed=True).exists(),
        "importing": _import_active(project),
        "analysis": analysis,
        "designs": project.posters.order_by("-updated_at")[:8],
    })


class DesignError(ValueError):
    pass


def _check_page(page, project, counter):
    """Accept only a canvas made of our own shapes, texts and this project's pictures."""
    if not isinstance(page, dict) or not isinstance(page.get("objects"), list):
        raise DesignError(_("The design could not be read."))
    own = f"/projects/{project.pk}/"
    texts = []
    count = 0

    def walk(items):
        nonlocal count
        for item in items:
            if not isinstance(item, dict):
                raise DesignError(_("The design could not be read."))
            count += 1
            counter[0] += 1
            if count > MAX_OBJECTS or counter[0] > MAX_TOTAL_OBJECTS:
                raise DesignError(_("The design has too many parts."))
            kind = str(item.get("type", "")).lower()
            if kind in ("image", "fabricimage"):
                src = str(item.get("src", ""))
                path = src.split("://", 1)[-1]
                path = path[path.find("/"):] if "://" in src else src
                if not path.startswith(own):
                    raise DesignError(_("Pictures must come from your own library."))
                item["src"] = path
            if kind in TEXT_TYPES and isinstance(item.get("text"), str):
                texts.append((float(item.get("fontSize") or 0) * float(item.get("scaleY") or 1), item["text"]))
            if isinstance(item.get("objects"), list):
                walk(item["objects"])
            if isinstance(item.get("clipPath"), dict):
                walk([item["clipPath"]])
    walk(page["objects"])
    texts.sort(key=lambda t: -t[0])
    return [t for _, t in texts if t.strip()]


def _check_design(design, project, kind=Poster.Kind.POSTER):
    """Check a one-page canvas, or {"pages": [...]} for kinds with several pages. Returns texts, biggest first."""
    counter = [0]
    limits = Poster.MULTI_PAGE.get(kind)
    if limits:
        pages = design.get("pages") if isinstance(design, dict) else None
        if not isinstance(pages, list) or not limits[0] <= len(pages) <= limits[1]:
            raise DesignError(_("The design has the wrong number of pages."))
        texts = []
        for page in pages:
            texts.extend(_check_page(page, project, counter))
        return texts
    return _check_page(design, project, counter)


def _picture(upload, fmt):
    if upload is None or upload.size > MAX_PICTURE_BYTES:
        raise DesignError(_("The poster picture is missing or too large."))
    try:
        image = Image.open(io.BytesIO(upload.read()))
        image.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise DesignError(_("The poster picture could not be read.")) from exc
    if image.format != "PNG":
        raise DesignError(_("The poster picture could not be read."))
    size = Poster.SIZES[fmt]
    if abs(image.width - size[0]) > 4 or abs(image.height - size[1]) > 4:
        raise DesignError(_("The poster picture has the wrong size."))
    image = image.convert("RGB")
    if image.size != size:
        image = image.resize(size, Image.Resampling.LANCZOS)
    out = io.BytesIO()
    image.save(out, "JPEG", quality=92, optimize=True, progressive=True)
    return out.getvalue()


@login_required
@require_POST
def design_save(request, project_pk):
    project = _project(request, project_pk)
    poster_id = request.POST.get("poster")
    poster = get_object_or_404(Poster, pk=poster_id, project=project) if poster_id else None
    kind = poster.kind if poster else request.POST.get("kind") or Poster.Kind.POSTER
    if kind not in Poster.KIND_FORMATS:
        return JsonResponse({"error": _("Choose what you are making.")}, status=400)
    fmt = request.POST.get("format", "")
    if fmt not in Poster.KIND_FORMATS[kind]:
        return JsonResponse({"error": _("Choose a poster size.")}, status=400)
    raw = request.POST.get("design", "")
    if len(raw) > MAX_DESIGN_BYTES:
        return JsonResponse({"error": _("The design is too large. Remove some pictures.")}, status=400)
    try:
        design = json.loads(raw)
        texts = _check_design(design, project, kind)
        picture = _picture(request.FILES.get("picture"), fmt)
    except (ValueError, TypeError) as exc:
        message = str(exc) if isinstance(exc, DesignError) else _("The design could not be read.")
        return JsonResponse({"error": message}, status=400)

    pack = _pack_for(project, request.POST.get("pack"), poster)
    width, height = Poster.SIZES[fmt]
    with transaction.atomic():
        if poster is None:
            poster = Poster(project=project, layout="custom", kind=kind)
        old = poster.file.name if poster.file else ""
        poster.format, poster.width, poster.height, poster.design = fmt, width, height, design
        poster.headline = (texts[0] if texts else str(KIND_TITLES[kind]))[:120]
        poster.subtext = (texts[1] if len(texts) > 1 else "")[:200]
        poster.flags = find_unsupported_claims([("poster", t) for t in texts], _facts(project, pack)) \
            if kind != Poster.Kind.EVENT else []
        poster.file.save("poster.jpg", ContentFile(picture), save=False)
        poster.save()
        if pack is not None and kind == Poster.Kind.POSTER and not pack.posters.filter(pk=poster.pk).exists():
            pack.posters.add(poster)
    if old and old != poster.file.name:
        poster.file.storage.delete(old)
    return JsonResponse({
        "id": poster.pk,
        "editUrl": reverse("creative_assets:design_edit", args=[project.pk, poster.pk]),
        "fileUrl": f"{poster.file_url()}?v={int(poster.updated_at.timestamp())}",
        "flags": len(poster.flags),
    })


@login_required
@require_POST
def design_upload(request, project_pk):
    """Add a photo or logo from the editor to the project library."""
    project = _project(request, project_pk)
    upload = request.FILES.get("image")
    if request.POST.get("rights") != "on":
        return JsonResponse({"error": _("Tick the box to confirm you may use this image.")}, status=400)
    if upload is None or upload.size > settings.MAX_IMAGE_BYTES:
        return JsonResponse({"error": _("Choose an image of up to %(mb)d MB.") % {
            "mb": settings.MAX_IMAGE_BYTES // (1024 * 1024)}}, status=400)
    try:
        processed = process_image(upload.read(), settings.MAX_IMAGE_BYTES)
    except InvalidImage as exc:
        return JsonResponse({"error": str(exc.message)}, status=400)
    kind = Asset.Kind.LOGO if request.POST.get("kind") == "logo" else Asset.Kind.IMAGE
    digest = hashlib.sha256(processed.content).hexdigest()
    asset = project.assets.filter(sha256=digest).first()
    if asset is None:
        asset = Asset.create_from_processed(project=project, processed=processed, origin=Asset.Origin.UPLOAD,
                                            kind=kind, original_name=upload.name[:200], rights_confirmed=True)
    elif not asset.rights_confirmed:
        asset.rights_confirmed = True
        asset.save(update_fields=["rights_confirmed"])
    return JsonResponse({"id": asset.pk, "url": asset.file_url(), "thumb": asset.thumbnail_url(), "kind": asset.kind})
