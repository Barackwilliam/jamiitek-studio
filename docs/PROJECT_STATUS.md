# Project Status — JamiiTek AI Marketing Studio

**Project:** JamiiTek AI Marketing Studio  
**Document:** Project Status and Progress Tracking  
**Version:** 1.1  
**Last Updated:** 2026-12-29  
**Overall Status:** Planning and Documentation  
**Budget constraint:** Zero budget (see `docs/DECISIONS.md`, DEC-016)

---

## 1. Purpose

This document tracks the verified implementation status of JamiiTek AI Marketing Studio.

It provides a shared reference for developers, AI coding assistants, testers, and project stakeholders so that work can continue consistently across different sessions and tools.

The purpose is to prevent:

- Repeating work that has already been completed.
- Assuming planned features are already implemented.
- Claiming tests passed when they were never run.
- Losing track of known problems and unfinished work.
- Making architectural changes without understanding existing decisions.
- Creating conflicting implementations of the same feature.

## 2. Current Project State

The product vision, initial requirements, and proposed architecture have been documented. Phases 1 to 5 are implemented and verified with automated tests, a local test website and a local stand-in for the AI service: Django foundation, accounts and projects, secure website analysis for HTML websites, a reviewable business profile, AI-written concepts and scripts based only on confirmed facts, a private image library with poster generation, and MP4 videos made from approved scripts. Analysis has been tried against a real public website (4.10). AI writing, including the full website report (4.11), has not yet been tried with a real provider, and Supabase Storage has not yet been tried with a real bucket. AI images, narration and video do not exist yet.

As of 2026-10-27, all planned documentation files exist and have been reviewed together for consistency:

| Document | Status |
|---|---|
| `AI_PROJECT_GUIDE.md` | Written; reviewed for consistency |
| `PROJECT_MASTER.md` | Written; reviewed for consistency |
| `AGENTS.md` | Written; reviewed for consistency |
| `README.md` | Written; reviewed for consistency |
| `docs/PROJECT_REQUIREMENTS.md` | Written; reviewed for consistency |
| `docs/ARCHITECTURE.md` | Written; reviewed for consistency |
| `docs/PROJECT_STATUS.md` | Written; this document |
| `docs/DECISIONS.md` | Written; reviewed for consistency |
| `docs/TASKS.md` | Written; reviewed for consistency |
| `docs/TESTING.md` | Written; reviewed for consistency |

**Important:** The code is on GitHub at `Barackwilliam/jamiitek-studio` (private). GitHub Actions jobs fail before any step runs, which points to an account-level setting or billing restriction rather than the code; the owner needs to read the job annotation (see section 5.1). A first deployment runs on Render's free plan at `https://jamiitek-studio.onrender.com` from the branch `claude/render-free-deploy` (section 4.9); it still uses a temporary SQLite database inside the container, so its data is lost on every restart, and no Supabase project has been connected yet.

### 2.1 Key decisions recorded so far

- **Zero budget (DEC-016):** The project must be built using only free and open-source software and free service tiers until this decision is revised.
- The first video workflow is recommended to animate authentic website assets with captions, with narration optional, because free narration and AI footage suitable for commercial use have not been verified.

## 3. Feature Implementation Status

Use the following status definitions consistently:

- **Not Started:** Implementation has not begun.
- **In Progress:** Work has begun but the acceptance criteria are not yet satisfied.
- **Implemented — Unverified:** Code exists, but sufficient verification has not been completed.
- **Implemented — Verified:** Implementation exists and the relevant verification has passed.
- **Blocked:** Progress depends on resolving a documented issue.
- **Deferred:** Intentionally postponed.
- **Needs Review:** Existing behavior or implementation requires inspection.

### Current Feature Register

| Feature | Status | Evidence or Notes |
|---|---|---|
| Product requirements | In Progress | Specification written (v1.1); open decisions remain |
| Technical architecture | In Progress | Proposed architecture written (v1.1), including zero-budget tooling candidates |
| Testing strategy | In Progress | `docs/TESTING.md` written; foundational tests exist |
| Repository creation | Implemented — Verified | `Barackwilliam/jamiitek-studio` on GitHub |
| Django application foundation | Implemented — Verified | See section 4.1 |
| Home page | Implemented — Verified | `/`; states honestly that no features are available yet |
| Health check | Implemented — Verified | `/health/`; database check, 503 on failure, no internal details |
| Continuous integration | Blocked | Workflow exists (SQLite and PostgreSQL jobs); GitHub stops the jobs before any step runs (see section 5.1) |
| User accounts | Implemented — Verified | Sign up, log in, log out (POST only), using Django authentication |
| PostgreSQL / Supabase support | Implemented — Verified | `DATABASE_URL`; local PostgreSQL 16 and a real Supabase project on Render (section 4.9) |
| Row level security for Supabase | Implemented — Verified | See section 4.2 |
| Project and user management | Implemented — Verified | Create, view, edit, delete; each user sees only their own projects |
| Secure URL validation | Implemented — Verified | `apps/website_analyzer/url_safety.py`; used when saving a project |
| Safe page fetching | Implemented — Verified | `apps/website_analyzer/fetch.py`; used by the crawler |
| Manual business details (FR-02A) | Implemented — Verified | A project can be saved without a website |
| Website analysis (HTML sites) | Implemented — Verified locally | Crawler, extraction, robots.txt, background worker and results page; see section 4.3 |
| JavaScript website analysis | Deferred | DEC-019 |
| Business profile extraction and review | Implemented — Verified locally | See section 4.4 |
| Source-grounded marketing scripts | Implemented — Verified locally | See section 4.5 |
| AI provider integration | Implemented — Unverified with a real provider | OpenAI-compatible adapter (DEC-021); tested with mocks and a local stand-in server |
| Image library (uploads and website images) | Implemented — Verified locally | See section 4.6 |
| Posters | Implemented — Verified locally | Template-based, no AI; see section 4.6 |
| AI image generation | Deferred | DEC-022 |
| Supabase Storage | Implemented — Verified | Private bucket on a real Supabase project; an uploaded logo was stored and shown (section 4.9) |
| Speech and audio generation | Partial | User-uploaded music and voice-over supported; AI narration not available (OPEN-014) |
| Video rendering | Implemented — Verified locally | See section 4.7 |
| Editing and preview | Not Started | Requirements documented |
| MP4 export | Implemented — Verified locally | Download from the video page |
| Project history and persistence | Not Started | Data architecture proposed |
| Automated tests | In Progress | 309 tests passing on SQLite (304 also on PostgreSQL 16 before DEC-025) |
| Login and sign-up rate limiting | Implemented — Verified | See section 4.8 |
| Content-Security-Policy | Implemented — Verified | See section 4.8 |
| Worker health monitoring | Implemented — Verified | `/health/` and admin |
| Script version history | Implemented — Verified | Restore requires new approval |
| Production deployment | In Progress | Render free plan, Docker, worker in the web container (DEC-025); home, sign-up page, static files, database and worker checked online; data not yet persistent (needs Supabase); see section 4.9 |

Update these statuses as soon as code is written and verified.

## 4. Verified Development Evidence

Every meaningful status update should be supported by evidence.

Examples of acceptable evidence include:

- A repository path containing the relevant implementation.
- A successful test run with the command and result recorded.
- A verified database migration.
- A reproducible manual test.
- A generated media file that has been checked for validity.
- A deployment check with a recorded result.
- A confirmed provider integration using a controlled test.

