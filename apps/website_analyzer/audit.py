"""A rule-based audit of an analyzed website.

Every check here is computed from what the analysis observed on the pages
(tags, counts, text, timings), never guessed. The result is plain JSON so it
can be shown on the analysis page and stored with a report, where the AI may
refer to a check by its reference ("C1") and to a page by its reference
("P1"). Scores are simple: a passed check counts 1, a warning 0.5, a problem 0.
"""

import re
from collections import Counter
from statistics import mean
from urllib.parse import urlsplit

from apps.business_profiles.suggestions import EMAIL_PATTERN, PHONE_PATTERNS, SOCIAL_HOSTS

AUDIT_VERSION = "2026-12-24.2"

GOOD, WARNING, PROBLEM = "good", "warning", "problem"
STATUS_POINTS = {GOOD: 1.0, WARNING: 0.5, PROBLEM: 0.0}

CATEGORIES = [
    ("seo", "Search visibility"),
    ("mobile_speed", "Mobile and speed"),
    ("content", "Content and message"),
    ("trust", "Contact and trust"),
    ("sharing", "Social sharing and branding"),
    ("media", "Images and accessibility"),
]

TITLE_RANGE = (10, 65)
DESCRIPTION_RANGE = (50, 160)
THIN_PAGE_WORDS = 150
FAST_MS, SLOW_MS = 1000, 2500
LARGE_HTML_BYTES = 500_000
MANY_SCRIPTS = 30
BUSINESS_SCHEMA = re.compile(
    r"organization|business|store|restaurant|hotel|agency|service|corporation", re.I
)
MAX_EVIDENCE_PAGES = 8


def _words(text):
    return len((text or "").split())


def _social_networks(page):
    networks = set()
    for link in page.links or []:
        host = (urlsplit(link.get("url", "")).hostname or "").lower().removeprefix("www.")
        for social_host, name in SOCIAL_HOSTS.items():
            if host == social_host or host.endswith("." + social_host):
                networks.add(name)
    return networks


def _has_phone(page):
    tech = page.technical or {}
    if tech.get("tel_links"):
        return True
    return any(pattern.search(page.text or "") for pattern in PHONE_PATTERNS)


def _has_email(page):
    tech = page.technical or {}
    return bool(
        tech.get("mailto_links") or tech.get("emails_in_page") or tech.get("protected_emails")
        or EMAIL_PATTERN.search(page.text or "")
    )


class _Audit:
    def __init__(self, pages, refs):
        self.pages = pages
        self.refs = refs
        self.checks = []

    def add(self, category, status, title, detail, pages=()):
        self.checks.append({
            "ref": f"C{len(self.checks) + 1}",
            "category": category,
            "status": status,
            "title": title,
            "detail": detail,
            "pages": [self.refs[page.pk] for page in list(pages)[:MAX_EVIDENCE_PAGES]],
        })

    def pass_or_fail(self, category, failing, *, good_title, good_detail, bad_title, bad_detail,
                     bad_status=PROBLEM):
        """Add a passed check when nothing fails, otherwise a warning or problem.
        `bad_detail` may use {count} and {total}."""
        if not failing:
            self.add(category, GOOD, good_title, good_detail)
        else:
            self.add(category, bad_status, bad_title,
                     bad_detail.format(count=len(failing), total=len(self.pages)), failing)


