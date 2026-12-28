"""Writing the pack's texts: with the AI when it is available, otherwise from the facts.

Both paths only use the facts given to them. The AI's answer is parsed and
checked like every other AI answer in the studio (validation.py), and
possible unsupported claims are flagged for the owner to look at.
"""

import logging
import re
import time

from django.conf import settings

from apps.business_profiles.models import FactKey, ProfileFact
from apps.marketing_content.validation import (
    InvalidOutput,
    clean_script,
    find_unsupported_claims,
    parse_json_object,
    script_texts,
)
from integrations.ai import ProviderError, ProviderRateLimited, TextGenerationRequest
from integrations.ai.registry import get_text_provider, text_provider_is_configured

from . import prompts

logger = logging.getLogger(__name__)

MAX_FACTS = 24
POSTER_LIMITS = {"headline": 70, "subtext": 160, "call_to_action": 60}
CAPTION_LIMIT = 700
SKIPPED_KEYS = {FactKey.LOGO, FactKey.BRAND_COLOR}
# The website report is written by the same free AI plan just before the pack,
# so the pack often meets the per-minute limit. Wait this long when the
# provider does not say how long.
DEFAULT_RATE_WAIT = 30


def pack_facts(project):
    """Facts for the pack: confirmed facts first, then website suggestions, then what the owner typed.

    Website suggestions are rule-based quotes from the owner's own website
    (DEC-020); rejected facts are never used. The owner agreed to their use
    when they started the pack (DEC-033).
    """
    labels = dict(FactKey.choices)
    rows = list(
        ProfileFact.objects.filter(profile__project=project)
        .exclude(status=ProfileFact.Status.REJECTED)
        .exclude(key__in=SKIPPED_KEYS)
        .order_by("key", "id")
    )
    rows.sort(key=lambda f: (f.status != ProfileFact.Status.CONFIRMED, f.key, f.id))
    facts, seen = [], set()

    def add(key, value, fact_id=None):
        value = " ".join((value or "").split())[:300]
        marker = (key, value.lower())
        if not value or marker in seen or len(facts) >= MAX_FACTS:
            return
        seen.add(marker)
        facts.append({"ref": f"F{len(facts) + 1}", "fact_id": fact_id, "key": key,
                      "label": labels.get(key, key), "value": value})

    if project.business_name:
        add(FactKey.BUSINESS_NAME, project.business_name)
    for fact in rows:
        add(fact.key, fact.value, fact.pk)
    if project.business_details:
        add(FactKey.OTHER, project.business_details[:600])
    return facts


def _first(facts, key):
    return next((f["value"] for f in facts if f["key"] == key), "")


def _all(facts, key):
    return [f["value"] for f in facts if f["key"] == key]


def _short(text, words):
    parts = re.split(r"(?<=[.!?])\s", text.strip())
    first = parts[0] if parts else ""
    tokens = first.split()
    return " ".join(tokens[:words]).rstrip(",;:") + ("…" if len(tokens) > words else "")


def _fits(text, words):
    """The text if it is short enough to show whole, else an empty string."""
    text = " ".join((text or "").split())
    return text if text and len(text.split()) <= words else ""


def _limit(text, limit):
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def fallback_texts(facts, language, project_name=""):
    """Plain texts built only from the facts, used when the AI is not available."""
    sw = language == "sw"
    name = _first(facts, FactKey.BUSINESS_NAME) or project_name or ("Biashara yetu" if sw else "Our business")
    about = _short(_first(facts, FactKey.DESCRIPTION), 14)
    offers = _all(facts, FactKey.OFFERING)
    phone = _first(facts, FactKey.PHONE)
    address = _first(facts, FactKey.ADDRESS)
    if phone:
        cta = f"{'Piga' if sw else 'Call'} {phone}"
    elif address:
        cta = "Tutembelee leo" if sw else "Visit us today"
    else:
        cta = "Wasiliana nasi leo" if sw else "Get in touch today"
    short_offers = [o for o in (_fits(o, 6) for o in offers) if o]
    offer = short_offers[0] if short_offers else ""
    offers_line = ", ".join(short_offers[:3])
    # Without the AI nothing is translated, so in Kiswahili the headlines are
    # Kiswahili words and the website's own words stay in the smaller text.
    services_title = "Huduma zetu" if sw else (offer or "What we offer")

    posters = [
        {"headline": _short(name, 6), "subtext": about or offers_line or (address and _short(address, 10)) or "",
         "call_to_action": cta},
        {"headline": services_title,
         "subtext": (offers_line if sw else (offers_line if offer else about)) or about,
         "call_to_action": cta},
        {"headline": ("Karibu " if sw else "Welcome to ") + _short(name, 4),
         "subtext": _short(address, 10) if address else (about or ""), "call_to_action": cta},
    ]
    tag = re.sub(r"\W", "", name)[:30] or "JamiiTek"
    hashtags = [tag, "Tanzania", "Biashara" if sw else "SmallBusiness"]
    if sw:
        captions = [
            f"Karibu {name}. {about or ''}".strip(),
            f"Unatafuta {offers_line or 'huduma bora'}? {name} iko tayari kukuhudumia. {cta}.",
            f"Umeshawahi kutembelea {name}? Tuambie kwenye comments. {cta}.",
        ]
    else:
        captions = [
            f"Meet {name}. {about or ''}".strip(),
            f"Looking for {offers_line or 'something new'}? {name} is ready for you. {cta}.",
            f"Have you visited {name} yet? Tell us in the comments. {cta}.",
        ]
    scenes = [
        {"on_screen_text": _fits(name, 6) or _short(name, 5), "voiceover": f"{'Karibu' if sw else 'Welcome to'} {name}."},
        {"on_screen_text": _fits(about, 6) or (services_title if sw else offer), "voiceover": about or offers_line},
        {"on_screen_text": ("Tunatoa " + offer if sw and offer and len(offer.split()) <= 4 else offer)
         or _fits(offers_line, 6), "voiceover": offers_line or about},
        {"on_screen_text": cta, "voiceover": cta + "."},
    ]
    script = {
        "title": name, "headline": _short(name, 6), "caption": captions[0], "call_to_action": cta,
        "hashtags": hashtags,
        "scenes": [dict(s, visual="", duration_seconds=5, fact_ids=[]) for s in scenes
                   if s["on_screen_text"] or s["voiceover"]],
        "fact_ids": [],
    }
    return {
        "posters": [{k: _limit(v, POSTER_LIMITS[k]) for k, v in p.items()} for p in posters],
        "captions": [{"text": _limit(c, CAPTION_LIMIT), "hashtags": hashtags} for c in captions],
        "script": script,
    }


