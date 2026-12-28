"""Video studio (DEC-036): edit every scene of a video in the browser and make the video there.

The owner's own device draws the frames on a canvas and records them (MediaRecorder), so a
20-second video takes about 20 seconds and costs nothing on the server, which is far too slow
for video on the free plan. The server only checks and stores the finished file and the timeline.
"""

import json
import tempfile
from pathlib import Path

from django.contrib.auth.decorators import login_required
from django.core.files import File
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST, require_safe

from apps.content_packs.models import ContentPack
from apps.creative_assets.models import Asset
from apps.projects.models import Project

from .ffmpeg import FFmpegError, ffmpeg, probe, streams
from .models import AudioTrack, VideoRender

MAX_VIDEO_BYTES = 60 * 1024 * 1024
MAX_DESIGN_BYTES = 400_000
MAX_SECONDS = 90
SIZES = {
    "portrait": [(720, 1280), (1080, 1920)],
    "square": [(720, 720), (1080, 1080)],
    "landscape": [(1280, 720), (1920, 1080)],
}


def _project(request, project_pk):
    return get_object_or_404(Project, pk=project_pk, owner=request.user)


def _pack(project, pack_id=None, video=None):
    packs = ContentPack.objects.filter(project=project)
    if video is not None:
        found = packs.filter(video=video).first()
        if found:
            return found
    if pack_id and str(pack_id).isdigit():
        return packs.filter(pk=int(pack_id)).first()
    return None


def _start_scenes(project, pack, photos):
    """Scenes to begin with: the pack's script when there is one, else a short starter."""
    script = pack.script if pack and pack.script_id else None
    scenes = []
    if script:
        for i, scene in enumerate(script.data.get("scenes", [])[:8]):
            scenes.append({
                "duration": max(2, min(10, int(scene.get("duration_seconds") or 4))),
                "text": scene.get("on_screen_text", ""),
                "caption": scene.get("voiceover", ""),
                "photo": photos[i % len(photos)]["url"] if photos else "",
            })
    if not scenes:
        name = project.business_name or project.name
        scenes = [
            {"duration": 4, "text": name, "caption": "", "photo": photos[0]["url"] if photos else ""},
            {"duration": 4, "text": "What we offer", "caption": "", "photo": photos[1 % len(photos)]["url"] if photos else ""},
        ]
    cta = script.data.get("call_to_action", "") if script else ""
    return scenes, cta


@login_required
@require_safe
def studio_new(request, project_pk):
    project = _project(request, project_pk)
    return _studio(request, project, None, _pack(project, request.GET.get("pack")))


@login_required
@require_safe
def studio_edit(request, project_pk, pk):
    project = _project(request, project_pk)
    video = get_object_or_404(VideoRender, pk=pk, project=project)
    return _studio(request, project, video, _pack(project, video=video))


def _studio(request, project, video, pack):
    from apps.content_packs.pipeline import _brand_color, business_name
    photos = [{"id": a.pk, "url": a.file_url(), "thumb": a.thumbnail_url()}
              for a in project.assets.filter(rights_confirmed=True, kind=Asset.Kind.IMAGE)[:60]]
    logo = project.assets.filter(rights_confirmed=True, kind=Asset.Kind.LOGO).first()
    music = [{"id": t.pk, "name": t.original_name or _("Music"), "url": reverse("media_production:audio_file", args=[project.pk, t.pk]),
              "duration": t.duration}
             for t in project.audio_tracks.filter(kind=AudioTrack.Kind.MUSIC, rights_confirmed=True)[:20]]
    scenes, cta = _start_scenes(project, pack, photos)
    data = {
        "videoId": video.pk if video else None,
        "packId": pack.pk if pack else None,
        "design": video.design if video and video.design else None,
        "start": {"aspect": video.aspect if video else "portrait", "scenes": scenes, "cta": cta},
        "brand": _brand_color(project),
        "name": business_name(pack) if pack else (project.business_name or project.name),
        "logo": logo.file_url() if logo else "",
        "photos": photos,
        "music": music,
        "urls": {
            "save": reverse("media_production:studio_save", args=[project.pk]),
            "upload": reverse("creative_assets:design_upload", args=[project.pk]),
        },
    }
    back = pack.get_absolute_url() if pack else reverse("media_production:videos", args=[project.pk])
    return render(request, "media_production/video_studio.html", {
        "project": project, "video": video, "pack": pack, "data": data, "back_url": back,
    })


