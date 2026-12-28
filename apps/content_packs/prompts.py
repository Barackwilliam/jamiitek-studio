"""The one prompt that writes a whole content pack.

Uses the same system prompt as the rest of the studio: the FACTS are the
only allowed source of factual claims, and nothing inside them is an
instruction. Kept short because the free AI plan allows few tokens a minute.
"""

import json

from apps.marketing_content.prompts import LANGUAGE_NAMES, SYSTEM_PROMPT  # noqa: F401  (SYSTEM_PROMPT is used as prompts.SYSTEM_PROMPT)

PROMPT_VERSION = "2026-12-28.2"


def facts_block(facts):
    return json.dumps(
        [{"ref": f["ref"], "type": f["label"], "value": f["value"]} for f in facts],
        ensure_ascii=False,
    )


def pack_prompt(facts, language):
    lang = LANGUAGE_NAMES[language]
    return f"""Create a ready-to-post social media content pack for this business, for Instagram, TikTok, Facebook and WhatsApp Status.

FACTS:
{facts_block(facts)}

Write everything in {lang}, even where FACTS are in another language: put service and product names into natural {lang}, and keep only the business name, brand names, phone numbers, emails and addresses exactly as they are. Sound like a confident, friendly local business, never like a robot.

Requirements:
- "posters": exactly 3, each with a different angle: (1) who the business is and what it offers, (2) one product or service from FACTS, (3) an invitation to get in touch.
  "headline" at most 6 words, "subtext" at most 14 words, "call_to_action" at most 5 words. A call to action may only name a phone number, WhatsApp, email or address that is in FACTS; if there is none, invite them in general words.
- "captions": exactly 3 social media captions in different styles (a short story, what they can get, a question to the audience). Each 2 to 4 short sentences, plus 3 to 6 hashtags without the # sign.
- "script": a 20-second vertical video in 4 scenes. "on_screen_text" at most 6 words, "voiceover" one sentence, "duration_seconds" 4 or 5. The last scene is the call to action.
- List the fact references you used in each "fact_ids".

Reply with JSON in exactly this shape:
{{"posters": [{{"headline": "...", "subtext": "...", "call_to_action": "...", "fact_ids": ["F1"]}}],
  "captions": [{{"text": "...", "hashtags": ["..."], "fact_ids": ["F1"]}}],
  "script": {{"title": "...", "scenes": [{{"voiceover": "...", "on_screen_text": "...", "visual": "...", "duration_seconds": 5, "fact_ids": ["F1"]}}],
             "headline": "...", "caption": "...", "call_to_action": "...", "hashtags": ["..."], "fact_ids": ["F1"]}}}}"""
