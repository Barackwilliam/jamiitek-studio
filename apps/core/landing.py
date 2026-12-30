"""What the public home page shows: real studio templates, drawn by the studio itself (DEC-045).

Pictures live in static/img/showcase/ (see the README there). Every link opens that template in the studio; a visitor
signs up first and lands straight in it. Nothing here touches the database, so the page stays fast."""

from django.urls import reverse
from django.utils.http import urlencode
from django.utils.translation import gettext_lazy as _

# (picture, kind, format, event type, template id, label, width, height)
_T = {
    "event-classic": ("event", "invite", "wedding", "classic", _("Wedding invitation"), 560, 774),
    "event-royal": ("event", "invite", "sendoff", "royal", _("Send-off card"), 560, 774),
    "event-emerald": ("event", "invite", "pledge", "emerald", _("Pledge card"), 560, 774),
    "event-arch": ("event", "invite", "savedate", "arch", _("Save the date"), 560, 774),
    "event-glam": ("event", "invite", "birthday", "glam", _("Birthday party"), 560, 774),
    "event-deco": ("event", "invite", "wedding", "deco", _("Art deco wedding"), 560, 774),
    "event-floral": ("event", "invite", "kitchen", "floral", _("Kitchen party"), 560, 774),
    "certificate-classic": ("certificate", "a4l", "", "classic", _("Graduation certificate"), 760, 537),
    "certificate-award": ("certificate", "a4l", "", "award", _("Award certificate"), 760, 537),
    "certificate-kids": ("certificate", "a4l", "", "kids", _("Kids certificate"), 760, 537),
    "card-navy": ("card", "card", "", "navy", _("Business card"), 600, 401),
    "card-gold": ("card", "card", "", "gold", _("Gold edge card"), 600, 401),
    "card-bold": ("card", "card", "", "bold", _("Bold card"), 600, 401),
    "poster-newyear-gold": ("poster", "square", "", "newyear-gold", _("New Year post"), 600, 600),
    "poster-newyear-confetti": ("poster", "feed", "", "newyear-confetti", _("New Year confetti"), 560, 699),
    "poster-christmas-red": ("poster", "feed", "", "christmas-red", _("Christmas post"), 560, 699),
    "poster-eid": ("poster", "portrait", "", "eid", _("Eid Mubarak"), 520, 924),
    "poster-easter": ("poster", "feed", "", "easter", _("Easter post"), 560, 699),
    "poster-uhuru": ("poster", "square", "", "uhuru", _("Independence Day"), 600, 600),
    "poster-quote-dark": ("poster", "square", "", "quote-dark", _("Quote post"), 600, 600),
    "poster-mindset": ("poster", "portrait", "", "mindset", _("Motivation Status"), 520, 924),
    "poster-morning-sun": ("poster", "portrait", "", "morning-sun", _("Good morning Status"), 520, 924),
    "poster-thank-you": ("poster", "square", "", "thank-you", _("Thank you post"), 600, 600),
    "poster-hiring": ("poster", "feed", "", "hiring", _("We are hiring"), 560, 699),
    "poster-jumaa": ("poster", "square", "", "jumaa", _("Jumaa Mubarak"), 600, 600),
    "poster-prayer": ("poster", "portrait", "", "prayer", _("Prayer meeting"), 520, 924),
    "flyer-tuition": ("flyer", "a5", "", "tuition", _("Tuition flyer"), 560, 793),
    "flyer-menu-dark": ("flyer", "a5", "", "menu-dark", _("Restaurant menu"), 560, 793),
    "flyer-prices": ("flyer", "a5", "", "prices", _("Price list"), 560, 793),
    "profile-corporate": ("profile", "a4", "", "corporate", _("Business profile"), 559, 792),
}

# Rows of the moving template wall, and the other groups the page shows.
WALL = [
    ["event-classic", "poster-newyear-gold", "flyer-menu-dark", "certificate-classic", "poster-eid", "card-navy",
     "event-glam", "poster-thank-you", "flyer-tuition"],
    ["poster-christmas-red", "event-emerald", "certificate-award", "poster-mindset", "card-gold", "event-arch",
     "poster-uhuru", "flyer-prices", "poster-quote-dark"],
    ["event-royal", "poster-morning-sun", "certificate-kids", "poster-hiring", "event-floral", "profile-corporate",
     "poster-jumaa", "card-bold", "event-deco"],
]
OCCASIONS = ["poster-christmas-red", "poster-newyear-confetti", "poster-eid", "poster-easter", "poster-uhuru",
             "poster-jumaa", "poster-prayer", "poster-thank-you"]

# Photos behind the hero (DEC-046): free Pexels photos (pexels.com/license), shown as what people make, never as
# customers or endorsements. Files: static/img/hero/<key>.webp and <key>-m.webp (phones).
HERO_SLIDES = [
    ("ofisi", _("Business cards")),
    ("shop", _("Status posts that sell")),
    ("designer", _("Business profiles")),
    ("cafe", _("Menus and price lists")),
    ("market", _("Flyers for every shop")),
]

# The "What will you make?" tiles: (key, title, how many templates, picture, start link args).
CATEGORIES = [
    ("social", _("Posts and Status"), _("Instagram, Facebook, WhatsApp"), "poster-newyear-gold", ("poster", "square", "", "")),
    ("events", _("Wedding and event cards"), _("Harusi, send-off, mchango"), "event-classic", ("event", "invite", "wedding", "")),
    ("flyers", _("Flyers and menus"), _("A5 and A4, print ready"), "flyer-menu-dark", ("flyer", "a5", "", "")),
    ("certificates", _("Certificates"), _("Schools, awards, courses"), "certificate-award", ("certificate", "a4l", "", "")),
    ("cards", _("Business cards"), _("Front and back, with QR code"), "card-navy", ("card", "card", "", "")),
    ("profile", _("Business profile"), _("Company profile pages"), "profile-corporate", ("profile", "a4", "", "")),
]


def start_url(kind, fmt, event="", template=""):
    """The studio address for one template: visitors start editing at once, no account needed (DEC-047)."""
    params = {"kind": kind, "format": fmt}
    if event:
        params["event"] = event
    if template:
        params["template"] = template
    return f"{reverse('core:studio_try')}?{urlencode(params)}"


def item(name):
    kind, fmt, event, template, label, width, height = _T[name]
    return {"name": name, "src": f"img/showcase/{name}.webp", "label": label, "w": width, "h": height,
            "shape": "wide" if width > height else ("tall" if height > width * 1.5 else "std"),
            "href": start_url(kind, fmt, event, template)}


def template_count():
    from apps.creative_assets.dashboard import GALLERY
    return len(GALLERY)


def landing_context():
    return {
        "wall": [[item(n) for n in row] for row in WALL],
        "occasions": [item(n) for n in OCCASIONS],
        "categories": [{"key": k, "title": t, "sub": s, "pic": item(p), "href": start_url(*args)}
                       for k, t, s, p, args in CATEGORIES],
        "template_total": template_count(),
        # "No website?" and "Start designing free" open the template chooser, no account needed (DEC-049).
        "start_free_href": reverse("core:studio_try_choose"),
        "hero_slides": [{"key": k, "label": label} for k, label in HERO_SLIDES],
    }