def _seo_checks(audit):
    pages = audit.pages
    audit.pass_or_fail(
        "seo", [p for p in pages if not p.title],
        good_title="Every page has a title",
        good_detail="Page titles are what search engines show as the clickable headline.",
        bad_title="Pages without a title",
        bad_detail="{count} of {total} pages have no title, so search engines must guess what to show.")

    audit.pass_or_fail(
        "seo", [p for p in pages if p.title and not TITLE_RANGE[0] <= len(p.title) <= TITLE_RANGE[1]],
        good_title="Page titles have a good length",
        good_detail=f"All titles are between {TITLE_RANGE[0]} and {TITLE_RANGE[1]} characters.",
        bad_title="Some page titles are too short or too long",
        bad_detail=f"{{count}} of {{total}} titles are shorter than {TITLE_RANGE[0]} or longer than "
                   f"{TITLE_RANGE[1]} characters, so search results may cut them off or show too little.",
        bad_status=WARNING)

    titles = Counter(p.title.strip().lower() for p in pages if p.title)
    audit.pass_or_fail(
        "seo", [p for p in pages if p.title and titles[p.title.strip().lower()] > 1],
        good_title="Every page has its own title",
        good_detail="No two analyzed pages share the same title.",
        bad_title="Several pages share the same title",
        bad_detail="{count} pages share a title with another page, so search engines cannot tell them apart.",
        bad_status=WARNING)

    missing_desc = [p for p in pages if not p.meta_description]
    if not missing_desc:
        audit.add("seo", GOOD, "Every page has a search description",
                  "Each page has a meta description, the short text shown under the title in search results.")
    else:
        status = PROBLEM if len(missing_desc) * 2 > len(pages) else WARNING
        audit.add("seo", status, "Pages are missing a search description",
                  f"{len(missing_desc)} of {len(pages)} pages have no meta description, so search "
                  "engines pick random text from the page to show under the title.", missing_desc)

    odd_desc = [p for p in pages if p.meta_description
                and not DESCRIPTION_RANGE[0] <= len(p.meta_description) <= DESCRIPTION_RANGE[1]]
    if odd_desc:
        audit.add("seo", WARNING, "Some search descriptions are too short or too long",
                  f"{len(odd_desc)} descriptions are outside {DESCRIPTION_RANGE[0]} to "
                  f"{DESCRIPTION_RANGE[1]} characters.", odd_desc)

    no_h1 = [p for p in pages if (p.technical or {}).get("h1_count", 1) == 0]
    many_h1 = [p for p in pages if (p.technical or {}).get("h1_count", 1) > 1]
    if not no_h1 and not many_h1:
        audit.add("seo", GOOD, "Every page has one main heading",
                  "Each page has exactly one H1 heading that tells visitors and search engines its topic.")
    if no_h1:
        audit.add("seo", PROBLEM, "Pages without a main heading",
                  f"{len(no_h1)} of {len(pages)} pages have no H1 heading.", no_h1)
    if many_h1:
        audit.add("seo", WARNING, "Pages with more than one main heading",
                  f"{len(many_h1)} pages have several H1 headings, which blurs their main topic.", many_h1)

    audit.pass_or_fail(
        "seo", [p for p in pages if not p.canonical_url],
        good_title="Pages declare their preferred address",
        good_detail="Each page has a canonical link, which prevents duplicate listings in search results.",
        bad_title="Pages do not declare their preferred address",
        bad_detail="{count} of {total} pages have no canonical link, so copies of a page (with and "
                   "without www, or with tracking codes) may compete in search results.",
        bad_status=WARNING)

    business_schema = [
        p for p in pages if any(BUSINESS_SCHEMA.search(t) for t in p.structured_types)
    ]
    if business_schema:
        audit.add("seo", GOOD, "Business details are marked up for search engines",
                  "Structured data (" + ", ".join(sorted({t for p in business_schema for t in p.structured_types}))
                  + ") lets Google show the business name, contacts and more in search results.",
                  business_schema)
    else:
        audit.add("seo", WARNING, "No business markup for search engines",
                  "No page has structured data describing the business (for example Organization "
                  "or LocalBusiness), which helps Google show rich results and map listings.")

    audit.pass_or_fail(
        "seo", [p for p in pages if not p.language],
        good_title="Pages declare their language",
        good_detail="Every page states its language, which helps search engines serve the right audience.",
        bad_title="Pages do not declare their language",
        bad_detail="{count} of {total} pages do not state their language.",
        bad_status=WARNING)

    noindex = [p for p in pages if "noindex" in (p.technical or {}).get("robots", "")]
    if noindex:
        audit.add("seo", PROBLEM, "Pages ask search engines not to list them",
                  f"{len(noindex)} pages carry a 'noindex' instruction, so they will not appear in "
                  "search results.", noindex)