Statements such as "the feature should work," "the code looks correct," or "the AI generated the implementation" are not sufficient proof that a feature works.

For every important verification, record:

1. Feature or requirement tested.
2. Date of verification.
3. Test method or command.
4. Actual result.
5. Known limitations.
6. Relevant commit or file references, where available.

### 4.1 Verification record: Phase 1 foundation

**Date:** 2026-10-27  
**Environment:** Linux, Python 3.13.17, Django 5.2.18, python-dotenv 1.2.4  
**Files:** `manage.py`, `config/`, `apps/core/`, `templates/`, `static/`, `requirements.txt`, `.env.example`, `.github/workflows/tests.yml`

| Check | Command or method | Result |
|---|---|---|
| System checks | `python manage.py check` | Passed: no issues |
| Missing migrations | `python manage.py makemigrations --check --dry-run` | Passed: no changes detected |
| Automated tests | `python manage.py test` | Passed: 17 tests |
| Production settings | Test runs `check --deploy` with debug off | Passed. Only W005 (HSTS for subdomains) and W021 (HSTS preload) remain; both are deliberate opt-ins that depend on the real domain |
| Regression detection | `check --deploy` with HSTS disabled | Reports W004, which the test would treat as a failure |
| Missing secret key | Test starts Django with debug off and no key | Refused to start, as intended |
| Manual server test | `runserver` with `.env` copied from `.env.example`, then HTTP requests | `/` 200, `/health/` 200 with `no-store`, CSS 200, unknown URL 404, POST to `/health/` 403 (CSRF) |
| Layout | Playwright screenshots at 375px (light) and 1280px (dark) | No horizontal scrolling; content readable |
| Git hygiene | `git status --ignored` | `.env` and `db.sqlite3` are ignored |

**Known limitations:**
- Not yet verified on Windows.
- No Kiswahili translations exist yet; the template text is marked for translation.

### 4.2 Verification record: Phase 2 (accounts, projects, URL safety, Supabase support)

**Date:** 2026-10-27  
**Environment:** Linux, Python 3.13.17, Django 5.2.18, psycopg 3.3.6, dj-database-url 3.1.2, PostgreSQL 16

| Check | Command or method | Result |
|---|---|---|
| Automated tests on SQLite | `python manage.py test` | Passed: 84 tests (1 PostgreSQL-only test file skipped) |
| Automated tests on PostgreSQL 16 | Same command with `DATABASE_URL` pointing to a local PostgreSQL 16 server, connecting as a non-superuser role | Passed: 84 tests (1 SQLite-only test skipped) |
| Missing migrations | `python manage.py makemigrations --check --dry-run` | No changes detected |
| RLS after migrate | `migrate` on PostgreSQL, then counted tables without RLS | 0 of 11 tables without RLS |
| Data API protection | Granted `SELECT` on all tables to an `anon` role (as Supabase does), then queried as `anon` | `anon` read 0 projects, 0 users, 0 sessions while Django read its data normally |
| Negative control | Disabled RLS on the project table and queried as `anon` again | `anon` could read the project, proving the check is meaningful; RLS was then re-enabled |
| SSRF: unsafe addresses | Unit tests with a fake resolver (no real DNS) | Loopback, private, link-local/metadata, carrier-grade NAT, multicast, reserved, IPv6 equivalents, IPv4-mapped, 6to4 and NAT64 forms, decimal/hex/octal IPv4 forms, credentials in URLs, non-HTTP schemes and blocked hostnames are rejected |
| SSRF: redirects and rebinding | Local test server | Every redirect hop is revalidated; redirects to private hosts, cloud metadata and `file:` are blocked before connecting; the hostname is resolved once per hop and the connection uses the validated address |
| Fetch limits | Local test server | Timeouts, oversized responses (declared and streamed), compressed responses, non-HTML content, redirect loops and too many redirects are all refused with clear errors |
| Ownership | View tests | Another user's project returns 404 on view, edit and delete; edits and deletes of it have no effect |
| Browser flow | Playwright at 375 px: sign up, submit `http://169.254.169.254/latest/meta-data/`, then save with business details only | Metadata address rejected with a clear message; project saved; no horizontal scrolling |

**Defect found and fixed during verification:** an IP address typed directly into the URL was checked through the DNS resolver rather than on its own. With the real resolver this was still blocked, but the check now validates IP literals directly so it cannot depend on resolver behaviour. A regression test covers it.

**Known limitations:**
- Not yet tested against a real Supabase project (no connection string available in this environment).
- Login has no rate limiting yet (brute-force protection is still needed before public launch).
- Email addresses are not collected, so password reset is not available yet.
- Supabase Storage is decided but not implemented.

### 4.3 Verification record: Phase 3 (website analysis)

**Date:** 2026-10-28  
**Environment:** Linux, Python 3.13.17, Django 5.2.18, beautifulsoup4 4.15.0, PostgreSQL 16

| Check | Command or method | Result |
|---|---|---|
| Automated tests | `python manage.py test` on SQLite and on PostgreSQL 16 | Passed: 142 tests on each |
| Extraction | Unit tests on the fixture site and malformed HTML | Title, description, language, canonical, Open Graph, headings, main text (without scripts, styles, navigation or footer), images (no inline data), links (no mailto or nofollow) and JSON-LD extracted; broken HTML and invalid JSON-LD handled |
| Crawling | Unit tests with a fake fetcher, plus an end-to-end test with the real `safe_fetch` against a local server | Relevant pages first; external, file and low-value links skipped; duplicates fetched once; page, depth and time limits enforced; robots.txt honoured; failed pages recorded while the crawl continues |
| Jobs | Unit tests | One active analysis per project (also enforced by a database constraint); a worker claims each job once; interrupted jobs are marked failed; crashes are recorded without internal details |
| Full workflow | Fixture site served locally, analysis run through the worker code path, results viewed in a browser at 375 px | Result "partial": 4 of 5 pages analyzed, the missing page shown as HTTP 404, the robots-disallowed page shown as skipped; no horizontal scrolling; no images from the analyzed site are loaded |
| Real websites | Worker run against `https://example.com/` and `https://www.python.org/` | Not possible here: the development container has no direct DNS access. This exposed a defect, now fixed: an unreachable site was reported as a robots.txt refusal. It is now reported as unreachable, with a regression test |

**Known limitations:**
- Not yet tried against real public websites (needs the owner's computer or a deployed environment).
- JavaScript-only websites will show little or no content (Playwright deferred, DEC-019).
- Sitemaps are not used yet.
- The worker must be started separately (`python manage.py run_analysis_worker`).

### 4.4 Verification record: Phase 4 (business profile)

**Date:** 2026-10-28  
**Environment:** as in section 4.3

| Check | Command or method | Result |
|---|---|---|
| Automated tests | `python manage.py test` on SQLite and on PostgreSQL 16 | Passed: 176 tests on each |
| Suggestions | Unit tests | Business name, description, phone, email, address, opening hours, logo, social profiles, offerings and prices from structured data; description, name, sharing image and theme colour from the home page; phones and emails from page text; offerings from list lines on services pages only; duplicates merged with all evidence; share buttons, invalid colours, failed pages and dates are not suggested |
| No invention | Unit test with page text claiming an award, a certification and prices | No suggestions created |
| User decisions | Unit tests | After re-analysis: confirmed facts kept (and gain new evidence), rejected values not suggested again, user entries untouched, an edited value's original wording not suggested again, unreviewed suggestions replaced |
| Mutation check | Temporarily disabled the preservation logic | 3 tests failed as expected; logic restored |
| Ownership and safety | View tests | Other users' profiles and facts return 404 (including mixing a project ID with another user's fact ID); actions are POST only; website values are HTML-escaped |
| Full workflow | Fixture site analyzed through the worker code path, then the profile page used in a browser at 375 px | 17 sourced suggestions created automatically; confirm and reject worked; conflicting descriptions and logos flagged; no horizontal scrolling |

