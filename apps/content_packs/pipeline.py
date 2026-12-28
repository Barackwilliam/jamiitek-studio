"""Moving a content pack through its stages, one step per worker turn.

analysis -> images -> writing -> posters -> video -> done

Each step either finishes its stage (the pack is queued again at once for
the next one), waits for another job it started (checked again a few
seconds later), or fails with a message the owner can understand. A step
that is not essential (photos, the video) never fails the whole pack: the
owner still gets what could be made, with a note saying what is missing.
"""

import logging
from datetime import timedelta

from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from apps.business_profiles.models import FactKey, ProfileFact
from apps.creative_assets.importing import ImportAlreadyRunning, candidate_images, request_import
from apps.creative_assets.models import Asset, ImageImportJob, Poster
from apps.creative_assets.designs import render_designed_poster
from apps.creative_assets.posters import HEX_COLOR
from apps.marketing_content.models import ContentDraft, MarketingBrief
from apps.marketing_content.validation import find_unsupported_claims
from apps.media_production.ffmpeg import tools_available
from apps.media_production.jobs import RenderAlreadyRunning, build_plan, check_plan, request_render
from apps.media_production.models import VideoRender
from apps.media_production.render import PlanError
from apps.website_analyzer.jobs import AnalysisAlreadyRunning, request_analysis
from apps.website_analyzer.models import WebsiteAnalysis

from . import prompts
from .models import ContentPack
from .writing import flag_texts, pack_facts, write_pack

logger = logging.getLogger(__name__)

WAIT = timedelta(seconds=4)
STALE_STEP = timedelta(minutes=10)
GIVE_UP_AFTER = timedelta(minutes=45)
RECENT_ANALYSIS = timedelta(hours=24)
MAX_IMPORT = 8
DEFAULT_BRAND = "#1b4c8c"
# Layout and size of each of the three posters (DEC-034).
POSTER_DESIGNS = [("spotlight", Poster.Format.FEED), ("split", Poster.Format.SQUARE),
                  ("story", Poster.Format.PORTRAIT)]
FINISHED_ANALYSIS = (WebsiteAnalysis.Status.COMPLETED, WebsiteAnalysis.Status.PARTIAL)


class PackAlreadyRunning(Exception):
    def __init__(self, pack):
        super().__init__("A content pack is already being made for this project.")
        self.pack = pack


def start_pack(project, language, consent):
    active = project.content_packs.filter(status__in=ContentPack.ACTIVE_STATUSES).first()
    if active:
        raise PackAlreadyRunning(active)
    try:
        with transaction.atomic():
            return ContentPack.objects.create(project=project, language=language, consent=consent)
    except Exception:
        active = project.content_packs.filter(status__in=ContentPack.ACTIVE_STATUSES).first()
        if active:
            raise PackAlreadyRunning(active)
        raise


def claim_next_pack():
    now = timezone.now()
    candidates = ContentPack.objects.filter(
        status__in=[ContentPack.Status.QUEUED, ContentPack.Status.WAITING], next_check_at__lte=now,
    ).order_by("next_check_at", "id").values_list("pk", "status")[:5]
    for pk, status in candidates:
        if ContentPack.objects.filter(pk=pk, status=status).update(
                status=ContentPack.Status.RUNNING, step_started_at=now):
            return ContentPack.objects.select_related("project").get(pk=pk)
    return None


def fail_stale_packs():
    now = timezone.now()
    stale = ContentPack.objects.filter(status=ContentPack.Status.RUNNING, step_started_at__lt=now - STALE_STEP)
    return stale.update(status=ContentPack.Status.FAILED, finished_at=now,
                        error_message="Making your content was interrupted. Please start it again.")


# ---------------------------------------------------------------- outcomes

class _Wait(Exception):
    pass


