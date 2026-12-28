import io
import re
import zipfile

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST, require_safe

from apps.projects.models import Project

from .forms import StartPackForm
from .models import ContentPack
from .pipeline import PackAlreadyRunning, business_name, start_pack


@login_required
@require_POST
def start(request, project_pk):
    project = get_object_or_404(Project, pk=project_pk, owner=request.user)
    form = StartPackForm(request.POST)
    if not form.is_valid():
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
        return redirect(f"{project.get_absolute_url()}#pack")
    try:
        pack = start_pack(project, form.cleaned_data["language"], consent=True)
    except PackAlreadyRunning as exc:
        messages.info(request, _("Your content is already being made."))
        return redirect(exc.pack)
    return redirect(pack)


def _owned_pack(request, project_pk, pk):
    return get_object_or_404(
        ContentPack.objects.select_related("project", "video", "script"),
        pk=pk, project_id=project_pk, project__owner=request.user,
    )


def _initials(name):
    letters = [w[0] for w in name.split() if w and w[0].isalnum()]
    return ("".join(letters[:2]) or "JT").upper()


@login_required
@require_safe
def detail(request, project_pk, pk):
    pack = _owned_pack(request, project_pk, pk)
    flagged = any(p.get("flags") for p in pack.poster_texts) or any(c.get("flags") for c in pack.captions)
    name = business_name(pack)
    return render(request, "content_packs/pack_detail.html", {
        "project": pack.project,
        "pack": pack,
        "posters": list(pack.posters.order_by("id")),
        "video": pack.video if pack.video and pack.video.status == "completed" else None,
        "flagged": flagged,
        "brand_name": name,
        "initials": _initials(name),
        "form": StartPackForm(initial={"language": pack.language}),
    })


def _read(field):
    with field.open("rb") as handle:
        return handle.read()


@login_required
@require_safe
def download(request, project_pk, pk):
    """Everything in one ZIP: the posters, the video and the posts as a text file."""
    pack = _owned_pack(request, project_pk, pk)
    if pack.status != ContentPack.Status.COMPLETED:
        return redirect(pack)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for number, poster in enumerate(pack.posters.order_by("id"), start=1):
            archive.writestr(f"poster-{number}-{poster.format}.jpg", _read(poster.file))
        if pack.video and pack.video.status == "completed" and pack.video.file:
            archive.writestr(f"video.{pack.video.extension}", _read(pack.video.file))
        posts = []
        for number, caption in enumerate(pack.captions, start=1):
            tags = " ".join(f"#{t}" for t in caption.get("hashtags", []))
            posts.append(f"Post {number}\n{caption['text']}\n{tags}".strip())
        if posts:
            archive.writestr("posts.txt", "\n\n".join(posts) + "\n")
    slug = re.sub(r"[^a-z0-9]+", "-", business_name(pack).lower()).strip("-")[:40] or "content"
    response = HttpResponse(buffer.getvalue(), content_type="application/zip")
    response["Content-Disposition"] = f'attachment; filename="{slug}-jamiitek-studio.zip"'
    return response

