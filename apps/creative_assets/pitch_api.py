"""Sample posters for LeadScout's pitches.

LeadScout (scan.jamiitek.co.tz) calls POST /api/pitch-poster/ with the header
``X-Pitch-Key: <PITCH_API_KEY>`` and a small JSON body, and gets a JPEG back.
Nothing is stored here: LeadScout keeps the poster. Text only, no photo
download, so the endpoint never fetches anything from the internet.

When PITCH_API_KEY is empty the endpoint answers 404.

Body: {"headline": str, "subtext": str, "call_to_action": str,
       "brand_color": "#rrggbb", "size": "square" | "portrait" | "landscape"}
"""

import hmac
import json

from django.conf import settings
from django.http import Http404, HttpResponse, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import Poster
from .posters import HEX_COLOR, render_poster

MAX_BODY = 4096
LIMITS = {"headline": 80, "subtext": 140, "call_to_action": 60}


def _authorised(request):
    expected = getattr(settings, "PITCH_API_KEY", "")
    if not expected:
        raise Http404
    given = request.headers.get("X-Pitch-Key", "")
    return bool(given) and hmac.compare_digest(given.encode(), expected.encode())


@csrf_exempt
@require_POST
@never_cache
def pitch_poster(request):
    if not _authorised(request):
        return JsonResponse({"error": "forbidden"}, status=403)
    if len(request.body) > MAX_BODY:
        return JsonResponse({"error": "too large"}, status=413)
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"error": "bad JSON"}, status=400)
    if not isinstance(data, dict):
        return JsonResponse({"error": "bad JSON"}, status=400)

    text = {k: str(data.get(k) or "").strip()[:n] for k, n in LIMITS.items()}
    if not text["headline"]:
        return JsonResponse({"error": "headline is required"}, status=400)
    color = str(data.get("brand_color") or "#0b6e4f")
    if not HEX_COLOR.match(color):
        color = "#0b6e4f"
    size = Poster.SIZES.get(str(data.get("size") or "square"), Poster.SIZES["square"])

    jpeg = render_poster(size=size, headline=text["headline"], subtext=text["subtext"],
                         call_to_action=text["call_to_action"], brand_color=color)
    return HttpResponse(jpeg, content_type="image/jpeg")
