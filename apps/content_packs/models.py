"""One-click content packs (DEC-033).

A pack takes a project from its website address to ready drafts: website
analysis, images, AI-written texts, three posters and a short video. The
worker moves a pack through its stages one step at a time; while it waits
for another job (an analysis, an image import or a video render) it is
"waiting" and is checked again a few seconds later.
"""

from django.db import models
from django.urls import reverse
from django.utils import timezone


class ContentPack(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Working"
        WAITING = "waiting", "Working"
        COMPLETED = "completed", "Ready"
        FAILED = "failed", "Failed"

    class Stage(models.TextChoices):
        ANALYSIS = "analysis", "Reading your website"
        IMAGES = "images", "Collecting your photos"
        WRITING = "writing", "Writing posts and video script"
        POSTERS = "posters", "Designing posters"
        VIDEO = "video", "Making your video"
        DONE = "done", "Ready"

    class Language(models.TextChoices):
        SWAHILI = "sw", "Kiswahili"
        ENGLISH = "en", "English"

    ACTIVE_STATUSES = (Status.QUEUED, Status.RUNNING, Status.WAITING)
    STAGE_ORDER = [Stage.ANALYSIS, Stage.IMAGES, Stage.WRITING, Stage.POSTERS, Stage.VIDEO, Stage.DONE]

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="content_packs")
    language = models.CharField(max_length=5, choices=Language.choices, default=Language.SWAHILI)
    # The owner ticked "this is my business and I may use its website's text and photos".
    consent = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED)
    stage = models.CharField(max_length=20, choices=Stage.choices, default=Stage.ANALYSIS)

    analysis = models.ForeignKey("website_analyzer.WebsiteAnalysis", on_delete=models.SET_NULL,
                                 null=True, blank=True, related_name="+")
    image_import = models.ForeignKey("creative_assets.ImageImportJob", on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name="+")
    brief = models.ForeignKey("marketing_content.MarketingBrief", on_delete=models.SET_NULL,
                              null=True, blank=True, related_name="+")
    script = models.ForeignKey("marketing_content.ContentDraft", on_delete=models.SET_NULL,
                               null=True, blank=True, related_name="+")
    posters = models.ManyToManyField("creative_assets.Poster", blank=True, related_name="+")
    video = models.ForeignKey("media_production.VideoRender", on_delete=models.SET_NULL,
                              null=True, blank=True, related_name="+")

    # [{"headline": ..., "subtext": ..., "call_to_action": ..., "flags": [...]}]
    poster_texts = models.JSONField(default=list, blank=True)
    # [{"text": ..., "hashtags": [...], "flags": [...]}]
    captions = models.JSONField(default=list, blank=True)
    # Snapshot of the facts the texts were written from.
    facts = models.JSONField(default=list, blank=True)
    # Short messages for the owner, for example "No photos were found on the website".
    notes = models.JSONField(default=list, blank=True)
    used_ai = models.BooleanField(default=False)
    error_message = models.CharField(max_length=500, blank=True)

    next_check_at = models.DateTimeField(default=timezone.now)
    step_started_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["project"], condition=models.Q(status__in=["queued", "running", "waiting"]),
                name="one_active_pack_per_project"),
        ]
        indexes = [models.Index(fields=["status", "next_check_at"])]

    def __str__(self):
        return f"Content pack #{self.pk}"

    @property
    def is_active(self):
        return self.status in self.ACTIVE_STATUSES

    def get_absolute_url(self):
        return reverse("content_packs:detail", args=[self.project_id, self.pk])

    @property
    def percent(self):
        """Rough progress for the meter: finished stages, plus half of the current one."""
        if self.status == self.Status.COMPLETED:
            return 100
        index = self.STAGE_ORDER.index(self.stage) if self.stage in self.STAGE_ORDER else 0
        return min(95, int((index + 0.5) / (len(self.STAGE_ORDER) - 1) * 100))

    def progress_steps(self):
        """The visible stages with done / current / waiting marks, for the progress list."""
        current = self.STAGE_ORDER.index(self.stage) if self.stage in self.STAGE_ORDER else 0
        steps = []
        for index, stage in enumerate(self.STAGE_ORDER[:-1]):
            if self.status == self.Status.COMPLETED or index < current:
                state = "done"
            elif index == current:
                state = "failed" if self.status == self.Status.FAILED else "current"
            else:
                state = "todo"
            steps.append({"label": self.Stage(stage).label, "state": state})
        return steps