**Defect found and fixed during testing:** the "update suggestions" action crashed because `_` was used both for translations and as a throwaway variable in the same function.

**Known limitations:**
- Suggestions are rule-based. Businesses whose websites lack structured data will mostly get name, description and contact suggestions; products and services must often be added by hand.
- Prices are suggested only from structured data, never from free text.
- Brand colours come only from the `theme-color` meta tag.
- There is no "confirm all" action, deliberately, so each fact is reviewed.

### 4.5 Verification record: Phase 5 (AI concepts and scripts)

**Date:** 2026-10-28  
**Environment:** as in section 4.3

| Check | Command or method | Result |
|---|---|---|
| Automated tests | `python manage.py test` on SQLite and on PostgreSQL 16 | Passed: 224 tests on each |
| Provider adapter | Unit tests with a fake HTTP opener | Correct request and headers; JSON mode optional; 401/403, 429, 4xx, 5xx, network errors and timeouts mapped to user-safe errors; one retry only for server and network errors; truncated, empty, malformed and oversized answers rejected; API key never logged |
| Grounding | Unit tests | Only confirmed facts reach the prompt (a suggested price and a rejected "award" did not); user notes are labelled as not facts; the system prompt tells the AI to ignore instructions inside data |
| Claim checks | Unit tests | Numbers not in confirmed facts flagged with exact matching ("15" is flagged even if "15000" is a fact); risky phrases flagged in English and Kiswahili with whole-word matching; phrases present in facts not flagged; unknown fact references flagged and removed |
| Failures | Unit tests | Unusable answers retried once then failed cleanly; quota exhaustion and missing configuration explained; brief and earlier drafts kept |
| Ownership | View tests | Other users get 404 on every content page and action; no jobs created |
| Full workflow | Local stand-in for an OpenAI-compatible API, the real worker, and a browser at 375 px | 3 concepts written; script written with "Based on" sources per scene; "bora zaidi" flagged; approval refused until the claim box was ticked, then approved; no horizontal scrolling |

**Defects found and fixed during testing:** numbers from different facts were joined when checking claims; a repeated fact reference was reported as unknown.

**Known limitations:**
- Not tried with Gemini or Groq: no key is available here and the development container cannot reach those services. JSON mode support on Gemini's compatibility endpoint is unverified (it can be turned off).
- Claim checks are word and number rules. They catch common unsupported claims but not every possible one; human approval remains essential.
- Concepts cannot be edited (choose one and edit the script).
- Remaining free quota is not shown.

### 4.6 Verification record: Phase 6 (images and posters)

**Date:** 2026-10-28  
**Environment:** as in section 4.3, plus Pillow 13.0.0 and django-storages 1.14.6

| Check | Command or method | Result |
|---|---|---|
| Automated tests | `python manage.py test` on SQLite and on PostgreSQL 16 | Passed: 258 tests on each |
| Image validation | Unit tests | JPEG, PNG, WebP and GIF accepted; empty files, text, HTML, SVG, PHP disguised as JPEG, truncated JPEG, BMP, too small, too wide and a 90-megapixel decompression bomb rejected; EXIF camera and GPS data removed; orientation applied; large images scaled down |
| Uploads | View tests | Random storage names (a `../../etc/passwd.jpg` upload name is not used); rights confirmation required; size limit enforced |
| Private files | View tests | Files stream only to the owner, with `nosniff` and private caching; other users get 404, including when mixing their project ID with someone else's asset ID; unknown URL variants are not routed |
| Clean-up | View tests | Deleting an image, a poster or a whole project removes the stored files |
| Website images | Unit tests with a fake fetcher | Only images found by the analysis can be imported (a metadata address was dropped); robots.txt honoured; non-images rejected; duplicates detected |
| Posters | Unit tests and visual checks | Exact sizes for 1:1, 9:16 and 16:9; long text shrinks to fit; text contrast at least 8.7:1 even on a pure white photo (measured); button text contrast at least 4.5:1 for any brand colour; claims checked against confirmed facts |
| Full workflow | Browser at 375 px | Photo and logo uploaded; poster made from an approved script with text prefilled; 1080×1080 JPEG displayed and downloadable; no horizontal scrolling |

**Defect found and fixed during development:** in the first poster layout, headline text could sit on bright parts of the photo; the shading now starts just above the measured text block.

**Known limitations:**
- Supabase Storage not tried with a real bucket.
- One poster layout; the logo is always in the top-left corner.
- Images cannot be cropped or edited in the application.

### 4.7 Verification record: Phase 7 (videos)

**Date:** 2026-10-28  
**Environment:** as in section 4.3, plus FFmpeg 6.1.1 (Linux)

| Check | Command or method | Result |
|---|---|---|
| Automated tests | `python manage.py test` on SQLite and on PostgreSQL 16 | Passed: 283 tests on each; render tests make real (tiny) videos with FFmpeg |
| Output checks | Unit tests | Every finished video is checked with FFprobe (MP4, one H.264 stream, exact size, yuv420p, duration within 0.6 s, sound present only when expected) and fully decoded; tests confirm the checks catch a wrong size, missing sound, wrong duration, a half-written file and a non-video file |
| Safety | Unit tests | FFmpeg runs without a shell and never receives user text (text is drawn into images); hostile text such as `'; rm -rf /` renders harmlessly; a missing FFmpeg is reported clearly |
| Audio | Unit tests | M4A, WAV and OGG accepted and re-encoded to AAC without tags; images, text, recordings under 1 s or over 10 minutes rejected |
| Timing | Unit tests | Scene lengths, the total length and voice-over length are checked before queueing |
| Jobs | Unit tests | One render at a time per project; deleted images fall back to the brand colour; failures recorded without internal details; temporary folders removed |
| Ownership | View tests | Other users get 404 on every video and audio page and file; only approved scripts and the user's own images can be used; unfinished videos are not served |
| Full workflow | Browser at 375 px, real worker | 31.5 s portrait video from an approved script: preview 540×960 ready in about 11 s, final 1080×1920 in about 47 s (on this development machine; an 8 GB laptop will be slower); both play in the browser |

**Known limitations:**
- No AI narration (OPEN-014); users can upload their own recording.
- Text is static on screen; motion is a slow zoom and cross-fades.
- The browser player cannot seek before the video has loaded (no HTTP range support yet).
- Not yet tried on Windows.

### 4.8 Verification record: Phase 8 (reliability and security)

**Date:** 2026-10-28  
**Environment:** as in section 4.7