def _mobile_speed_checks(audit):
    pages = audit.pages
    measured = [p for p in pages if "viewport" in (p.technical or {})]
    if measured:
        audit.pass_or_fail(
            "mobile_speed",
            [p for p in measured if "width=device-width" not in
             (p.technical["viewport"] or "").replace(" ", "").lower()],
            good_title="Pages are set up for mobile screens",
            good_detail="Every page has a mobile viewport tag, so phones show it at the right size.",
            bad_title="Pages are not set up for mobile screens",
            bad_detail="{count} of {total} pages have no mobile viewport tag, so phones may show "
                       "them shrunk and hard to read.")

    timed = [p for p in pages if isinstance((p.technical or {}).get("load_ms"), int)]
    if timed:
        average = round(mean(p.technical["load_ms"] for p in timed))
        slow = [p for p in timed if p.technical["load_ms"] > SLOW_MS]
        detail = (f"The page HTML took {average} ms on average to download from our server. "
                  "This is the server response only, not the full page with images.")
        if average <= FAST_MS and not slow:
            audit.add("mobile_speed", GOOD, "The server answers quickly", detail)
        elif average <= SLOW_MS:
            audit.add("mobile_speed", WARNING, "The server answers slowly", detail, slow)
        else:
            audit.add("mobile_speed", PROBLEM, "The server answers very slowly", detail, slow)

    sized = [p for p in pages if isinstance((p.technical or {}).get("html_bytes"), int)]
    large = [p for p in sized if p.technical["html_bytes"] > LARGE_HTML_BYTES]
    if large:
        audit.add("mobile_speed", WARNING, "Some pages are heavy",
                  f"{len(large)} pages have more than {LARGE_HTML_BYTES // 1000} KB of HTML alone, "
                  "which is slow on mobile data.", large)

    script_heavy = [p for p in pages if (p.technical or {}).get("scripts", 0) > MANY_SCRIPTS]
    if script_heavy:
        audit.add("mobile_speed", WARNING, "Many scripts load on some pages",
                  f"{len(script_heavy)} pages load more than {MANY_SCRIPTS} script files, which "
                  "slows pages down on phones.", script_heavy)


def _content_checks(audit, failed):
    pages = audit.pages
    thin = [p for p in pages if _words(p.text) < THIN_PAGE_WORDS]
    if not thin:
        audit.add("content", GOOD, "Pages have substantial text",
                  f"Every analyzed page has at least {THIN_PAGE_WORDS} words of visible text.")
    else:
        status = PROBLEM if len(thin) * 2 > len(pages) else WARNING
        audit.add("content", status, "Some pages have very little text",
                  f"{len(thin)} of {len(pages)} pages have fewer than {THIN_PAGE_WORDS} words, which "
                  "gives visitors and search engines little to go on.", thin)

    if failed:
        audit.add("content", PROBLEM, "Some pages could not be opened",
                  f"{len(failed)} pages failed to load during the analysis (for example broken "
                  "links or server errors). Visitors may hit the same errors.")


def _trust_checks(audit):
    pages = audit.pages
    audit.pass_or_fail(
        "trust",
        [p for p in pages if (p.technical or {}).get("https") is False or urlsplit(p.url).scheme != "https"],
        good_title="The website uses a secure connection (HTTPS)",
        good_detail="Browsers show the site as secure.",
        bad_title="Parts of the website are not secure (no HTTPS)",
        bad_detail="{count} pages are served without HTTPS, so browsers mark them 'Not secure'.")

    phone_pages = [p for p in pages if _has_phone(p)]
    if phone_pages:
        audit.add("trust", GOOD, "A phone number is easy to find",
                  f"A phone number appears on {len(phone_pages)} of {len(pages)} pages.", phone_pages)
    else:
        audit.add("trust", PROBLEM, "No phone number found",
                  "None of the analyzed pages shows a phone number, so ready-to-buy visitors cannot call.")

    whatsapp = [p for p in pages if (p.technical or {}).get("whatsapp_links")
                or "WhatsApp" in _social_networks(p)]
    if whatsapp:
        audit.add("trust", GOOD, "Visitors can start a WhatsApp chat",
                  f"A WhatsApp link appears on {len(whatsapp)} of {len(pages)} pages.", whatsapp)
    else:
        audit.add("trust", WARNING, "No WhatsApp link",
                  "No page links to a WhatsApp chat, the contact channel many customers prefer.")

    email_pages = [p for p in pages if _has_email(p)]
    if email_pages:
        audit.add("trust", GOOD, "An email address is shown",
                  f"An email address appears on {len(email_pages)} of {len(pages)} pages.", email_pages)
    else:
        audit.add("trust", WARNING, "No email address found",
                  "None of the analyzed pages shows an email address.")

    form_pages = [p for p in pages if (p.technical or {}).get("forms")]
    if any("forms" in (p.technical or {}) for p in pages):
        if form_pages:
            audit.add("trust", GOOD, "Visitors can send a message through a form",
                      f"{len(form_pages)} pages have a form (for example contact, booking or newsletter).",
                      form_pages)
        else:
            audit.add("trust", WARNING, "No contact or enquiry form",
                      "No analyzed page has a form, so visitors must leave the site to get in touch.")


