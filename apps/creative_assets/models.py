import hashlib
import uuid

from django.core.files.base import ContentFile
from django.db import models
from django.urls import reverse


def random_path(instance, filename, folder):
    # Random names: user-supplied file names are never used for storage.
    extension = filename.rsplit(".", 1)[-1].lower()
    return f"projects/{instance.project_id}/{folder}/{uuid.uuid4().hex}.{extension}"


def asset_upload_to(instance, filename):
    return random_path(instance, filename, "assets")


def thumbnail_upload_to(instance, filename):
    return random_path(instance, filename, "thumbnails")


def poster_upload_to(instance, filename):
    return random_path(instance, filename, "posters")


class Asset(models.Model):
    """An image the project may use, with where it came from and the user's rights confirmation."""

    class Kind(models.TextChoices):
        IMAGE = "image", "Photo or image"
        LOGO = "logo", "Logo"

    class Origin(models.TextChoices):
        UPLOAD = "upload", "Uploaded by you"
        WEBSITE = "website", "From your website"

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="assets")
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.IMAGE)
    origin = models.CharField(max_length=20, choices=Origin.choices)
    file = models.FileField(upload_to=asset_upload_to, max_length=300)
    thumbnail = models.FileField(upload_to=thumbnail_upload_to, max_length=300)
    original_name = models.CharField(max_length=200, blank=True)
    source_url = models.URLField(max_length=2048, blank=True)
    alt_text = models.CharField(max_length=300, blank=True)
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    size_bytes = models.PositiveIntegerField()
    sha256 = models.CharField(max_length=64)
    # The user confirmed they own the image or have permission to use it.
    rights_confirmed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["project", "sha256"], name="unique_asset_content_per_project")
        ]

    def __str__(self):
        return self.original_name or self.source_url or f"Asset {self.pk}"

    def file_url(self):
        return reverse("creative_assets:asset_file", args=[self.project_id, self.pk, "full"])

    def thumbnail_url(self):
        return reverse("creative_assets:asset_file", args=[self.project_id, self.pk, "thumb"])

    @classmethod
    def create_from_processed(cls, *, project, processed, origin, **fields):
        asset = cls(
            project=project, origin=origin, width=processed.width, height=processed.height,
            size_bytes=len(processed.content),
            sha256=hashlib.sha256(processed.content).hexdigest(), **fields,
        )
        name = f"image.{processed.extension}"
        asset.file.save(name, ContentFile(processed.content), save=False)
        asset.thumbnail.save(name, ContentFile(processed.thumbnail), save=False)
        asset.save()
        return asset

    def delete_files(self):
        for field in (self.file, self.thumbnail):
            if field:
                field.delete(save=False)


class ImageImportJob(models.Model):
    """Images from the analyzed website that the user chose to import."""

    class Status(models.TextChoices):
        QUEUED = "queued", "Waiting to start"
        RUNNING = "running", "Importing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    ACTIVE_STATUSES = (Status.QUEUED, Status.RUNNING)

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="image_imports")
    urls = models.JSONField(default=list)
    # [{"url": ..., "status": "imported"|"failed"|"duplicate", "message": ...}]
    results = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["project"], condition=models.Q(status__in=["queued", "running"]),
                name="one_active_image_import_per_project",
            )
        ]

    @property
    def is_active(self):
        return self.status in self.ACTIVE_STATUSES