| Check | Command or method | Result |
|---|---|---|
| Automated tests | `python manage.py test` on SQLite and on PostgreSQL 16 | Passed: 304 tests on each |
| Log-in limits | Unit tests | Locked after 5 failures even with the right password; same message for unknown usernames; other users unaffected; 20 attempts across usernames from one address locked; success clears failures; lock expires after 15 minutes; only hashes stored |
| Mutation check | Raised the limits so they could never trigger | 3 rate-limit tests failed as expected; limits restored |
| Sign-up limit | Unit test | 11th attempt from one address in an hour refused with HTTP 429 |
| Security headers | Unit test and browser | Strict CSP without `unsafe-inline`; 15 application pages and the admin pages loaded in a browser with no CSP violations |
| Range requests | Unit tests and browser | Partial content for start, open-ended, suffix and oversized ranges; 416 for impossible ranges; ownership still enforced; seeking to 25 s in a 31.5 s video worked in the browser |
| Worker | Unit tests | An exception in one job type is logged and the worker continues; heartbeat records errors; health shows `not_seen`, `ok` and `stale` |
| Cleanup | Unit tests | Dry run deletes nothing; `--delete` removes old orphan files and the application's own old temporary folders, keeps referenced files, recent files and unrelated folders |
| History and retry | Unit tests | Edits keep the previous version; restore needs new approval; history capped at 20; failed videos can be retried with the same settings |

**Defects found and fixed during testing:**
- The first `cleanup` version matched any temporary folder starting with `jamii-`; a dry run showed it would have deleted an unrelated folder. The application now uses a dedicated `jamiitek-tmp-` prefix.
- `cleanup` could have removed a file saved a moment before its database row; files changed in the last hour are now kept.
- The worker closed database connections inside transactions (seen only on PostgreSQL in tests); it now skips that inside a transaction.

**Known limitations:**
- Rate limits use the connecting address; behind a proxy this must be configured (README; `DJANGO_TRUSTED_PROXY_COUNT` since DEC-025).
- Exports never expire automatically.

### 4.9 Verification record: First deployment on Render (DEC-025)

**Date:** 2026-12-22  
**Environment:** Render free web service `jamiitek-studio` (Docker, Frankfurt), branch `claude/render-free-deploy`; local checks on Linux with Python 3.13 and FFmpeg

| Check | Command or method | Result |
|---|---|---|
| Automated tests | `python manage.py test` (SQLite) | Passed: 309 tests, 3 skipped |
| Migrations | `makemigrations --check --dry-run` | No changes |
| New settings | Unit tests in a separate process | Render's hostname is added to allowed hosts and trusted origins; WhiteNoise storage used with debug off; `/health/` exempt from the HTTPS redirect |
| Client address | Unit tests | With one trusted proxy the rightmost `X-Forwarded-For` entry is used; a visitor-written entry further left is ignored; without the header the direct address is used |
| Start script | `deploy/start.sh` locally with debug off | Migrations ran, worker started, Gunicorn served `/` (200), `/health/` reported database and worker `ok`, CSS served by WhiteNoise (8,268 bytes) |
| Docker image | Render build | Built and started; all migrations applied; Render reported the service live |
| Online health | Browser on `https://jamiitek-studio.onrender.com/health/` | `{"status": "ok", "checks": {"database": "ok", "worker": "ok"}}` |
| Online pages | Browser on the sign-up page | Page and stylesheet load over HTTPS |

