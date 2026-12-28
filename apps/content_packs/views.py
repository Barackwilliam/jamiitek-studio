from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST, require_safe

from apps.projects.models import Project

from .forms import StartPackForm
from .models import ContentPack
from .pipeline import PackAlreadyRunning, start_pack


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


@login_required
@require_safe
def detail(request, project_pk, pk):
    pack = get_object_or_404(
        ContentPack.objects.select_related("project", "video", "script"),
        pk=pk, project_id=project_pk, project__owner=request.user,
    )
    flagged = any(p.get("flags") for p in pack.poster_texts) or any(c.get("flags") for c in pack.captions)
    return render(request, "content_packs/pack_detail.html", {
        "project": pack.project,
        "pack": pack,
        "posters": pack.posters.order_by("id"),
        "video": pack.video if pack.video and pack.video.status == "completed" else None,
        "flagged": flagged,
        "form": StartPackForm(initial={"language": pack.language}),
    })
