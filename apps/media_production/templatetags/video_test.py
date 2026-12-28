"""Badge and notice for videos while they are a test feature (DEC-037)."""

from django import template
from django.conf import settings

register = template.Library()


@register.inclusion_tag("media_production/includes/video_badge.html")
def video_badge():
    return {}


@register.simple_tag
def video_keep_hours():
    return settings.VIDEO_KEEP_HOURS


@register.inclusion_tag("media_production/includes/video_note.html")
def video_note():
    return {"hours": settings.VIDEO_KEEP_HOURS}