**Update 2026-12-23 (owner's own Render and Supabase accounts for the studio):** A second free Render service (Frankfurt, same Docker image and branch) was created on the owner's new Render account and connected to a new free Supabase project in eu-central-1 through the session pooler. On deploy, all migrations ran on Supabase PostgreSQL and the log reported "Enabled row level security on 26 table(s)"; `/health/` reported database and worker `ok`. The owner signed up, created a project and uploaded a logo; the library page showed "Image added to your library." with the thumbnail, and the private Supabase Storage bucket `studio-media` gained a `projects/` folder. This is the first check of `DATABASE_URL` against a real Supabase project and of `STORAGE_S3_*` against a real bucket. An upload without the required fields was refused with "This field is required." as expected.

**Not yet verified online:** signing up, creating a project and a website analysis processed by the worker, because the test account would need a password typed by a person; FFmpeg rendering on the 512 MB instance; real-client addresses in `X-Forwarded-For` on Render. The Docker image could not be built in the development sandbox (Debian package mirrors blocked there), only on Render.

**Known limitations:** Without `DATABASE_URL` and `STORAGE_S3_*`, the database and files are lost whenever the free service restarts, redeploys or sleeps (after 15 minutes without visitors).

### 4.10 Verification record: First real-website analysis and extraction quality fixes

**Date:** 2026-12-24  
**Environment:** Render free service on the owner's account (main branch, Supabase database); local checks on Linux with Python 3.13 (SQLite)

The owner ran the first analysis of a real website online: `https://www.jamiitek.com/`, 8 of 8 pages analyzed, stopped at the page limit. Reading the stored result showed four quality problems, now fixed:

| Problem seen on the real site | Fix | Check |
|---|---|---|
| Sample content hidden from visitors was read as the business's own (demo shops "Duka la Juma", "Serengeti Trails" and "Mama Ntilie Kitchen" inside `aria-hidden` mockups, a fake code snippet) | Elements with `aria-hidden="true"`, `hidden`, `inert` or an inline `display:none` / `visibility:hidden` are dropped before headings, images and text are read. Links are read first, so a collapsed menu still guides the crawler | Unit tests |
| Cloned carousels and marquees repeated text (partner logos, project cards, one testimonial twice) | A block of lines that repeats the block before it is kept once, and so is any line of 40+ characters seen earlier; repeated headings are listed once | Unit tests |
| Page limit spent on near-duplicates (`/contact/?subject=...`, a Kiswahili copy of an English page) while JamiiBot, portfolio, builder and templates pages were skipped | Query strings that do not change the page are ignored (page ids such as `page_id` are kept); paths under a language prefix other than the start page's wait; each extra page from the same first path segment loses priority; links in `<nav>`/`<header>` gain priority; "projects", "work", "kazi" and "templates" count as useful | Unit tests with a fake fetcher |
| Decorative SVG drawings and small icons listed as images | SVGs are kept only when the file name or alt text says "logo"; images 32 px or smaller are skipped | Unit tests |

| Check | Command or method | Result |
|---|---|---|
| Automated tests | `python manage.py test` (SQLite) | Passed: 317 tests, 3 skipped |

**Verified after deployment (2026-12-24):** the owner's jamiitek.com analysis was run again online. The 8 pages chosen were home, services, about, templates, contact (without a query string), website design, JamiiBot and blog; no Kiswahili copy, no hidden code mockup, partners, portfolio and the testimonial each once, no decorative SVGs (15 images). Template preview shops ("Duka la Juma", "Serengeti Trails", "Mama Ntilie") are still read, because they sit in a "Templates" tab that visitors can open; the AI report (4.11) treats such items as examples of the business's work.

### 4.11 Verification record: Full website report (audit and AI report)

**Date:** 2026-12-24  
**Environment:** local checks on Linux with Python 3.13 (SQLite)

Implemented as recorded in DEC-026: per-page technical signals in the crawler, a rule-based audit with category scores shown on every finished analysis, and an AI-written report (`WebsiteReport`, worker job "website report") with an executive summary, strengths, problems, recommendations, opportunities and evidence references, written automatically after an analysis when AI is set up and on request in Kiswahili or English. The report page can be printed or saved as PDF.

| Check | Command or method | Result |
|---|---|---|
| Automated tests | `python manage.py test` (SQLite) | Passed: 353 tests, 3 skipped (35 new in `apps/website_analyzer/tests/test_report.py`, 1 in the AI adapter tests) |
| Automated tests on PostgreSQL 16 | `python manage.py test` with a local PostgreSQL 16 `DATABASE_URL` | Passed: 353 tests, 1 skipped |
| Migrations | `python manage.py makemigrations --check` | No changes |

**First online run (2026-12-24):** after deployment, a new analysis of jamiitek.com (8 of 8 pages) showed the audit: 81/100 overall from 21 checks, with server answers averaging 543 ms. The automatic report failed: Groq answered HTTP 403 although its base URL, model and key were set. Groq is served through Cloudflare, which refuses Python's default `Python-urllib` user agent, so the adapter now sends its own user agent and logs the start of the provider's error text (never the key).

**Second and third tries (2026-12-24):** with the user agent fixed, Groq answered HTTP 404 `model_not_found`: `llama-3.3-70b-versatile` was retired for free accounts on 2026-08-16 (Groq's deprecations page names `openai/gpt-oss-120b` as the replacement), so `AI_TEXT_MODEL` was changed to it on Render. Then the first answer came back as JSON that was not an object, and the automatic retry hit the free tier's limit of 8,000 tokens per minute (7,995 already used by the first answer). Now: answers wrapped in a JSON string or a one-item list are unwrapped; an unusable answer is logged (first 300 characters); a 429 with a `Retry-After` of at most `AI_REPORT_MAX_RATE_WAIT` (65 s) is waited out once; page excerpts are 800 characters with 10 headings; and `AI_TEXT_REASONING_EFFORT=low` can be set for reasoning models such as gpt-oss to keep the answer short.

**First real report (2026-12-24):** with `AI_TEXT_REASONING_EFFORT=low`, Groq (`openai/gpt-oss-120b`, free tier) wrote the Kiswahili report for the jamiitek.com analysis in under 30 seconds: headline, three-paragraph summary, seven offerings with the site's own prices, three strengths, three problems, four recommendations and three opportunities, all with working evidence links and no flags. Reading it showed three mistakes, now addressed: it swapped the alt-text share (the check said 65% of images have a description; the report said 65% have none), so the check now names both groups with counts; it suggested using JamiiBot's demo chat as a customer testimonial, so the prompt now says demo chats and mock-ups are never customers, testimonials or results; and the audit said no email address was found, because addresses in the footer were not read and Cloudflare's email protection hides them, so the crawler now counts addresses anywhere in the visible page and Cloudflare-protected addresses.

**Not yet verified:** the three fixes on a new analysis of jamiitek.com online.

## 5. Current Blockers and Open Questions

The following items must be resolved or investigated as implementation progresses.

### 5.1 Repository and Environment

- GitHub Actions jobs stop before any step runs. The owner should open the failed run on GitHub and read the annotation; the usual causes are a billing or spending-limit problem on the account, or Actions being disabled. Making the repository public would also make Actions free without limits.
- Create a Supabase project and test the application against it using the session pooler connection string.
- Confirm the setup steps on the owner's Windows computer.
- Confirm that FFmpeg can be installed on the development computer (needed later, not for Phase 1).

### 5.2 Product Decisions

The following choices remain open unless explicitly decided in the project discussion:

- Initial product scope and launch priorities.
- Which free AI options to use for text and speech (budget is decided: zero, DEC-016).
- Supported languages and launch markets (Kiswahili and English proposed).
- Initial editing capabilities.
- Website crawl limits and page-selection workflow.
- User access, subscription, and usage-limit policies.
- Initial deployment environment.

These questions should be resolved deliberately and documented. AI coding assistants must not silently invent final decisions.

### 5.3 Technical Validation

- Confirm the best initial approach to safe website analysis.
- Evaluate when Playwright is necessary.
- Choose a suitable background-processing strategy when needed.
- Validate the proposed media-rendering workflow.
- Establish test fixtures and security tests.
- Define the first end-to-end workflow before expanding the feature set.

## 6. Immediate Priorities

The next development priorities should be completed in order, adjusting the sequence when repository inspection reveals a necessary change.

### Priority 1 — Finish the Planning Documents

- [x] Create `docs/DECISIONS.md`.
- [x] Create `docs/TASKS.md`.
- [x] Create `docs/TESTING.md`.
- [x] Check that all documents agree on product goals and technical direction (consistency review completed 2026-10-27).
- [x] Record the budget decision (DEC-016: zero budget).

### Priority 2 — Create the Repository

- [x] Create a local Git repository and commit the documentation with `.gitignore` and `.gitattributes`.
- [x] Create the GitHub repository and push.
- [ ] Confirm that GitHub Actions runs and passes (blocked; see section 5.1).
- [ ] Record the owner's development environment (Windows, Python version).

### Priority 3 — Establish a Minimal Working Foundation

- [x] Create the Django project (Django 5.2 LTS, DEC-017).
- [x] Confirm the application starts locally (verified on Linux; Windows pending).
- [x] Establish a repeatable development environment.
- [x] Configure the initial database.
- [x] Add a basic health or application availability check.
- [x] Add foundational tests.
- [x] Document exact setup and run commands.

### Priority 4 — Build the First End-to-End Feature

Implement a small but complete workflow before attempting the entire platform.

The proposed first milestone is:

1. Create a marketing project.
2. Submit a public website URL.
3. Validate the URL securely.
4. Analyze a controlled test website.
5. Display extracted business information.
6. Allow the user to review and correct the information.
7. Save the results.
8. Test the workflow and its failure cases.

This milestone should establish the website-analysis foundation before image and video generation are introduced. It needs no AI service at all, so it can be completed fully at zero cost.

## 7. Current Known Risks

| Risk | Required response |
|---|---|
| Unsupported business claims | Ground generated content in verified information and user approval |
| SSRF and unsafe website access | Implement layered URL and network protections |
| Free-tier limits change or a free tier closes | Keep providers replaceable (DEC-011), track quotas, fail gracefully, and keep a no-AI fallback where practical |
| Free tools with restrictive licenses | Verify and record the license of every model, voice, font, and music track before use |
| Free hosting too weak for rendering | Develop and demonstrate locally first; do not depend on free hosting for rendering or persistent files |
| Business data sent to free tiers that use it for training | Inform users and avoid sending private data to such services |
| Website compatibility failures | Support graceful failures and page-level diagnostics |
| Expensive video rendering | Use resource limits and background processing when appropriate |
| Lost user edits | Save edits reliably and define versioning behavior |
| Inconsistent AI coding sessions | Require documentation review and status updates |
| False implementation claims | Require test results or other verifiable evidence |
| Growing architectural complexity | Implement incrementally and justify new components |

## 8. Rules for Updating This Document

Update this document whenever:

- A major feature changes status.
- A milestone is completed.
- A blocker is discovered or resolved.
- An important test result changes.
- A dependency or infrastructure decision affects implementation.
- A release is prepared.
- A feature is deferred or removed.

Do not mark a feature as verified based solely on the existence of code.

If a feature is only partially implemented, record the completed portion and the outstanding acceptance criteria.

When evidence is unavailable, explicitly state that the status is unknown or unverified.

### 4.12 Verification record: New public design and free guest scan (DEC-027)

**Changed (2026-12-24, branch `claude/studio-new-ui`):** new design for every page (header, footer, buttons, forms, cards), a new home page with a one-box website scan, new log-in and sign-up pages, and a free guest scan page. Guests get a 3-page scan with scores and the 3 most important problems; signing up or logging in moves their scans into projects and starts the full analysis. Old home text saying analysis was "not available yet" is gone.

**Verified locally:** the full test suite passes (new tests in `apps/website_analyzer/tests/test_guest.py` and `apps/core/tests/test_views.py`, including that the home, log-in and sign-up pages make no database queries). With `DEBUG` off, Gunicorn and the hashed static files, the server answered the home, log-in and sign-up pages in about 2 ms on a local machine; the stylesheet is about 7 KB compressed and cached for a year.

**Not yet verified online:** the design on real phones, the guest scan on Render, and real load times from Tanzania.

### 4.13 Verification record: Modern sign-up and log-in (DEC-028)

**Changed (2026-12-24, branch `claude/modern-auth`):** after PR #14 went live, the owner's phone showed the sign-up page still using Django's username field and long password rules. Sign-up now asks for name, email and one password, with show/hide and live password checks; log-in accepts the email. The phone header now fits on one line.

The owner then asked for jamiitek.com's header, sidebar and footer and a more modern look (DEC-029): copied in, with JamiiTek's navy and gold colours and fonts on every page.

**Verified locally:** the full test suite passes with `DJANGO_DEBUG=true`, including new tests for email sign-up, duplicate email, password rules, email log-in and the page no longer showing Django's default help text.

### 4.14 Verification record: JamiiTek colours for the studio (DEC-032)

- Date: 2026-12-28. Branch `claude/studio-jamiitek-look`.
- `studio-theme.css` rewritten (purple overrides removed, light grid hero); `theme-color` navy.
- Tests: full suite with `DJANGO_DEBUG=true`: 504 OK, 3 skipped; the editor page test checks the sheet handle. new checks in `apps/core/tests/test_views.py` (navy theme colour, no forced white text on buttons).
- Visual check: pages rendered locally with WeasyPrint (no real browser was available in the session), so gradients, shadows and the gradient headline text were only checked after deploy.

### 4.15 Verification record: One-click content pack (DEC-033)

- Date: 2026-12-28. Branch `claude/studio-one-click-pack`.
- New app `apps/content_packs`: model, pipeline (worker handler), writing (AI + fact-only fallback), views, templates, `static/js/pack.js`.
- Tests: `apps/content_packs/tests` (fallback uses only facts, AI answer cleaning and retries, fact order, one pack per project, stale steps, owner-only views, and a full run from the fixture website to 3 posters, 3 posts and a real MP4 with FFmpeg). Full suite with `DJANGO_DEBUG=true`: 447 tests OK.
- Manual run on the fixture site (local worker functions): website to finished pack in about 15 seconds, with and without a (fake) AI answer.
- Not yet tried: a real Groq answer for the pack prompt, and timing on Render's free plan. Check both after deploy.

### 4.16 Verification record: Designed posters, videos and pack page (DEC-034)

- Date: 2026-12-28. Same branch.
- New: `apps/creative_assets/designs.py`, poster format "feed" (migration `creative_assets/0002`), designed video layers in `media_production/frames.py` and `render.py`, `static/css/pack.css`, redesigned pack templates, ZIP download view.
- Tests: `creative_assets/tests/test_designs.py` (every layout at every size, with and without photo, bad photo and odd colours), a designed-style FFmpeg render in `media_production/tests/test_render.py`, and the ZIP download (contents and owner-only) in the full pack test. Full suite with `DJANGO_DEBUG=true`: 452 tests OK, 3 skipped; `makemigrations --check` clean.
- Manual: full pack run on the fixture site; posters and video frames checked by eye; project page and pack page checked in a real Chromium (Qt WebEngine) at 1280 and 390 pixels wide.

### 4.17 Verification record: Poster design studio (DEC-035)

- Date: 2026-12-28. Branch `claude/studio-poster-editor`.
- New: `creative_assets/design_views.py`, template `creative_assets/design_studio.html`, `static/js/design-studio.js`, `static/css/design-studio.css`, vendored Fabric.js and fonts, migration `creative_assets/0003_poster_design`.
- Tests: `creative_assets/tests/test_design_studio.py` (new design saved into the pack; saving again replaces the picture; claim flag; refused saves: wrong size, unknown size, bad JSON, outside or other-project pictures, broken picture; own pictures allowed; upload needs rights and reuses the same image; owner-only). Full suite with `DJANGO_DEBUG=true`: 460 tests OK, 3 skipped.
- Manual: in a real Chromium (Qt WebEngine, Chromium 87) at 1400 and 390 pixels wide: designs load with fonts and photo, selecting a text fills the properties panel, a changed headline saves and comes back on reload, phone layout puts the canvas first and the tools under it. No CSP errors.

### 4.18 Verification record: Video studio (DEC-036)

- Date: 2026-12-28. Branch `claude/studio-video-editor`.
- New: `media_production/editor_views.py`, template `media_production/video_studio.html`, `static/js/video-studio.js`, `static/css/video-studio.css`, migration `media_production/0002_videorender_source_design`, `VideoRender.extension`.
- Tests: `media_production/tests/test_video_studio.py` (studio pages; MP4 saved as a finished browser video in the pack; WebM gets its length; saving again replaces the file and the quality follows the size; refused: unknown shape, wrong size, broken file, bad plan, outside picture, other music; owner-only). Full suite with `DJANGO_DEBUG=true`: 466 tests OK, 3 skipped.
- Manual: in a real Chromium (Qt WebEngine, Chromium 87): the pack's script loads as 4 scenes and an end card; the preview plays; "Make video" recorded a 19-second 720×1280 WebM in about 20 seconds; Save stored it and set it as the pack video; frames checked by eye (texts, crossfade, end card).
- Live check of the first one-click run (jamiitek.com, Dec 28): texts and 3 posters in about a minute; the FFmpeg video stayed at "joining scenes" for more than 30 minutes on the free plan.

### 4.19 Fix record: Kiswahili content pack came out with English texts

- Date: 2026-12-28. Branch `claude/pack-language`.
- Seen live: a Kiswahili pack for jamiitek.com showed the fact-only texts ("Website Development", "Karibu JamiiTek."), so the AI answer was not used.
- Likely causes, both fixed: (1) the pack asked for at most 2,048 tokens and sent no reasoning setting, so a reasoning model such as gpt-oss could stop at the limit before finishing the Kiswahili JSON; it now asks for `AI_PACK_MAX_OUTPUT_TOKENS` (4,096) and uses `AI_TEXT_REASONING_EFFORT`. (2) The automatic website report uses the same free per-minute quota just before the pack; the pack now waits once (the provider's Retry-After, else 30 s, at most `AI_REPORT_MAX_RATE_WAIT`) and tries again.
- The prompt now asks for service names in the chosen language, keeping only names, phone numbers, emails and addresses as written. Without the AI, Kiswahili headlines use Kiswahili words and the website's own words stay in the smaller text.
- Tests: `content_packs/tests/test_writing.py` (request limits and reasoning; one wait on a rate limit then the AI answer; a second limit falls back). Full suite: 470 tests OK, 3 skipped.

### 4.20 Fix record: server video stopped at "joining scenes" on the free plan

- Date: 2026-12-28. Branch `claude/server-video-memory`.
- Seen live twice: the pack video stayed at "Joining scenes and adding sound" for 30+ minutes, then failed as stale.
- Measured locally for a 4-scene designed video at 540×960: each scene clip peaks at about 146 MB; the old cross-fade join decoded every clip at once and peaked at about 275 MB with 7.4 s of CPU. With gunicorn and the worker in the same 512 MB container, the join most likely ran out of memory and stopped the service.
- Change (`media_production/render.py`): scenes now dip to the brand colour for 0.25 s at each join inside their own clip, and the join copies the clips without encoding them again (concat, `-c:v copy`); only music or voice is encoded. The join now peaks at about 54 MB with 0.1 s of CPU. Videos are 0.5 s longer per join, because scenes no longer overlap.
- Tests: duration expectations updated; full suite with `DJANGO_DEBUG=true`: 470 tests OK, 3 skipped. Frames around a join checked by eye.
- Follow-up (branch `claude/video-pixel-range`): live, the first video after this change failed its check with "pixel format many players cannot show". Newer FFmpeg keeps the full range of JPEG photos (yuvj420p), and the copied join keeps whatever the clips have. Each clip now ends with `scale=out_range=tv,format=yuv420p`. Reproduced and checked with FFmpeg 9.0 (imageio-ffmpeg's build) as well as the local 6.1: media and pack tests pass with both.

### 4.21 Verification record: videos as a test feature (DEC-037)

- Date: 2026-12-28. Branch `claude/video-coming-soon`.
- New: `VIDEO_KEEP_HOURS` (24), `VideoRender.expires_at`, `media_production.jobs.delete_expired_videos` (run by `run_worker` at start and every 15 minutes), template tags `video_badge`, `video_note`, `video_keep_hours`.
- Tests: `media_production/tests/test_video_expiry.py` (old finished and failed videos and their files are deleted, a fresh one stays, a pack loses its link; a running video is never deleted; expiry counts from the last save; the worker deletes on start; pages show "Coming soon" and the deletion time).
- Manual: Videos page and video studio checked in a real Chromium (badge and notice). Full suite: 475 tests OK, 3 skipped.

### 4.22 Verification record: flyers, business cards, business profile and event cards (DEC-038)

- Date: 2026-12-28. Branch `claude/studio-design-products`.
- New: chooser page `creative_assets/create.html` and `static/css/create.css`, `static/js/design-kinds.js`, vendored qrcode-generator and two fonts, migration `creative_assets/0004_poster_kind_print_formats`; changes to the studio (pages, Details tab, live template pictures, print PDF, cutting line, photo refill), the home page, project form, project page, website report and the signed-in home-page scan.
- Tests: `creative_assets/tests/test_design_products.py` (chooser and picks, website photos only with the box ticked, every studio page and its data, typed phone and email without a website, fallbacks for an unknown kind or size, photos endpoint, saving a two-sided card, page counts, outside pictures on a later page, flyer and event sizes, event words not flagged, a saved design keeps its kind, the classic form's sizes, report and project page links, starting without a website, home page link). `website_analyzer` test for the signed-in scan now expects the report. Full suite with `DJANGO_DEBUG=true`: 489 tests OK, 3 skipped.
- Manual, in a real Chromium (Qt WebEngine 6) at 1400 × 900 and 390 × 844, with a local test business (5 photos, facts) and an event project without a website: chooser, every studio (flyer A5 and A4 with all 4 designs, card front and back with QR, profile 5 pages and page switching, event card filled from Details in Kiswahili, Royal design, WhatsApp Status size), Save, and Print PDF. PDFs checked with pdfinfo and pdfimages: card 2 pages of 91 × 61 mm, A4 flyer 2480 × 3506 pixels at 300 ppi, profile 5 A4 pages (1.9 MB), event card 133 × 184 mm. No errors in the browser console.
- Not tried: a real phone (memory for a 5-page A4 PDF at 300 dpi), and the website photo download on the live site.

### 4.23 Verification record: studio dashboard (DEC-039)

- Date: 2026-12-29. Branch `claude/studio-dashboard`.
- New: `creative_assets/dashboard.py`, templates `creative_assets/dashboard.html` and `dashboard_start.html`, `static/css/dashboard.css`, `static/js/dashboard.js`, 24 template pictures in `static/img/templates/`, 4 new templates in `design-kinds.js`. Removed the chooser template and its CSS.
- Tests: `creative_assets/tests/test_dashboard.py` (guests keep the home page; signed-in home is the dashboard with every product; every gallery picture exists; 7 queries; the chosen business is used and never someone else's; designs from every business with page count; a tile with a business opens the studio with event and template; without one it asks and creates the business; other people's business is refused and bad values fall back; login lands on the dashboard). Login, signup and guest-claim tests now expect the dashboard. Full suite with `DJANGO_DEBUG=true`: 504 tests OK, 3 skipped.
- Manual, in Qt WebEngine (Chromium) at 1400 × 900 and 390 × 844: dashboard, tiles, gallery, search ("harusi"), group chips, business picker, "Who is this design for?", the Emerald pledge card opening from the gallery. Local timings: response 24 ms, page ready 67 ms, 32 KB of HTML.

### 4.24 Verification record: studio on phones (DEC-040)

- Date: 2026-12-29. Branch `claude/studio-mobile`.
- Changed: `static/css/design-studio.css` (full-screen phone editor, sheets, landscape), `static/js/design-studio.js` (sheet open and close, refit after a finger lifts), `design_studio.html` (sheet handle), `static/css/dashboard.css` (no sideways scrolling, hidden scroll bars, 16 px fields, website box, design pictures).
- Manual, in Qt WebEngine (Chromium) at 360 × 740, 390 × 844, 844 × 390 (sideways), 900 × 1100 and 1400 × 900: social post, business card, event card and business profile in the editor; open and close the Text, Designs and Details sheets; add a heading and edit it; the dashboard has no sideways scroll (page width = screen width); "Who is this design for?".
- Tests: full suite with `DJANGO_DEBUG=true`: 504 OK, 3 skipped; the editor page test checks the sheet handle.

### 4.25 Verification record: phase 1 templates, custom sizes, dashboard rows (DEC-041)

- Date: 2026-12-29. Branch `claude/studio-templates-1`.
- New: `static/js/design-themes.js` (60 templates), 60 pictures in `static/img/templates/`, migration `0005_poster_youtube_certificate_custom` (formats youtube, a4l, custom; kind certificate). Changed: `models.py` (sizes, `Poster.size_for`, custom limits), `design_views.py` (custom size in the editor and on save), `dashboard.py` (tiles with pictures, template rows), `dashboard.html`, `dashboard.css`, `dashboard.js`, `design-kinds.js` (adds the library, save the date, certificate details), `design-studio.js` (poster templates as a live list, lazy pictures, custom size dialog), `design_studio.html`, `design-studio.css`.
- Tests: new `PhaseOneTests` (YouTube size, certificate studio and save, save the date start, custom size saved and reopened, sizes outside the limits refused) and dashboard tests (every row shown, every tile and template picture exists and its size is allowed, at least 84 templates, no repeats). Full suite with `DJANGO_DEBUG=true`: 510 OK, 3 skipped.
- Manual, in Qt WebEngine (Chromium): all 60 new templates drawn at their sizes and looked over (overlaps fixed); dashboard at 1400 × 900 and 390 × 844 (no sideways page scroll; rows scroll sideways; "See all"; search "harusi"); custom size dialog and preset; certificate editor with Details. Dashboard HTML 71 KB, response about 30 ms locally.

### 4.26 Verification record: designs on the device (DEC-042)

- Date: 2026-12-29. Branch `claude/studio-on-device`.
- New: `static/js/studio-store.js` (IndexedDB designs and photos, backup and restore). Changed: `design-studio.js` (save and open on the device, uploads shrunk and kept on the device, data: pictures because the page's rules do not allow blob: pictures), `design_views.py` (project id, editor address, checked device id), `dashboard.py`, `dashboard.html`, `dashboard.js`, `dashboard.css`, `models.py` (size names for the new sizes). Two template fixes (offer badge, kids certificate) with their pictures redrawn.
- Tests: `OnDeviceTests` (editor data, bad device ids ignored, dashboard backup buttons and old designs kept). Full suite with `DJANGO_DEBUG=true`: 513 OK, 3 skipped.
- Manual, in Qt WebEngine (Chromium) at 390 × 844: save a design (address gets `?local=`, "Saved on this device"), upload a photo (kept on the device, added to the design), the dashboard lists it with Delete and the backup box, reopening it from the dashboard brings back all its parts, backup file made (82 KB with one design and one photo) and restored.

### 4.27 Verification record: delete designs saved online (DEC-043)

- Date: 2026-12-29. Branch `claude/studio-delete-saved`.
- Changed: `views.poster_delete` (returns to the dashboard when sent from it), `dashboard.py` (`delete_saved_online`, count of designs saved online), `core/urls.py` (`studio/saved/delete-all/`), `dashboard.html`, `dashboard.js` (asks before a delete form is sent), `dashboard.css`.
- Tests: `DeleteSavedOnlineTests` (buttons shown, one delete removes the file and returns to the dashboard, delete all removes only the person's own designs and files, needs POST and sign-in). Full suite with `DJANGO_DEBUG=true`: 517 OK, 3 skipped. The dashboard still makes 7 queries.
- Manual, in Qt WebEngine at 390 × 844 and 1366 × 900: Delete on each design and "Delete all (2)" shown; deleting one returns to "My designs" with "Design deleted from the server.".

### 4.28 Verification record: dashboard hero with live tiles (DEC-044)

- Date: 2026-12-29. Same branch as 4.27.
- Changed: `dashboard.py` (`_greeting`, `_spotlight`), `dashboard.html` (grid, greeting, colour words, four tiles), `dashboard.css` (hero styles, reduced motion), `test_dashboard.py` (heading now has a coloured part).
- Tests: `LiveTilesTests` (four tiles that start a design, greeting and season by date). Full suite with `DJANGO_DEBUG=true`: 519 OK, 3 skipped. Dashboard still 7 queries.
- Manual, in Qt WebEngine at 360 × 740, 390 × 844 and 1366 × 860: no sideways scroll, tiles two by two on phones and four in a row on a computer.

### 4.29 Verification record: public home page with real templates (DEC-045)

- Date: 2026-12-30. Branch `claude/studio-landing`.
- Changed: `apps/core/landing.py` (new: showcase list, start links), `core/views.py` (`home_context` adds it, also for the guest scan error page), `templates/core/home.html` (rewritten), `static/css/home.css` (new), `static/css/studio-theme.css` (old home rules removed), `static/img/showcase/` (30 WebP pictures and README), `core/tests/test_views.py`.
- Tests: home shows showcase pictures and studio links and no video card; every showcase picture exists. Full suite with `DJANGO_DEBUG=true`: 521 OK, 3 skipped. The home page still makes 0 queries.
- Manual, in Qt WebEngine at 390 × 844 and 1440 × 900: wall moves, no sideways scroll, form and links work; server answers the page in about 10 to 35 ms locally.

### 4.30 Verification record: sliding photos behind the home page headline (DEC-046)

- Date: 2026-12-30. Branch `claude/hero-photos`.
- Changed: `apps/core/landing.py` (`HERO_SLIDES`), `templates/core/home.html` (photo layer, tags, bars, preload), `static/css/home.css`, `static/js/home.js` (new), `static/img/hero/` (10 WebP photos and README), `core/tests/test_views.py`.
- Tests: home shows the five photos, preloads only the first and loads `home.js`; every hero photo exists in both sizes; home still makes 0 queries.
- Manual, in Qt WebEngine at 390 x 844 and 1280 x 720: the curtain opens each photo, the headline stays readable, the tag and bars do not overlap, no sideways scroll.

### 4.31 Verification record: editing before sign-up and the sign-up window (DEC-047)

- Date: 2026-12-30. Branch `claude/guest-editing`.
- Changed: `apps/creative_assets/guest.py` (new), `design_views.py` (editor without a project, `kind_and_format`), `apps/core/urls.py`, `apps/core/landing.py`, `apps/accounts/views.py` (JSON answers), `config/settings.py` (`GUEST_GATE_AFTER`, `GUEST_GATE_HARD`), `templates/creative_assets/design_studio.html`, `_guest_gate.html` (new), `static/js/design-studio.js`, `static/js/guest-gate.js` (new), `static/css/design-studio.css`, tests.
- Tests: `creative_assets/tests/test_guest.py` (guest page data, nothing stored, settings, redirect for signed-in people, JSON sign-up and log-in, claim) and the home page test. Full suite OK.
- Manual, in Qt WebEngine at 1366 x 820 and 390 x 800: five changes open the window over the editor (bottom sheet on phones), sign-up inside it, the editor opens again in the new account with the changed words kept, and the "You are in" note shows.

### 4.32 Verification record: "No website?" start card (DEC-048)

- Date: 2026-12-30. Branch `claude/no-website-card`, on top of PR #43.
- Changed: `templates/core/home.html` (card and promises in place of the small line), `static/css/home.css` (card styles; old `.lp-note` rules removed), `core/tests/test_views.py`.
- Tests: home shows the card linking to the business-name start, the two promises and the log-in link. Home still makes 0 queries.
- Manual, in Qt WebEngine at 390 x 844 and 1280 x 800: card readable over every photo, no sideways scroll.

### 4.33 Verification record: template chooser for visitors (DEC-049)

- Date: 2026-12-30. Branch `claude/start-free-picker`.
- Changed: `creative_assets/dashboard.py` (`catalog()` shared), `creative_assets/guest.py` (`choose`), `core/urls.py`, `core/landing.py`, `templates/creative_assets/guest_choose.html` (new), `static/css/dashboard.css`, tests.
- Tests: the chooser lists templates that open the visitor editor, makes 0 queries, and sends signed-in people to their dashboard.
- Manual, in Qt WebEngine at 390 x 844 and 1280 x 800: search, groups and rows show as on the dashboard, no sideways scroll.

## 9. Development Session Handoff

At the end of each meaningful development session, record:

### Work Completed
List the actual changes made.

### Files Changed
List the important files created, modified, or removed.

### Verification
List the commands or manual tests performed and their actual outcomes.

### Outstanding Problems
Describe errors, blockers, and known limitations.

### Next Steps
Identify the next small, actionable tasks.

### Git Status
Record whether changes were committed and whether uncommitted work remains. Never claim a commit or push occurred without verifying it.

## 10. Definition of Project Progress

Progress should be measured by working, tested, documented capabilities rather than the number of files created, the size of the codebase, or the number of AI services connected.

The immediate goal is to establish a secure, testable foundation and deliver a working website-to-marketing-content workflow.

**Final rule:** This document is the shared progress record, but the actual repository, executed tests, and verified behavior remain the ultimate source of truth.