def _sharing_checks(audit):
    pages = audit.pages
    home = pages[0] if pages else None
    networks = sorted({name for p in pages for name in _social_networks(p)} - {"WhatsApp"})
    if networks:
        audit.add("sharing", GOOD, "Social media pages are linked",
                  "The website links to: " + ", ".join(networks) + ".")
    else:
        audit.add("sharing", WARNING, "No social media links",
                  "No page links to the business's social media accounts.")

    if home is not None:
        og = home.open_graph or {}
        missing = [name for name in ("title", "description", "image") if not og.get(name)]
        if not missing:
            audit.add("sharing", GOOD, "Link previews are set up",
                      "When the home page is shared on WhatsApp or Facebook, it shows a title, "
                      "description and image.", [home])
        else:
            status = PROBLEM if "image" in missing else WARNING
            audit.add("sharing", status, "Link previews are incomplete",
                      "When the home page is shared on WhatsApp or Facebook, the preview has no "
                      + " or ".join(missing) + ".", [home])

    if any("favicon" in (p.technical or {}) for p in pages):
        if any((p.technical or {}).get("favicon") for p in pages):
            audit.add("sharing", GOOD, "The website has its own browser icon",
                      "A favicon shows the brand in browser tabs and bookmarks.")
        else:
            audit.add("sharing", WARNING, "No browser icon (favicon)",
                      "Browser tabs and bookmarks show a blank icon instead of the brand.")


def _media_checks(audit):
    pages = audit.pages
    images = [(p, image) for p in pages for image in (p.images or [])]
    if not images:
        audit.add("media", WARNING, "No content images found",
                  "The analyzed pages show no photos or pictures of the business's work.")
        return
    missing_alt = [p for p, image in images if not image.get("alt")]
    with_alt = len(images) - len(missing_alt)
    share = round(100 * with_alt / len(images))
    # Both groups are spelled out, so a reader (or the AI) cannot swap them.
    detail = (f"{with_alt} of the {len(images)} images found ({share}%) have a text description "
              f"(alt text), used by screen readers and image search; {len(missing_alt)} "
              f"({100 - share}%) have none.")
    if share >= 80:
        audit.add("media", GOOD, "Images have descriptions", detail)
    else:
        status = WARNING if share >= 50 else PROBLEM
        affected = list(dict.fromkeys(missing_alt))
        audit.add("media", status, "Many images have no description", detail, affected)


def build_audit(analysis):
    """Return the audit of a finished analysis as a JSON-serializable dict."""
    all_pages = list(analysis.pages.all())
    pages = [p for p in all_pages if p.status == "success"]
    failed = [p for p in all_pages if p.status == "failed"]
    refs = {page.pk: f"P{index}" for index, page in enumerate(pages, start=1)}
    audit = _Audit(pages, refs)
    if pages:
        _seo_checks(audit)
        _mobile_speed_checks(audit)
        _content_checks(audit, failed)
        _trust_checks(audit)
        _sharing_checks(audit)
        _media_checks(audit)

    categories = []
    for key, label in CATEGORIES:
        checks = [c for c in audit.checks if c["category"] == key]
        score = round(100 * mean(STATUS_POINTS[c["status"]] for c in checks)) if checks else None
        categories.append({
            "key": key, "label": label, "score": score,
            "good": sum(c["status"] == GOOD for c in checks),
            "warnings": sum(c["status"] == WARNING for c in checks),
            "problems": sum(c["status"] == PROBLEM for c in checks),
        })
    scored = [c["score"] for c in categories if c["score"] is not None]
    timed = [p.technical["load_ms"] for p in pages if isinstance((p.technical or {}).get("load_ms"), int)]

    return {
        "version": AUDIT_VERSION,
        "overall_score": round(mean(scored)) if scored else None,
        "categories": categories,
        "checks": audit.checks,
        "pages": [
            {"ref": refs[p.pk], "url": p.url, "title": p.title, "words": _words(p.text),
             "images": len(p.images or []), "position": p.position}
            for p in pages
        ],
        "stats": {
            "pages_analyzed": len(pages),
            "pages_failed": len(failed),
            "words": sum(_words(p.text) for p in pages),
            "images": sum(len(p.images or []) for p in pages),
            "images_without_alt": sum(
                1 for p in pages for image in (p.images or []) if not image.get("alt")),
            "languages": sorted({p.language for p in pages if p.language}),
            "average_load_ms": round(mean(timed)) if timed else None,
            "social_networks": sorted({n for p in pages for n in _social_networks(p)}),
        },
    }
