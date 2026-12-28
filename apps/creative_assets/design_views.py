"""Poster design studio (DEC-035): an in-browser editor where owners change everything on a poster,
or design one from scratch. Editing happens in the browser (Fabric.js), so every change shows at once;
the server only stores the design and the finished picture.
"""

import hashlib
import io
import json

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST, require_safe
from PIL import Image, UnidentifiedImageError

from apps.content_packs.models import ContentPack
from apps.marketing_content.validation import find_unsupported_claims
from apps.projects.models import Project

from .images import InvalidImage, process_image
from .models import Asset, Poster

EDITOR_FORMATS = (Poster.Format.FEED, Poster.Format.SQUARE, Poster.Format.PORTRAIT, Poster.Format.LANDSCAPE)
MAX_PICTURE_BYTES = 15 * 1024 * 1024
MAX_DESIGN_BYTES = 1_500_000
MAX_OBJECTS = 400
TEXT_TYPES = {"textbox", "i-text", "itext", "text", "fabrictext"}
DEFAULT_LAYOUT = {"feed": "spotlight", "square": "split", "portrait": "story", "landscape": "spotlight"}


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


def _editor(request, project, poster, pack, fmt):
    from apps.content_packs.pipeline import _brand_color, _chips
    photos = project.assets.filter(rights_confirmed=True, kind=Asset.Kind.IMAGE)
    logos = project.assets.filter(rights_confirmed=True, kind=Asset.Kind.LOGO)
    brand = (poster.brand_color if poster else "") or _brand_color(project)
    data = {
        "format": fmt,
        "sizes": {key: Poster.SIZES[key] for key in EDITOR_FORMATS},
        "posterId": poster.pk if poster else None,
        "packId": pack.pk if pack else None,
        "design": poster.design if poster else None,
        "start": {
            "layout": (poster.layout if poster and poster.layout else DEFAULT_LAYOUT.get(fmt, "spotlight")),
            "headline": poster.headline if poster else "",
            "subtext": poster.subtext if poster else "",
            "cta": poster.call_to_action if poster else "",
            "photo": poster.background.file_url() if poster and poster.background_id else "",
            "logo": poster.logo.file_url() if poster and poster.logo_id else (logos[0].file_url() if logos else ""),
            "blank": poster is None,
        },
        "brand": brand,
        "name": _business_name(project, pack),
        "chips": _chips(pack) if pack else [],
        "photos": [{"id": a.pk, "url": a.file_url(), "thumb": a.thumbnail_url()} for a in photos[:60]],
        "logos": [{"id": a.pk, "url": a.file_url(), "thumb": a.thumbnail_url()} for a in logos[:10]],
        "urls": {
            "save": reverse("creative_assets:design_save", args=[project.pk]),
            "upload": reverse("creative_assets:design_upload", args=[project.pk]),
        },
    }
    back = pack.get_absolute_url() if pack else reverse("creative_assets:library", args=[project.pk])
    return render(request, "creative_assets/design_studio.html", {
        "project": project, "poster": poster, "pack": pack, "data": data, "back_url": back,
    })


@login_required
@require_safe
def design_new(request, project_pk):
    project = _project(request, project_pk)
    fmt = request.GET.get("format", Poster.Format.SQUARE)
    if fmt not in EDITOR_FORMATS:
        fmt = Poster.Format.SQUARE
    return _editor(request, project, None, _pack_for(project, request.GET.get("pack")), fmt)


@login_required
@require_safe
def design_edit(request, project_pk, pk):
    project = _project(request, project_pk)
    poster = get_object_or_404(Poster.objects.select_related("background", "logo"), pk=pk, project=project)
    return _editor(request, project, poster, _pack_for(project, poster=poster), poster.format)


class DesignError(ValueError):
    pass


def _check_design(design, project):
    """Accept only a canvas made of our own shapes, texts and this project's pictures."""
    if not isinstance(design, dict) or not isinstance(design.get("objects"), list):
        raise DesignError(_("The design could not be read."))
    own = f"/projects/{project.pk}/"
    count = 0
    texts = []

    def walk(items):
        nonlocal count
        for item in items:
            if not isinstance(item, dict):
                raise DesignError(_("The design could not be read."))
            count += 1
            if count > MAX_OBJECTS:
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
            for key in ("objects", ):
                if isinstance(item.get(key), list):
                    walk(item[key])
            if isinstance(item.get("clipPath"), dict):
                walk([item["clipPath"]])
    walk(design["objects"])
    texts.sort(key=lambda t: -t[0])
    return [t for _, t in texts if t.strip()]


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
    fmt = request.POST.get("format", "")
    if fmt not in EDITOR_FORMATS:
        return JsonResponse({"error": _("Choose a poster size.")}, status=400)
    raw = request.POST.get("design", "")
    if len(raw) > MAX_DESIGN_BYTES:
        return JsonResponse({"error": _("The design is too large. Remove some pictures.")}, status=400)
    try:
        design = json.loads(raw)
        texts = _check_design(design, project)
        picture = _picture(request.FILES.get("picture"), fmt)
    except (ValueError, TypeError) as exc:
        message = str(exc) if isinstance(exc, DesignError) else _("The design could not be read.")
        return JsonResponse({"error": message}, status=400)

    poster_id = request.POST.get("poster")
    poster = get_object_or_404(Poster, pk=poster_id, project=project) if poster_id else None
    pack = _pack_for(project, request.POST.get("pack"), poster)
    width, height = Poster.SIZES[fmt]
    with transaction.atomic():
        if poster is None:
            poster = Poster(project=project, layout="custom")
        old = poster.file.name if poster.file else ""
        poster.format, poster.width, poster.height, poster.design = fmt, width, height, design
        poster.headline = (texts[0] if texts else _("Poster"))[:120]
        poster.subtext = (texts[1] if len(texts) > 1 else "")[:200]
        poster.flags = find_unsupported_claims([("poster", t) for t in texts], _facts(project, pack))
        poster.file.save("poster.jpg", ContentFile(picture), save=False)
        poster.save()
        if pack is not None and not pack.posters.filter(pk=poster.pk).exists():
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