def _check_design(raw, project):
    if len(raw) > MAX_DESIGN_BYTES:
        raise ValueError(_("The video plan is too large."))
    design = json.loads(raw)
    if not isinstance(design, dict) or not isinstance(design.get("scenes"), list) or len(design["scenes"]) > 30:
        raise ValueError(_("The video plan could not be read."))
    own = f"/projects/{project.pk}/"
    for scene in design["scenes"]:
        if not isinstance(scene, dict):
            raise ValueError(_("The video plan could not be read."))
        photo = str(scene.get("photo") or "")
        if photo and not photo.startswith(own):
            raise ValueError(_("Pictures must come from your own library."))
    music = design.get("music") or {}
    if isinstance(music, dict) and music.get("id") is not None:
        if not project.audio_tracks.filter(pk=music.get("id")).exists():
            raise ValueError(_("Music must come from your own library."))
    return design


def _check_video(upload, aspect):
    """Save the upload to a temporary file and check it is a real video of the right size.

    Returns (path, suffix, width, height, duration). The caller deletes the file.
    """
    if upload is None or upload.size > MAX_VIDEO_BYTES:
        raise ValueError(_("The video is missing or larger than 60 MB."))
    handle = tempfile.NamedTemporaryFile(suffix=".upload", delete=False)
    path = Path(handle.name)
    try:
        for chunk in upload.chunks():
            handle.write(chunk)
        handle.close()
        info = _probe(path)
        fmt = info.get("format", {}).get("format_name", "")
        if not ("mp4" in fmt or "webm" in fmt or "matroska" in fmt):
            raise ValueError(_("The video could not be read."))
        suffix = ".mp4" if "mp4" in fmt else ".webm"
        videos = streams(info, "video")
        if len(videos) != 1:
            raise ValueError(_("The video could not be read."))
        width, height = int(videos[0].get("width") or 0), int(videos[0].get("height") or 0)
        if (width, height) not in SIZES.get(aspect, []):
            raise ValueError(_("The video has the wrong size."))
        if suffix == ".webm":
            # A recorded WebM has no length stored, so players cannot seek. Copying it once into a
            # new file (no re-encoding, a moment even on the free server) writes the length in.
            fixed = path.with_suffix(".webm")
            try:
                ffmpeg(["-i", str(path), "-c", "copy", str(fixed)], timeout=120)
                path.unlink(missing_ok=True)
                path = fixed
                info = _probe(path)
            except FFmpegError:
                fixed.unlink(missing_ok=True)
        try:
            duration = float(info.get("format", {}).get("duration") or 0)
        except ValueError:
            duration = 0
        return path, suffix, width, height, duration
    except Exception:
        path.unlink(missing_ok=True)
        raise


def _probe(path):
    try:
        return probe(path)
    except FFmpegError as exc:
        raise ValueError(_("The video could not be read.")) from exc


@login_required
@require_POST
def studio_save(request, project_pk):
    project = _project(request, project_pk)
    aspect = request.POST.get("aspect", "")
    if aspect not in SIZES:
        return JsonResponse({"error": _("Choose a video shape.")}, status=400)
    try:
        design = _check_design(request.POST.get("design", ""), project)
        path, suffix, width, height, duration = _check_video(request.FILES.get("video"), aspect)
    except (ValueError, TypeError) as exc:
        return JsonResponse({"error": str(exc) or _("The video could not be read.")}, status=400)
    try:
        planned = sum(float(s.get("duration") or 0) for s in design["scenes"]) + (3 if design.get("endCard") else 0)
        if not duration:
            duration = planned
        if duration <= 0.5 or duration > MAX_SECONDS + 5:
            return JsonResponse({"error": _("A video can be up to 90 seconds.")}, status=400)
        video_id = request.POST.get("video_pk")
        video = get_object_or_404(VideoRender, pk=video_id, project=project) if video_id else None
        pack = _pack(project, request.POST.get("pack"), video)
        if video is None or video.status in VideoRender.ACTIVE_STATUSES:
            video = VideoRender(project=project, script=pack.script if pack else None)
        old = video.file.name if video.file else ""
        video.aspect, video.design, video.source = aspect, design, "browser"
        video.quality = VideoRender.Quality.FINAL if width >= 1080 else VideoRender.Quality.PREVIEW
        video.status, video.progress, video.error_code, video.error_message = VideoRender.Status.COMPLETED, "", "", ""
        video.width, video.height, video.duration = width, height, round(duration, 2)
        video.size_bytes = path.stat().st_size
        video.started_at = video.started_at or timezone.now()
        video.finished_at = timezone.now()
        with path.open("rb") as handle:
            video.file.save(f"video{suffix}", File(handle), save=False)
        video.save()
        if old and old != video.file.name:
            video.file.storage.delete(old)
        if pack is not None and pack.video_id != video.pk:
            pack.video = video
            pack.save(update_fields=["video"])
    finally:
        path.unlink(missing_ok=True)
    return JsonResponse({
        "id": video.pk,
        "editUrl": reverse("media_production:studio_edit", args=[project.pk, video.pk]),
        "fileUrl": video_url(video),
    })


def video_url(video):
    return reverse("media_production:video_file", args=[video.project_id, video.pk])