def clean_pack(data, known_refs):
    posters = data.get("posters")
    captions = data.get("captions")
    if not isinstance(posters, list) or not posters or not isinstance(captions, list) or not captions:
        raise InvalidOutput("posters or captions missing")
    if not isinstance(data.get("script"), dict):
        raise InvalidOutput("script missing")
    clean_posters = []
    for item in posters[:3]:
        if not isinstance(item, dict) or not str(item.get("headline") or "").strip():
            raise InvalidOutput("poster without headline")
        clean_posters.append({k: _limit(item.get(k), POSTER_LIMITS[k]) for k in POSTER_LIMITS})
    clean_captions = []
    for item in captions[:3]:
        if not isinstance(item, dict) or not str(item.get("text") or "").strip():
            raise InvalidOutput("caption without text")
        tags = []
        for tag in item.get("hashtags") if isinstance(item.get("hashtags"), list) else []:
            tag = re.sub(r"[^\w]", "", str(tag).lstrip("#"))[:40]
            if tag and tag not in tags:
                tags.append(tag)
        clean_captions.append({"text": _limit(item["text"], CAPTION_LIMIT), "hashtags": tags[:8]})
    script, _unknown = clean_script(data["script"], known_refs)
    return {"posters": clean_posters, "captions": clean_captions, "script": script}


def _call(provider, request, sleep):
    """Call the provider; on a per-minute limit, wait once and try again."""
    try:
        return provider.generate(request)
    except ProviderRateLimited as exc:
        wait = exc.retry_after if exc.retry_after is not None else DEFAULT_RATE_WAIT
        if wait > settings.AI_REPORT_MAX_RATE_WAIT:
            raise
        logger.info("Content pack rate limited; waiting %.0f s before trying again", wait)
        sleep(wait + 1)
        return provider.generate(request)


def write_pack(facts, language, project_name="", provider=None, sleep=time.sleep):
    """Return (texts, used_ai, note). Never raises for provider problems."""
    note = ""
    if facts and (provider or text_provider_is_configured()):
        try:
            provider = provider or get_text_provider()
            # Room for a reasoning model's thinking plus the whole pack in
            # Kiswahili, which takes more tokens than English.
            request = TextGenerationRequest(
                system_prompt=prompts.SYSTEM_PROMPT,
                user_prompt=prompts.pack_prompt(facts, language),
                temperature=0.8,
                max_output_tokens=settings.AI_PACK_MAX_OUTPUT_TOKENS,
                reasoning_effort=settings.AI_TEXT_REASONING_EFFORT,
            )
            known = {f["ref"] for f in facts}
            last_error = None
            for _attempt in range(2):
                result = _call(provider, request, sleep)
                try:
                    return clean_pack(parse_json_object(result.text), known), True, ""
                except InvalidOutput as exc:
                    last_error = exc
            logger.warning("Unusable content pack answer: %s", last_error)
            note = "The AI's answer could not be used, so the texts were written from your website details."
        except ProviderError as exc:
            logger.warning("Content pack AI unavailable: %s (%s)", exc.code, exc)
            note = "The AI writer was busy, so the texts were written from your website details."
    elif facts:
        note = "The AI writer is not switched on, so the texts were written from your website details."
    return fallback_texts(facts, language, project_name), False, note


def flag_texts(texts, facts):
    """Attach unsupported-claim flags to each poster, caption and the script."""
    for poster in texts["posters"]:
        poster["flags"] = find_unsupported_claims(
            [(k, poster[k]) for k in POSTER_LIMITS if poster.get(k)], facts)
    for caption in texts["captions"]:
        caption["flags"] = find_unsupported_claims([("caption", caption["text"])], facts)
    texts["script_flags"] = find_unsupported_claims(script_texts(texts["script"]), facts)
    return texts