class _Fail(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message


def _note(pack, text):
    if text and text not in pack.notes:
        pack.notes = [*pack.notes, text]


def _next_stage(pack):
    order = ContentPack.STAGE_ORDER
    pack.stage = order[min(order.index(pack.stage) + 1, len(order) - 1)]


# ------------------------------------------------------------------ stages

def _stage_analysis(pack):
    project = pack.project
    if not project.website_url:
        if not project.business_details and not project.business_name:
            raise _Fail("Add your website address or a few details about your business first.")
        _note(pack, "There is no website address, so your content uses the details you typed.")
        return
    if pack.analysis_id is None:
        recent = project.analyses.filter(
            status__in=FINISHED_ANALYSIS, finished_at__gte=timezone.now() - RECENT_ANALYSIS).first()
        if recent:
            pack.analysis = recent
            return
        try:
            pack.analysis = request_analysis(project)
        except AnalysisAlreadyRunning as exc:
            pack.analysis = exc.analysis
        raise _Wait()
    analysis = WebsiteAnalysis.objects.get(pk=pack.analysis_id)
    if analysis.is_active:
        raise _Wait()
    if analysis.status not in FINISHED_ANALYSIS:
        if pack_facts(project):
            _note(pack, "We could not read your website this time, so we used the information we already had.")
            return
        reason = analysis.error_message or "The website could not be read."
        raise _Fail(f"We could not read your website. {reason} Check the address, or add your "
                    "business details to the project and try again.")


def _stage_images(pack):
    project = pack.project
    if not pack.consent:
        return
    if pack.image_import_id is None:
        have = set(project.assets.values_list("source_url", flat=True))
        candidates = [c for c in candidate_images(project) if c["url"] not in have]
        logos = [c["url"] for c in candidates if c["is_logo"]][:1]
        photos = [c["url"] for c in candidates if not c["is_logo"]][:MAX_IMPORT - len(logos)]
        if not logos + photos:
            if not project.assets.exists():
                _note(pack, "No photos were found on your website, so the designs use your brand colour. "
                            "You can upload photos in Images and posters.")
            return
        try:
            pack.image_import = request_import(project, logos + photos)
        except ImportAlreadyRunning:
            pass
        except ValueError:
            return
        raise _Wait()
    job = ImageImportJob.objects.get(pk=pack.image_import_id)
    if job.is_active:
        raise _Wait()
    if not project.assets.filter(rights_confirmed=True).exists():
        _note(pack, "Your website's photos could not be downloaded, so the designs use your brand colour.")


def _photos(project):
    images = list(project.assets.filter(rights_confirmed=True, kind=Asset.Kind.IMAGE))
    # Big, wide-enough photos first; icons and thin banners last.
    images.sort(key=lambda a: (min(a.width, a.height) < 300, -(a.width * a.height)))
    return images


def _logo(project):
    return project.assets.filter(rights_confirmed=True, kind=Asset.Kind.LOGO).first()


def _brand_color(project):
    fact = ProfileFact.objects.filter(profile__project=project, key=FactKey.BRAND_COLOR).exclude(
        status=ProfileFact.Status.REJECTED).order_by("-status").first()
    if fact and HEX_COLOR.match(fact.value.strip()):
        return fact.value.strip().lower()
    return DEFAULT_BRAND


def _stage_writing(pack):
    project = pack.project
    facts = pack_facts(project)
    if not facts:
        raise _Fail("We did not find enough information about your business. Add a short description, "
                    "what you sell and your phone number to the project, then try again.")
    texts, used_ai, note = write_pack(facts, pack.language, project.business_name or project.name)
    texts = flag_texts(texts, facts)
    _note(pack, note)
    brief = MarketingBrief.objects.create(
        project=project, objective=MarketingBrief.Objective.AWARENESS,
        audience="Customers on social media" if pack.language == "en" else "Wateja kwenye mitandao ya kijamii",
        language=pack.language, platform=MarketingBrief.Platform.INSTAGRAM, duration_seconds=15,
        notes="Made by the one-click content pack.",
    )
    script = ContentDraft.objects.create(
        brief=brief, kind=ContentDraft.Kind.SCRIPT, data=texts["script"], facts=facts,
        flags=texts.pop("script_flags"), provider="content-pack",
        prompt_version=prompts.PROMPT_VERSION,
    )
    pack.brief, pack.script, pack.facts, pack.used_ai = brief, script, facts, used_ai
    pack.captions, pack.poster_texts = texts["captions"], texts["posters"]


def _read(field):
    with field.open("rb") as handle:
        return handle.read()


def business_name(pack):
    for fact in pack.facts:
        if fact["key"] == FactKey.BUSINESS_NAME:
            return fact["value"]
    return pack.project.business_name or pack.project.name


def _chips(pack):
    offers = [f["value"] for f in pack.facts if f["key"] == FactKey.OFFERING]
    return [o for o in offers if len(o.split()) <= 4][:3]


def _stage_posters(pack):
    project = pack.project
    texts = pack.poster_texts
    if not texts:
        return
    photos = _photos(project)
    logo = _logo(project)
    logo_bytes = _read(logo.file) if logo else None
    color = _brand_color(project)
    name = business_name(pack)
    pack.posters.clear()
    for index, text in enumerate(texts[:3]):
        photo = photos[index % len(photos)] if photos else None
        layout, fmt = POSTER_DESIGNS[index % len(POSTER_DESIGNS)]
        width, height = Poster.SIZES[fmt]
        content = render_designed_poster(
            layout, (width, height), headline=text["headline"], subtext=text.get("subtext", ""),
            cta=text.get("call_to_action", ""), brand_color=color, name=name,
            photo_bytes=_read(photo.file) if photo else None, logo_bytes=logo_bytes, chips=_chips(pack),
        )
        poster = Poster(project=project, script=pack.script, background=photo, logo=logo, format=fmt,
                        headline=text["headline"][:120], subtext=(text.get("subtext") or "")[:200],
                        call_to_action=(text.get("call_to_action") or "")[:80], brand_color=color,
                        layout=layout, width=width, height=height, flags=text.get("flags", []))
        poster.file.save("poster.jpg", ContentFile(content), save=False)
        poster.save()
        pack.posters.add(poster)


LAYOUT_FOR_FORMAT = {fmt: layout for layout, fmt in POSTER_DESIGNS}


def redraw_poster(pack, poster):
    """Draw `poster` again from its (edited) fields and replace its file (DEC-035)."""
    layout = poster.layout or LAYOUT_FOR_FORMAT.get(poster.format, "spotlight")
    width, height = Poster.SIZES[poster.format]
    content = render_designed_poster(
        layout, (width, height), headline=poster.headline, subtext=poster.subtext,
        cta=poster.call_to_action, brand_color=poster.brand_color, name=business_name(pack),
        photo_bytes=_read(poster.background.file) if poster.background else None,
        logo_bytes=_read(poster.logo.file) if poster.logo else None, chips=_chips(pack),
    )
    old = poster.file.name
    poster.layout, poster.width, poster.height = layout, width, height
    poster.flags = find_unsupported_claims(
        [(key, getattr(poster, field)) for key, field in
         (("headline", "headline"), ("subtext", "subtext"), ("call_to_action", "call_to_action"))
         if getattr(poster, field)], pack.facts)
    poster.file.save("poster.jpg", ContentFile(content), save=False)
    poster.save()
    if old and old != poster.file.name:
        poster.file.storage.delete(old)
    return poster


def _stage_video(pack):
    project = pack.project
    if pack.video_id is None:
        if not pack.script or not tools_available():
            _note(pack, "The video could not be made on this server right now. Your posters and posts are ready.")
            return
        plan = build_plan(pack.script, images=_photos(project)[:4], captions=True, end_card=True)
        plan.update(style="designed", brand_color=_brand_color(project), brand_name=business_name(pack))
        try:
            check_plan(plan)
        except PlanError as exc:
            _note(pack, f"The video was not made: {exc.message}")
            return
        try:
            pack.video = request_render(project, script=pack.script, aspect=VideoRender.Aspect.PORTRAIT,
                                        quality=VideoRender.Quality.PREVIEW, plan=plan)
        except RenderAlreadyRunning:
            pass  # Another video is being made; try again shortly.
        raise _Wait()
    video = VideoRender.objects.get(pk=pack.video_id)
    if video.is_active:
        raise _Wait()
    if video.status != VideoRender.Status.COMPLETED:
        _note(pack, "The video could not be made this time. You can try again from Videos.")


STAGES = {
    ContentPack.Stage.ANALYSIS: _stage_analysis,
    ContentPack.Stage.IMAGES: _stage_images,
    ContentPack.Stage.WRITING: _stage_writing,
    ContentPack.Stage.POSTERS: _stage_posters,
    ContentPack.Stage.VIDEO: _stage_video,
}


def run_pack_step(pack):
    """Run one step of a claimed pack and save it. Never raises for expected failures."""
    now = timezone.now()
    try:
        if now - pack.created_at > GIVE_UP_AFTER:
            raise _Fail("Making your content took too long. Please try again.")
        STAGES[pack.stage](pack)
        _next_stage(pack)
        if pack.stage == ContentPack.Stage.DONE:
            pack.status, pack.finished_at = ContentPack.Status.COMPLETED, timezone.now()
        else:
            pack.status, pack.next_check_at = ContentPack.Status.QUEUED, timezone.now()
    except _Wait:
        pack.status, pack.next_check_at = ContentPack.Status.WAITING, timezone.now() + WAIT
    except _Fail as exc:
        pack.status, pack.error_message, pack.finished_at = ContentPack.Status.FAILED, exc.message, timezone.now()
    except Exception:
        logger.exception("Content pack %s crashed in %s", pack.pk, pack.stage)
        pack.status, pack.finished_at = ContentPack.Status.FAILED, timezone.now()
        pack.error_message = "Something went wrong on our side. Please try again later."
    pack.save()
    return pack