class Poster(models.Model):
    class Format(models.TextChoices):
        SQUARE = "square", "Square 1:1 (1080 × 1080)"
        PORTRAIT = "portrait", "Vertical 9:16 (1080 × 1920)"
        LANDSCAPE = "landscape", "Horizontal 16:9 (1920 × 1080)"
        FEED = "feed", "Feed 4:5 (1080 × 1350)"
        A5 = "a5", "A5 print (148 × 210 mm)"
        A4 = "a4", "A4 print (210 × 297 mm)"
        CARD = "card", "Business card (85 × 55 mm)"
        INVITE = "invite", "Invitation card (5 × 7 in)"
        YOUTUBE = "youtube", "YouTube thumbnail (1280 × 720)"
        A4_LANDSCAPE = "a4l", "A4 landscape print (297 × 210 mm)"
        CUSTOM = "custom", "Custom size"

    class Kind(models.TextChoices):
        POSTER = "poster", "Poster"
        FLYER = "flyer", "Flyer"
        CARD = "card", "Business card"
        PROFILE = "profile", "Business profile"
        EVENT = "event", "Event card"
        CERTIFICATE = "certificate", "Certificate"

    SOCIAL_FORMATS = ("feed", "square", "portrait", "landscape")
    # Picture size of the saved preview (and of the design canvas). Print formats keep the paper's shape and
    # are exported to PDF at 300 dpi in the browser (DEC-038).
    SIZES = {"square": (1080, 1080), "portrait": (1080, 1920), "landscape": (1920, 1080), "feed": (1080, 1350),
             "a5": (1080, 1532), "a4": (1080, 1527), "card": (1080, 724), "invite": (1080, 1494),
             "youtube": (1280, 720), "a4l": (1527, 1080)}
    # Paper size in millimetres including the bleed, and the bleed on each side (cut off by the printer).
    PRINT = {"a5": {"mm": (148, 210), "bleed": 0}, "a4": {"mm": (210, 297), "bleed": 0},
             "card": {"mm": (91, 61), "bleed": 3}, "invite": {"mm": (133, 184), "bleed": 3},
             "a4l": {"mm": (297, 210), "bleed": 0}}
    # Sizes each kind can use, first one is the default.
    KIND_FORMATS = {"poster": ("feed", "square", "portrait", "landscape", "youtube", "custom"), "flyer": ("a5", "a4"),
                    "card": ("card",), "profile": ("a4",), "event": ("invite", "square", "portrait"),
                    "certificate": ("a4l",)}
    # A custom size (DEC-041): any width and height in pixels within these limits; 1080 × 1080 until chosen.
    CUSTOM_LIMITS = (200, 4000)
    CUSTOM_DEFAULT = (1080, 1080)

    @classmethod
    def size_for(cls, fmt, width=None, height=None):
        """The canvas size of a format; a custom size comes from width and height, kept within the limits."""
        if fmt != "custom":
            return cls.SIZES[fmt]
        low, high = cls.CUSTOM_LIMITS
        try:
            width, height = int(width), int(height)
        except (TypeError, ValueError):
            return cls.CUSTOM_DEFAULT
        if not (low <= width <= high and low <= height <= high):
            return cls.CUSTOM_DEFAULT
        return width, height

    # Kinds made of several pages; the design is stored as {"pages": [...]}.
    MULTI_PAGE = {"card": (2, 2), "profile": (1, 12)}

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="posters")
    script = models.ForeignKey("marketing_content.ContentDraft", on_delete=models.SET_NULL,
                               null=True, blank=True, related_name="posters")
    background = models.ForeignKey(Asset, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    logo = models.ForeignKey(Asset, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.POSTER)
    format = models.CharField(max_length=20, choices=Format.choices, default=Format.SQUARE)
    headline = models.CharField(max_length=120)
    subtext = models.CharField(max_length=200, blank=True)
    call_to_action = models.CharField(max_length=80, blank=True)
    brand_color = models.CharField(max_length=7, default="#0b6e4f")
    # Designed layout from creative_assets.designs (DEC-034); blank for the classic poster template.
    layout = models.CharField(max_length=20, blank=True)
    # The editable design from the poster studio (Fabric.js canvas JSON, DEC-035).
    design = models.JSONField(null=True, blank=True)
    file = models.FileField(upload_to=poster_upload_to, max_length=300)
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    # Possible unsupported claims in the poster text (see marketing_content.validation).
    flags = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.headline

    def get_absolute_url(self):
        return reverse("creative_assets:poster", args=[self.project_id, self.pk])

    def file_url(self):
        return reverse("creative_assets:poster_file", args=[self.project_id, self.pk])

    @property
    def size_label(self):
        """Where this shape is used, for the content pack page."""
        return {"feed": "Feed 4:5", "square": "Square 1:1", "portrait": "Status 9:16",
                "landscape": "Wide 16:9", "a5": "A5", "a4": "A4", "card": "85 × 55 mm",
                "invite": "5 × 7 in", "youtube": "YouTube 16:9", "a4l": "A4 landscape",
                "custom": f"{self.width} × {self.height}"}.get(self.format, self.get_format_display())

    @property
    def page_count(self):
        pages = (self.design or {}).get("pages") if isinstance(self.design, dict) else None
        return len(pages) if isinstance(pages, list) and pages else 1
