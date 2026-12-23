"""A small, polite crawler for one business website.

The crawler reads robots.txt, fetches the start page, then follows the most
relevant internal links (about, services, products, contact, ...) up to a
page limit. It reports every page it attempted, including failures and pages
skipped because robots.txt disallows them, so users can see exactly what was
and was not analyzed.
"""

import heapq
import time
from dataclasses import dataclass, field
from urllib import robotparser
from urllib.parse import urlsplit, urlunsplit

from .extract import extract_page, is_probably_page
from .fetch import FetchError, safe_fetch
from .url_safety import UnsafeURLError

ROBOTS_USER_AGENT = "JamiiTekStudioBot"
ROBOTS_CONTENT_TYPES = frozenset({"text/plain", "text/html", "application/octet-stream", ""})
MAX_ROBOTS_BYTES = 500_000
MAX_CRAWL_DELAY = 10.0

# Words in a link's path or text that suggest a page useful for marketing,
# in English and Kiswahili. Higher scores are crawled first.
RELEVANCE_KEYWORDS = {
    3: ["about", "kuhusu", "services", "service", "huduma", "products", "product",
        "bidhaa", "shop", "duka", "store", "menu", "pricing", "prices", "bei"],
    2: ["contact", "mawasiliano", "wasiliana", "rooms", "tours", "safari", "packages",
        "courses", "programs", "portfolio", "solutions", "features", "offers", "catalog",
        "projects", "work", "kazi", "templates"],
    1: ["team", "timu", "gallery", "picha", "faq", "location", "mahali", "booking", "events"],
}
LOW_VALUE_KEYWORDS = ["login", "signin", "register", "cart", "checkout", "account", "privacy",
                      "terms", "cookie", "wp-admin", "feed", "tag/", "author/", "search"]

# Query parameters that pick a different page (WordPress ids, product pages).
# Any other query string (?subject=..., ?utm_source=...) is the same page.
PAGE_QUERY_KEYS = frozenset({"p", "page_id", "id", "product", "cat", "category", "lang"})

# Paths starting with one of these are usually a translation of a page in the
# site's main language: worth reading only after the untranslated pages.
LANGUAGE_PREFIXES = frozenset({
    "sw", "en", "fr", "de", "es", "pt", "ar", "zh", "it", "nl", "ru", "hi", "ja",
})

# Links in the site's main menu are the pages its owner thinks matter most.
NAV_BONUS = 2


@dataclass
class CrawledPage:
    url: str
    status: str  # "success", "failed" or "skipped"
    http_status: int = None
    info: object = None
    error_code: str = ""
    error_message: str = ""
    depth: int = 0


@dataclass
class CrawlResult:
    pages: list = field(default_factory=list)
    stopped_reason: str = ""

    @property
    def succeeded(self):
        return [page for page in self.pages if page.status == "success"]


def _origin(url):
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, "", "", ""))


def _same_site(host, allowed_hosts):
    host = (host or "").lower()
    bare = host[4:] if host.startswith("www.") else host
    return bare in allowed_hosts


def _site_key(host):
    host = (host or "").lower()
    return host[4:] if host.startswith("www.") else host


def link_score(url, text, nav=False):
    haystack = (urlsplit(url).path + " " + (text or "")).lower()
    if any(word in haystack or word in url.lower() for word in LOW_VALUE_KEYWORDS):
        return -1
    score = 0
    for value, words in RELEVANCE_KEYWORDS.items():
        if any(word in haystack for word in words):
            score = value
            break
    return score + (NAV_BONUS if nav else 0)


def page_key(url):
    """Identify a page regardless of query strings that do not change it."""
    parts = urlsplit(url)
    query = "&".join(
        pair for pair in parts.query.split("&")
        if pair and pair.split("=", 1)[0].lower() in PAGE_QUERY_KEYS
    )
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme, _site_key(parts.hostname), path, query, ""))


def without_extra_query(url):
    parts = urlsplit(url)
    query = "&".join(
        pair for pair in parts.query.split("&")
        if pair and pair.split("=", 1)[0].lower() in PAGE_QUERY_KEYS
    )
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, ""))


def _first_segment(url):
    segments = [part for part in urlsplit(url).path.split("/") if part]
    return segments[0].lower() if segments else ""


def _language_prefix(url):
    segment = _first_segment(url)
    return segment if segment in LANGUAGE_PREFIXES else ""


