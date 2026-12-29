from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_http_methods, require_safe

from apps.content_packs.forms import StartPackForm

from .forms import ProjectForm
from .models import Project


def _get_owned_project(request, pk):
    # Another user's project is reported as missing, not forbidden, so
    # project IDs reveal nothing about other accounts.
    return get_object_or_404(Project, pk=pk, owner=request.user)


@login_required
@require_safe
def project_list(request):
    projects = request.user.projects.all()
    return render(request, "projects/project_list.html", {"projects": projects})


@login_required
@require_http_methods(["GET", "POST"])
def project_create(request):
    # ?studio=1: someone without a website goes straight to the studio after naming the business (DEC-038).
    studio = (request.POST.get("studio") or request.GET.get("studio")) == "1"
    form = ProjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        messages.success(request, _("Project created."))
        if studio:
            return redirect(f"{reverse('core:home')}?business={project.pk}#create")
        return redirect(project)
    return render(request, "projects/project_form.html", {"form": form, "is_new": True, "studio": studio})


@login_required
@require_safe
def project_detail(request, pk):
    project = _get_owned_project(request, pk)
    latest_analysis = project.analyses.first()
    latest_pack = project.content_packs.first()
    return render(
        request,
        "projects/project_detail.html",
        {"project": project, "latest_analysis": latest_analysis,
         "latest_pack": latest_pack, "pack_form": StartPackForm(),
         "latest_posters": list(latest_pack.posters.order_by("id")[:3]) if latest_pack else []},
    )


@login_required
@require_http_methods(["GET", "POST"])
def project_update(request, pk):
    project = _get_owned_project(request, pk)
    form = ProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Project saved."))
        return redirect(project)
    return render(
        request, "projects/project_form.html", {"form": form, "project": project, "is_new": False}
    )


@login_required
@require_http_methods(["GET", "POST"])
def project_delete(request, pk):
    project = _get_owned_project(request, pk)
    if request.method == "POST":
        project.delete()
        messages.success(request, _("Project deleted."))
        return redirect("projects:list")
    return render(request, "projects/project_confirm_delete.html", {"project": project})