class RobotsCache:
    """Fetches and caches robots.txt per origin, following RFC 9309."""

    def __init__(self, fetch):
        self.fetch = fetch
        self.parsers = {}
        # origin -> (code, message) when robots.txt could not be read.
        self.problems = {}

    def get(self, url):
        origin = _origin(url)
        if origin not in self.parsers:
            self.parsers[origin] = self._load(origin)
        return self.parsers[origin]

    def problem(self, url):
        """Return (code, message) if the site's robots.txt could not be read, else None."""
        self.get(url)
        return self.problems.get(_origin(url))

    def _load(self, origin):
        parser = robotparser.RobotFileParser()
        try:
            result = self.fetch(
                origin + "/robots.txt",
                allowed_content_types=ROBOTS_CONTENT_TYPES,
                max_bytes=MAX_ROBOTS_BYTES,
            )
        except (FetchError, UnsafeURLError) as exc:
            # RFC 9309: if robots.txt is unreachable, assume crawling is not
            # allowed. Usually the whole site is unreachable, so report that.
            parser.disallow_all = True
            self.problems[origin] = (exc.code, exc.message)
            return parser
        if 400 <= result.status < 500:
            parser.allow_all = True
        elif result.status >= 500:
            parser.disallow_all = True
            self.problems[origin] = (
                "server_error",
                "The website is having technical problems right now, so we did not read it. "
                "Please try again later.",
            )
        else:
            text = result.body.decode(result.charset or "utf-8", errors="replace")
            parser.parse(text.splitlines())
        return parser

    def allowed(self, url):
        return self.get(url).can_fetch(ROBOTS_USER_AGENT, url)

    def crawl_delay(self, url):
        delay = self.get(url).crawl_delay(ROBOTS_USER_AGENT)
        return min(float(delay), MAX_CRAWL_DELAY) if delay else None


def crawl(
    start_url,
    *,
    fetch=safe_fetch,
    max_pages=8,
    max_depth=2,
    min_delay=1.0,
    time_budget=120.0,
    sleep=time.sleep,
    clock=time.monotonic,
    on_page=None,
):
    """Crawl one website starting at start_url and return a CrawlResult.

    `fetch` must behave like safe_fetch (every call is SSRF-checked).
    `on_page` is called with each CrawledPage as soon as it is known, so
    callers can save progress.
    """
    result = CrawlResult()
    robots = RobotsCache(fetch)
    deadline = clock() + time_budget
    allowed_hosts = {_site_key(urlsplit(start_url).hostname)}
    seen = set()  # page_key() of every page queued or fetched
    queue = []  # (negative score, order, url, depth)
    order = 0
    last_request_at = None
    start_language = _language_prefix(start_url)
    # How many queued pages share a first path segment, so one section
    # (/services/a, /services/b, ...) cannot use up the whole page limit.
    section_counts = {}

    def record(page):
        result.pages.append(page)
        if on_page:
            on_page(page)

    def enqueue(url, text, depth, nav=False):
        nonlocal order
        url = without_extra_query(url)
        key = page_key(url)
        if key in seen or not is_probably_page(url):
            return
        if not _same_site(urlsplit(url).hostname, allowed_hosts):
            return
        score = link_score(url, text, nav=nav)
        if score < 0:
            return
        language = _language_prefix(url)
        if language and language != start_language:
            score -= 2
        section = _first_segment(url)
        if section:
            score -= section_counts.get(section, 0)
            section_counts[section] = section_counts.get(section, 0) + 1
        seen.add(key)
        order += 1
        heapq.heappush(queue, (-score, order, url, depth))

    seen.add(page_key(start_url))
    heapq.heappush(queue, (-100, 0, start_url, 0))

    while queue:
        fetched_count = sum(1 for page in result.pages if page.status != "skipped")
        if fetched_count >= max_pages:
            result.stopped_reason = "page_limit"
            break
        if clock() >= deadline:
            result.stopped_reason = "time_limit"
            break

        _, _, url, depth = heapq.heappop(queue)

        problem = robots.problem(url)
        if problem:
            code, message = problem
            record(CrawledPage(
                url=url, status="failed", depth=depth, error_code=code, error_message=message,
            ))
            continue

        if not robots.allowed(url):
            record(CrawledPage(
                url=url, status="skipped", depth=depth, error_code="robots",
                error_message="The website's robots.txt asks crawlers not to read this page.",
            ))
            continue

        delay = max(min_delay, robots.crawl_delay(url) or 0)
        if last_request_at is not None:
            wait = last_request_at + delay - clock()
            if wait > 0:
                if clock() + wait >= deadline:
                    result.stopped_reason = "time_limit"
                    break
                sleep(wait)
        last_request_at = clock()

        try:
            response = fetch(url)
            load_ms = max(0, round((clock() - last_request_at) * 1000))
        except (FetchError, UnsafeURLError) as exc:
            record(CrawledPage(
                url=url, status="failed", depth=depth,
                error_code=exc.code, error_message=exc.message,
            ))
            continue

        if not 200 <= response.status < 300:
            record(CrawledPage(
                url=response.url, status="failed", http_status=response.status, depth=depth,
                error_code="http_status",
                error_message=f"The website answered with status {response.status}.",
            ))
            continue

        if depth == 0:
            # A start page that redirects (for example to www. or another
            # domain) defines the site we are analyzing.
            allowed_hosts.add(_site_key(urlsplit(response.url).hostname))
        seen.add(page_key(response.url))

        info = extract_page(response.body, response.url, response.charset)
        info.technical.update({
            "load_ms": load_ms,
            "html_bytes": len(response.body),
            "redirects": len(getattr(response, "redirects", ()) or ()),
            "https": urlsplit(response.url).scheme == "https",
        })
        record(CrawledPage(
            url=response.url, status="success", http_status=response.status,
            info=info, depth=depth,
        ))

        if depth < max_depth:
            for link in info.links:
                enqueue(link["url"], link["text"], depth + 1, nav=link.get("nav", False))

    return result
