# Architecture and Product Decisions — JamiiTek AI Marketing Studio

**Document:** Decision Log  
**Version:** 1.1  
**Status:** Initial Draft  
**Last Updated:** 2026-10-27

Decisions DEC-001 to DEC-015 were recorded during initial planning on 2026-10-27. Later decisions carry their own dates.

## 1. Purpose

This document records important product, architecture, security, and development decisions for JamiiTek AI Marketing Studio.

It provides a shared record for developers, AI coding assistants, and project stakeholders.

The decision log exists to:

- Preserve important decisions across development sessions.
- Explain why decisions were made.
- Prevent conflicting recommendations from different AI assistants.
- Identify decisions that are final versus provisional.
- Record changes when new evidence justifies a different approach.

**Important:** A proposed decision must not be treated as finalized unless its status explicitly indicates that it has been accepted.

## 2. Decision Status Definitions

Use these statuses consistently:

- **Proposed:** Suggested but not yet approved.
- **Accepted:** Approved for implementation.
- **Provisional:** Accepted temporarily and subject to evaluation.
- **Under Review:** Being reconsidered.
- **Superseded:** Replaced by a newer decision.
- **Rejected:** Considered and explicitly declined.

## 3. Accepted Decisions

### DEC-001: Build a Unified AI Marketing Studio

**Status:** Accepted

**Decision:** The product should develop toward an integrated marketing content creation platform rather than remain limited to a single-purpose video generator.

**Reasoning:** Businesses may need videos, posters, images, advertising copy, voice-overs, social media content, and related campaign materials. A unified platform can provide a more consistent workflow.

**Implementation implications:**
- Start with a clearly defined core workflow.
- Design reusable components where practical.
- Add additional content types incrementally.
- Avoid implementing every possible feature before the core workflow works.

### DEC-002: Prioritize Accuracy of Business Information

**Status:** Accepted

**Decision:** Generated marketing content must be grounded in available website evidence, user-provided information, or explicitly approved assumptions.

**Reasoning:** Invented prices, certifications, product features, testimonials, and other business claims can mislead customers and damage trust.

**Implementation implications:**
- Keep extracted facts distinguishable from AI-generated suggestions.
- Preserve source information for important claims where practical.
- Let users review and correct business profiles.
- Avoid presenting uncertain information as verified.

### DEC-003: Support Diverse Website Technologies

**Status:** Accepted

**Decision:** Website analysis should adapt to different website architectures instead of relying on a single HTML structure.

**Reasoning:** Target websites may use traditional HTML, content management systems, JavaScript frameworks, online-store platforms, or custom implementations.

**Implementation implications:**
- Combine appropriate retrieval and extraction strategies.
- Use browser automation when justified.
- Handle inaccessible or unsupported pages gracefully.
- Avoid promising universal compatibility without testing.

### DEC-004: Build Incrementally and Verify Honestly

**Status:** Accepted

**Decision:** Develop the system in manageable stages, and report implementation status based on actual evidence.

**Reasoning:** A large AI-generated codebase can appear complete while containing untested workflows, placeholders, or incompatible components.

**Implementation implications:**
- Inspect the repository before changing it.
- Implement small, coherent features.
- Add and run appropriate tests.
- Record known limitations.
- Never claim a feature works without suitable verification.

### DEC-005: Security Is a Core Requirement

**Status:** Accepted

**Decision:** Security must be incorporated into website analysis, authentication, file handling, AI integrations, background processing, and export delivery from the beginning.

**Reasoning:** The platform will process external URLs, untrusted content, uploaded assets, generated files, and potentially sensitive credentials.

**Implementation implications:**
- Protect against SSRF and unsafe redirects.
- Validate uploaded and retrieved files.
- Enforce server-side authorization.
- Protect API credentials.
- Isolate browser automation and resource-intensive processing where appropriate.

### DEC-011: Provider-Independent AI Integrations

**Status:** Accepted

**Decision:** Keep external AI and media providers behind modular internal interfaces where practical.

**Reasoning:** Provider capabilities, quality, cost, availability, and commercial terms can change. Under the zero-budget decision (DEC-016), free tiers are especially likely to change or disappear, so switching providers must be cheap.

**Implementation implications:**
- Separate provider adapters from core business logic.
- Document capability differences.
- Support configuration and graceful error handling.
- Avoid unnecessary abstraction when only one simple integration exists.

### DEC-016: Zero-Budget Development

**Status:** Accepted

**Date:** 2026-10-27

**Context:** The project owner has decided to start with no budget for paid services. This resolves OPEN-003.

**Decision:** Until this decision is explicitly revised, the project must be buildable, testable, and demonstrable without paying for any software, API, hosting, or media license.

**Rules:**
1. Use free and open-source software, or free tiers of hosted services, only.
2. Do not add a service that requires a payment card to function, unless the owner explicitly approves it.
3. Before adopting any free tool, model, voice, font, image, or music track, verify its current license and terms and record the result. "Free to download" does not mean "free for commercial use".
4. Treat free tiers as unreliable: they can change limits, add charges, or close. Every hosted AI feature must fail gracefully when its quota is exhausted or the service disappears.
5. Do not send private or sensitive user data to a free tier whose terms allow the provider to use submitted content for training or product improvement, unless the user has been clearly informed. Public website content is lower risk but must still be considered.
6. Prefer approaches that need no AI at all where they produce acceptable results, such as template-based posters, website images instead of generated images, and captions instead of narration.
7. Automated tests must never require a paid service or consume a hosted free-tier quota.
8. Paid services may be added later only through a new recorded decision, and only behind the provider interfaces required by DEC-011.

**Reasoning:** A zero-budget start lowers financial risk while the core workflow is validated. The modular architecture means paid providers can be added later without a rewrite.

**Alternatives considered:**
- Mixed free and paid providers. Rejected for now because no budget is available.
- Quality-first with cost controls. Deferred until the product shows evidence of user value.

**Consequences:**
- Initial output quality, speed, and language coverage will be limited by free tools. This must be communicated honestly to users.
- Kiswahili narration and high-quality AI image or video generation may be unavailable or restricted at zero cost. The first video workflow must therefore work with authentic website assets, text animation, and captions, with narration optional.
- Free hosting has tight memory, CPU, and storage limits. Playwright and FFmpeg rendering may not run reliably on free hosting, so development and demonstrations should start locally.
- Free-tier rate limits require quota tracking, caching, and avoidance of unnecessary regeneration.

**Review conditions:** Revisit when the project has funding, paying users, or evidence that a specific paid service is required for acceptable quality.

See `docs/ARCHITECTURE.md`, section 17, for the candidate zero-budget tools and their verification status.

## 4. Provisional Technical Decisions

### DEC-006: Initial Backend Framework

**Status:** Provisional

**Decision:** Use Python and Django as the initial backend direction.

**Reasoning:** Django provides a structured web framework, database integration, authentication facilities, migrations, and an established development ecosystem.

**Review conditions:** Reconsider only if repository inspection or concrete technical requirements demonstrate that Django is unsuitable.

### DEC-017: Django 5.2 LTS and a Single Environment-Driven Settings Module

**Status:** Accepted

**Date:** 2026-10-27

**Context:** Phase 1 required choosing a Django version and a settings layout.

**Decision:**
- Use Django 5.2, the current long-term support release (security updates until April 2028), pinned as `Django>=5.2,<5.3`.
- Use one settings module, `config/settings.py`, that reads all environment-specific values from environment variables, with `python-dotenv` loading an optional local `.env` file.
- `DJANGO_DEBUG` defaults to `False`, and the application refuses to start without `DJANGO_SECRET_KEY` when debug is off.

**Reasoning:** An LTS release reduces forced upgrades for a small team with no budget. A single environment-driven settings file is simpler than the `config/settings/` package shown as a possible structure in `docs/ARCHITECTURE.md`, while still separating configuration from code. Defaulting to debug off means a forgotten setting fails safely.

**Alternatives considered:**
- Django 6.x: newer features but a shorter support window.
- A `config/settings/` package with separate development and production modules: more files without a current need.
- No `.env` support: fewer dependencies, but harder local setup on Windows.

**Review conditions:** Plan the upgrade to the next LTS release before April 2028. Split settings into a package only if the environments diverge substantially.

### DEC-007: Initial Frontend Approach

**Status:** Provisional

**Decision:** Begin with HTML, CSS, Django templates, and vanilla JavaScript rather than introducing React immediately.

**Reasoning:** A simpler initial frontend can reduce setup complexity and help focus development on validating the core product workflow.

**Implementation implications:**
- Keep frontend interactions organized.
- Avoid unnecessary JavaScript complexity.
- Reconsider a frontend framework only when the product's interaction requirements justify it.

### DEC-008: Initial Database

**Status:** Provisional

**Decision:** Use SQLite for early local development, with PostgreSQL as a possible production or scaling option.

**Reasoning:** SQLite simplifies initial setup. PostgreSQL may become more suitable as concurrency, deployment, and operational requirements increase.

**Review conditions:** Reassess before production deployment or when database requirements exceed the initial approach.

### DEC-009: Website Analysis Tools

**Status:** Provisional

**Decision:** Evaluate Beautiful Soup for HTML extraction and Playwright for JavaScript-rendered websites.

**Reasoning:** Ordinary HTML parsing is often sufficient for some websites, while browser automation may be necessary for others.

**Implementation implications:**
- Prefer the least resource-intensive method that works.
- Apply strict URL, network, and resource protections.
- Test with representative websites before finalizing crawler behavior.

### DEC-010: Video Processing

**Status:** Provisional

**Decision:** Evaluate FFmpeg as the initial media-processing and video-rendering tool.

**Reasoning:** A dedicated media-processing engine can combine images, clips, audio, subtitles, and other components into exportable video.

**Review conditions:** Validate codec support, deployment compatibility, rendering quality, and resource requirements through working prototypes.

### DEC-012: Windows and Visual Studio Code Development

**Status:** Provisional

**Decision:** Use Windows and Visual Studio Code as the initial development environment.

**Reasoning:** This matches the intended development workflow.

**Implementation implications:**
- Document environment setup.
- Avoid unnecessary operating-system-specific assumptions.
- Validate command-line and media-processing workflows in the supported environment.
- Most hosting environments, including free ones, run Linux. Use `pathlib` for paths, avoid Windows-only commands in application code, and test media workflows on Linux before deployment.

**Hardware (recorded 2026-10-27):** The owner develops on a Dell laptop with Windows 11 and 8 GB of RAM. Consequences:
- Windows and the browser use a large share of 8 GB, so local AI models (for example through Ollama) are impractical except very small ones whose quality, especially in Kiswahili, is unlikely to be acceptable. Prefer a hosted free tier for text generation (OPEN-013).
- Docker Desktop and similar heavy tools are avoided; the project runs with Python and a virtual environment only.
- Playwright may be used, but with one browser and one page at a time, and only for pages that need JavaScript.
- FFmpeg rendering must use short, low-resolution previews during development, with bounded concurrency.
- Database work does not need local resources, because PostgreSQL runs on Supabase (DEC-018) and tests use SQLite.

### DEC-029: JamiiTek's Header, Phone Sidebar, Footer and Colours on the Studio

**Status:** Accepted (the owner asked on 2026-12-24 for a very modern design using jamiitek.com's header, sidebar and footer, in English)

**Date:** 2026-12-24

**Decision:**
- Copy jamiitek.com's header, phone sidebar and footer (fraternal repo: `site/_header.html`, `site/_side.html`, `site/_footer.html`, `jt-nav.css`, `jt-footer.css`, `jt-nav.js`) into `static/jt/` and `templates/includes/jt_*.html`. The CSS and script are unchanged apart from font paths, so the look matches jamiitek.com; links to JamiiTek pages go to www.jamiitek.com.
- Studio changes: the header's links are the studio's (Studio, My projects, Free scan, Plans) plus Services, JamiiBot and Contact on jamiitek.com, and the right side shows Log in / Sign up free, or Log out / New project. The footer leaves out the newsletter form (it posts to jamiitek.com, which `form-action 'self'` blocks), the "Systems operational" badge and the payment list, which do not apply here.
- The sidebar's entrance delays come from CSS `:nth-of-type` instead of `style="--i:N"`, because the studio's CSP forbids style attributes.
- The whole studio uses JamiiTek's navy and gold palette, Sora for headings and Inter for text (self-hosted, about 100 KB once, cached for a year). Primary buttons use JamiiTek's gold gradient.

### DEC-028: Sign-up With Name, Email and One Password; Log-in With Email

**Status:** Accepted (the owner said on 2026-12-24 that the sign-up page still looked like Django's default form and asked for a very modern design)

**Date:** 2026-12-24

**Decision:**
- Sign-up asks for name, email and one password, with a show-password button and live checks (length, not only numbers, not the name or email) and a strength bar from `static/js/auth.js`. Django's password validators still run on the server and their messages show under the field. There is no password confirmation field; the show button replaces it.
- The email (lower case) becomes the username where it is a valid, unused username; otherwise a short generated username is used. One email can have one account.
- Log-in accepts the email or the username. An unknown email fails exactly like a wrong password, and the existing rate limits still apply.
- Both pages use their own field markup (icon, label, inline error with `aria-invalid` and `aria-describedby`) instead of Django's default rendering.

**Alternatives considered:** Keeping usernames (people forget them); a passwordless email link (needs an email service, DEC-016).

### DEC-027: Free Guest Scan, Account for the Full Studio, and a Fast Public Design

**Status:** Accepted (the owner asked on 2026-12-24 for a professional, attractive design for studio.jamiitek.co.tz, pages from log-in to sign-up opening in under 0.2 seconds, and visitors getting about 30% of the service without an account)

**Date:** 2026-12-24

**Context:** Every useful page needed an account, so a visitor saw only a short home page that still said analysis was "not available yet". The owner wants visitors to try part of the service first and to need an account for the rest.

**Decision:**
- **What a guest gets (about a third):** a quick scan of one website from the home page, without an account: up to `GUEST_SCAN_MAX_PAGES` pages (3), the overall and category scores, and the `GUEST_SCAN_FINDINGS_SHOWN` (3) most important problems (problems before warnings). Guests do not get the other checks, the page details, the written AI report, the business profile, scripts, posters or videos. Each address may start `GUEST_SCANS_PER_IP_PER_DAY` (3) scans a day, and all guests together `GUEST_SCANS_PER_DAY` (150), so the free worker and AI quota are protected. All numbers are settings.
- A guest scan is a `WebsiteAnalysis` without a project. The browser keeps a random token in a signed, HTTP-only cookie; only its SHA-256 is stored, and only that browser can open the scan. No AI report or profile suggestions are made for guest scans.
- When the visitor signs up or logs in in the same browser, each of their guest scans becomes a project of their own and a full analysis (8 pages) is queued, which writes the AI report automatically. Unclaimed guest scans are deleted after `GUEST_SCAN_KEEP_DAYS` (7) when the worker starts and by `cleanup --delete`.
- A signed-in user can also start an analysis from the home page; it creates (or reuses) the project for that address.
- **Speed:** the home, log-in and sign-up pages make no database queries for visitors. One stylesheet with system fonts and inline SVG icons, no web fonts, images or scripts. In the Docker image static files get content-hashed names (`DJANGO_STATIC_MANIFEST`), so browsers keep them for a year. Each response carries `Server-Timing: app;dur=...` so the server's own time can be read in the browser.
- **What 0.2 s can mean on the free plan:** the server answers these pages in a few milliseconds, but the studio runs in Frankfurt, so a visitor in Tanzania also waits for the network (usually more than 0.2 s for a first visit, which needs a new secure connection). Render's free service also sleeps after 15 minutes without visitors, and the first visit after that takes tens of seconds. Keeping it awake (an outside check every few minutes) or a paid plan or nearer region are the owner's call (DEC-016).

**Alternatives considered:** A JavaScript single-page app (more to download, slower first view); blurred real results for guests (the hidden data would still reach the browser); a separate guest model (duplicates the analysis pipeline).

**Review conditions:** Revisit the limits after real use, or if guest scans crowd out account work on the free worker.

### DEC-026: Full Website Report Written by AI From the Analysis and a Rule-Based Audit

**Status:** Accepted

**Date:** 2026-12-24

**Context:** The owner asked for the website analysis to give a full, professional report with a summary, not only the extracted headings and text ("keywords"). The analysis already stores what each page shows; what was missing was an assessment of it.

**Decision:**
- A rule-based audit (`apps/website_analyzer/audit.py`) checks every finished analysis: search visibility (titles, descriptions, H1, canonical, language, business markup, noindex), mobile and speed (viewport tag, server answer time, HTML size, script count), content (thin pages, failed pages), contact and trust (HTTPS, phone, WhatsApp, email, forms), sharing (social links, link previews, favicon) and images (alt text). Each check is measured from the pages, has a reference (C1, C2, ...) and lists the pages it concerns (P1, P2, ...). Category scores count a passed check 1, a warning 0.5 and a problem 0. The audit needs no AI and is always shown.
- The crawler now also records, per page, the viewport and robots tags, favicon, script and stylesheet counts, forms, tel/mailto/WhatsApp links, the number of visible H1s, the server answer time measured from the studio's server, the HTML size, redirects and HTTPS (`AnalyzedPage.technical`). Analyses from before this change simply skip the checks that need these values.
- When AI is set up, the worker writes a report (`WebsiteReport`) automatically after each successful analysis (`AI_REPORT_AUTO`), and the user can write it again in Kiswahili or English (the report's headings follow its language). The AI receives page excerpts (title, description, headings, the first 1,000 characters of text, sent as compact JSON to stay within free-tier token limits) and the audit, both as data, and must cite references for every point. It writes a headline, an executive summary, the business as the website presents it, strengths, problems with their business effect and severity, prioritized recommendations, marketing opportunities and what could not be checked.
- The answer is untrusted: it is parsed and length-limited, invented references are removed and flagged, and numbers that do not appear in the data are flagged for the user to check. A failed rewrite keeps the previous report. On a free tier's tokens-per-minute limit, the job waits once for the time the provider gives (at most `AI_REPORT_MAX_RATE_WAIT`), and `AI_TEXT_REASONING_EFFORT` keeps reasoning models' answers short.
- **Data sent to the AI provider:** this extends DEC-021, which sends only confirmed facts for marketing content. The report sends publicly visible text from the analyzed website and the audit results, nothing from the user's account. The report is an assessment for the user to read; it is never used as a source of facts for marketing content, which still uses confirmed facts only (DEC-020). `AI_TEXT_DATA_NOTICE` is shown next to the report button.
- Without an AI key, the analysis page shows the audit and says the written report needs AI to be set up.

**Alternatives considered:** Writing the summary from templates without AI (reads mechanically and cannot describe the business); sending whole pages to the AI (exceeds free-tier token limits; excerpts plus the audit cover what the report needs); a third-party audit API such as PageSpeed Insights (needs a key and adds a network dependency; a possible later addition for real loading speed).

**Review conditions:** Revisit after the first reports with a real provider on real websites, or if free-tier token limits make the prompt too large.

### DEC-025: Hosting on Render's Free Plan in One Docker Container

**Status:** Accepted (the owner asked on 2026-12-22 for the studio to be put online on Render before trying a real AI provider)

**Date:** 2026-12-22

**Context:** OPEN-010 asked for a hosting environment that fits DEC-016. The owner already uses Render. Render's free web services cost nothing and need no payment card, but they have 512 MB of memory, sleep after 15 minutes without visitors, lose local files on every restart or redeploy, and cannot have a separate background worker.

**Decision:**
- Build a Docker image (`Dockerfile`) based on `python:3.13-slim` with FFmpeg from Debian, so video rendering works on the host. Render's free plan accepts Docker services.
- Run the web server and the background worker in one container (`deploy/start.sh`): migrations run first, the worker runs in the background and is restarted if it exits, and Gunicorn serves the site with one process and four threads to stay within 512 MB. `RUN_WORKER_IN_WEB=false` turns the built-in worker off if a separate worker is used later.
- Serve static files with WhiteNoise (MIT licence), compressed, when debug is off.
- Trust Render's address automatically through `RENDER_EXTERNAL_HOSTNAME`, accept Render's HTTPS header with `DJANGO_TRUST_PROXY_SSL_HEADER=True`, and take the visitor's address for rate limits from the last `X-Forwarded-For` entry with `DJANGO_TRUSTED_PROXY_COUNT=1`.
- Lasting data must not live in the container: use Supabase PostgreSQL (`DATABASE_URL`) and a private Supabase Storage bucket (`STORAGE_S3_*`) as in DEC-018. Without them the site still runs, but every restart, redeploy or sleep empties the database and the files.

**Alternatives considered:** Render's native Python runtime (FFmpeg availability on it is not guaranteed); a separate Render background worker (paid only); Render's free PostgreSQL (expires after a fixed period, which DEC-018 already ruled out); `imageio-ffmpeg` wheels (ship FFmpeg but not FFprobe, which DEC-023 needs).

**Consequences:**
- When the site sleeps, the worker sleeps too. A job that is running at that moment is marked as interrupted when the site wakes, and the user starts it again. Pages that wait for a job refresh every 5 seconds, which keeps the site awake while someone watches.
- The first visit after a sleep takes about a minute while the container starts.
- Rendering a final 1080p video competes with the web server for 512 MB; previews are the safer choice on this plan.

**Review conditions:** Revisit when there are real users, when renders fail for lack of memory, or when a budget allows a paid instance or a separate worker.

### DEC-024: Reliability and Security Hardening Before Public Use

**Status:** Accepted

**Date:** 2026-10-28

**Decision:**
- Rate-limit log-in (5 failures per username and 20 per address in 15 minutes) and sign-up (10 per address per hour) using a database table of hashed keys, so it works across processes without Redis.
- Send a strict Content-Security-Policy (no inline scripts or styles, nothing from other sites, no framing) and a restrictive Permissions-Policy on every response.
- Stream all private files through one helper with single-range support so videos can be seeked.
- The worker isolates errors per job type, records a heartbeat, and `/health/` reports its state without exposing details.
- Keep the last 20 versions of each script; restoring one requires approval again.
- `cleanup` is a dry run unless `--delete` is given, touches only folders with the application's own prefix, and keeps files changed in the last hour.

**Review conditions:** Revisit limits after real usage; add proxy-aware client address handling when a deployment is chosen.

### DEC-023: Template Videos With FFmpeg

**Status:** Accepted

**Date:** 2026-10-28

**Decision:**
- Videos are made only from **approved** scripts, as a snapshot, so later edits do not silently change a video.
- Each scene is a still: the user's photo (or the brand colour) with a slow zoom, the on-screen text, and the narration text as captions. An optional end card shows the logo and call to action. Scenes are joined with short cross-fades.
- All text is drawn with Pillow; FFmpeg never receives user text, and it always runs without a shell, with time limits and 2 threads by default.
- Each scene is rendered separately and then joined, which keeps memory use low on the 8 GB development laptop. Users render a 540p preview first and 1080p only when satisfied.
- A video is marked ready only after FFprobe confirms the format, size, duration and sound, and a full decode succeeds.
- Sound: user-uploaded music (looped, faded, lowered under speech) and/or a user-recorded voice-over, each with a rights confirmation. **AI narration remains open (OPEN-014):** no free Kiswahili voice with a confirmed commercial licence was found. AI-generated footage is deferred for the same reasons as AI images (DEC-022).

**Review conditions:** Revisit narration when a suitably licensed free Kiswahili voice is confirmed; revisit motion and transitions after feedback from real users.

### DEC-022: Image Library and Template Posters Without AI Image Generation

**Status:** Accepted

**Date:** 2026-10-28

**Decision:**
- Images come from user uploads and from images found on the analyzed website. The user must confirm they own each image or have permission to use it in advertising.
- Every image is validated with Pillow and re-encoded to JPEG or PNG, removing metadata (including GPS location) and anything hidden in the original file. Limits: 8 MB, 10,000 px per side, 40 megapixels; stored copies are at most 2,400 px.
- Files are private: stored under random names (locally or in a private Supabase Storage bucket through the S3 protocol, DEC-018) and streamed by the application only to the project owner.
- Posters are drawn with Pillow from a template: photo, logo, headline, supporting text and a call-to-action button, in 1:1, 9:16 and 16:9. Text shading and button colours are chosen for readable contrast. Poster text is checked against confirmed facts like scripts are.
- Fonts: DejaVu Sans, bundled with its licence (Bitstream Vera licence: free to use, copy and embed, including commercially; the font itself may not be sold on its own).
- **AI image generation is deferred.** No free option whose terms clearly allow commercial use was confirmed, and generated pictures risk showing things the business does not have (DEC-002). Authentic photos are preferred.

**Review conditions:** Revisit AI images if a free, commercially licensed option appears, with clear labelling of generated images.

### DEC-021: AI Text Generation Through an OpenAI-Compatible Adapter

**Status:** Accepted (implementation verified with mocks; real provider not yet tried)

**Date:** 2026-10-28

**Context:** Phase 5 needs a free text-generation service (OPEN-013). Local models are impractical on the 8 GB development laptop (DEC-012).

**Findings (third-party sources, 2026-10-28; the owner must re-check official terms when creating keys):**
- Google Gemini ranks highest for Kiswahili among the compared models and has a free tier, but content sent on the free tier may be used by Google to improve its products.
- Groq has a free tier with open-weight models; secondary sources say its agreement forbids training on customer inputs and outputs. Its models are expected to be weaker in Kiswahili.
- Both offer an OpenAI-compatible chat completions API.

**Decision:**
- Implement one provider adapter for OpenAI-compatible APIs (`integrations/ai/`), using only the standard library. The provider is chosen in `.env`; switching needs no code change.
- Recommend Gemini for Kiswahili quality, with `AI_TEXT_DATA_NOTICE` telling users that free-tier data may be used by Google; Groq when privacy matters more than Kiswahili quality.
- Send only user-confirmed facts (DEC-020) and the brief. No personal data about end customers is sent.
- AI writing runs in the background worker, now generalized as `manage.py run_worker` for all job types.
- AI output is untrusted: it is parsed, validated, length-limited, and checked for unsupported numbers and claim words; flagged drafts need explicit confirmation before approval.

**Review conditions:** Revisit after trying both providers with real Kiswahili briefs, or if free-tier terms change.

### DEC-020: Business Profile as Reviewed, Sourced Facts

**Status:** Accepted

**Date:** 2026-10-28

**Decision:**
- The business profile is a list of facts. Each fact has a type (name, description, product or service, price, phone, email, address, opening hours, social media, logo, brand colour, other), a value, a source (website or user), a status (needs review, confirmed, rejected) and, for website facts, evidence: every page and part of the page where it was found.
- Website suggestions are rule-based and quote the website; nothing is inferred, translated or summarized, and no AI is used in this phase.
- **Only confirmed facts (including facts the user adds) may be used for content creation.** Suggestions that were never reviewed must not be used.
- Re-analysis replaces unreviewed suggestions but never changes confirmed, rejected or user-entered facts. Rejected and edited website values are not suggested again.
- There is deliberately no "confirm all" action.
- A finished analysis updates suggestions automatically through a signal, so the analyzer does not depend on the profile app.

**Consequences:** Users must spend a few minutes reviewing, but every claim used later can be traced to the website or to the user. Phase 5 AI output must be stored as a separate, clearly marked source and must also require confirmation before it can be treated as a fact.

### DEC-019: Website Analysis Design for Phase 3

**Status:** Accepted

**Date:** 2026-10-28

**Decision:**
- Analyze HTML with Beautiful Soup using Python's built-in `html.parser`, which needs no compiled extension and installs cleanly on Windows.
- Crawl politely: honour `robots.txt` (RFC 9309, including treating an unreachable robots.txt as "do not crawl"), wait at least 1 second between requests (more if `Crawl-delay` asks, up to 10 seconds), and limit each analysis to 8 pages, depth 2 and 120 seconds by default.
- Prefer pages whose links mention about, services, products, prices, contact and similar words in English and Kiswahili.
- Run analyses in a background worker started with `python manage.py run_analysis_worker`, using the database as the job queue. No Redis or Celery (DEC-016, DEC-012).
- Store only observed content. Nothing is inferred or summarized in this phase, and website text is displayed as plain text.
- Do not load the analyzed site's images in our pages; list their addresses instead. This avoids leaking users' IP addresses to third-party sites and avoids mixed content.
- **Defer Playwright.** JavaScript-only websites will produce little content for now. A headless browser uses several hundred megabytes per page, which is significant on the 8 GB development laptop, and needs careful network isolation (TASK-037, TASK-038). It will be reconsidered when real-site testing shows how many target websites need it.

**Review conditions:** Revisit page limits and Playwright after testing against real websites from target industries.

### DEC-018: Supabase for PostgreSQL and File Storage

**Status:** Accepted (database implemented; storage decided, not yet implemented)

**Date:** 2026-10-27

**Context:** The owner chose Supabase for the PostgreSQL database and a Supabase Storage bucket for images. This resolves the database part of OPEN-009 and supports DEC-016 (zero budget) through Supabase's free plan.

**Decision:**
- Django connects to Supabase PostgreSQL directly with `psycopg` through `DATABASE_URL`. Django does not use Supabase's Data API (REST), Supabase Auth, or `supabase-py`; Django's own authentication remains in use.
- Use the **session pooler** connection string (port 5432) for the long-running Django server, because it works on IPv4 networks. Supabase's direct connection is IPv6-only unless a paid add-on is bought. The transaction pooler (port 6543) is supported through `DJANGO_DB_TRANSACTION_POOLER=True`, which disables server-side cursors and prepared statements, but it is intended for serverless workloads.
- TLS is required for database connections (`DJANGO_DB_SSL_REQUIRE=True`).
- **Row level security is enabled automatically on every Django table after each migration** (`apps/core/db_security.py`). Supabase exposes tables in the `public` schema to its `anon` and `authenticated` roles through the Data API. With RLS enabled and no policies, those roles can read nothing, while Django is unaffected because PostgreSQL does not apply RLS to a table's owner. This was verified on PostgreSQL 16 (see `docs/PROJECT_STATUS.md`, section 4.2).
- Automated tests use SQLite by default and never connect to Supabase, so they cost nothing and use no quota. Continuous integration also runs the tests against a temporary PostgreSQL 16 service.
- Images and other media will be stored in a **private** Supabase Storage bucket, accessed from the server through Supabase's S3-compatible API (expected: `django-storages` with `boto3`), and shown to users through short-lived signed URLs. The S3 access keys are server-side secrets with broad access and must never reach the browser. This will be implemented when file uploads are built (Phase 6), after re-checking Supabase's current S3 documentation.

**Free plan constraints (reported by third-party sources on 2026-10-27; verify on Supabase's pricing page):** about 500 MB of database per project, 1 GB of file storage, limited bandwidth, and projects are paused after about 7 days without activity until restored from the dashboard. These limits are adequate for development and demonstrations, not for production with real customers.

**Recommended Supabase dashboard settings:** Because Django does not use the Data API, disable the Data API or remove the `public` schema from its exposed schemas if the dashboard allows it. RLS remains the safeguard if it is left on.

**Alternatives considered:** Local PostgreSQL (uses RAM on an 8 GB laptop and is not reachable for demonstrations); other hosted PostgreSQL free tiers (several expire or delete data after a fixed period); SQLite in production (unsuitable for concurrent users and ephemeral hosting disks).

**Review conditions:** Revisit if free-plan limits or pausing block development, or when real customers require an always-on database.

## 5. Product Direction Decisions

### DEC-013: Hybrid Video Production

**Status:** Proposed

**Decision under consideration:** Combine authentic business assets, motion graphics, narration, music, captions, and AI-generated supplementary footage where appropriate.

**Reasoning:** A hybrid approach may offer better factual accuracy, creative control, and cost flexibility than relying exclusively on generated footage.

**Pending validation:**
- Which production workflow should be implemented first?
- Which video-generation providers or local tools are suitable?
- What level of visual quality can be achieved within acceptable costs?

**Zero-budget note:** Under DEC-016, the recommended first workflow is animation of authentic website assets with FFmpeg (motion, text, captions, optional narration and licensed music). AI-generated footage is deferred because suitable free options for commercial use have not been verified.

### DEC-014: User-Editable Creative Outputs

**Status:** Proposed

**Decision under consideration:** Allow users to review and edit scripts, scenes, images, narration, captions, and creative settings before final export.

**Reasoning:** Users need control over business claims, brand identity, and creative direction.

**Potential implementation sequence:**
1. Editable scripts and creative settings.
2. Scene and asset editing.
3. Preview and revision.
4. More advanced timeline editing if justified.

### DEC-015: Progressive Expansion of Content Types

**Status:** Accepted

**Decision:** Build and validate the core workflow before implementing the entire long-term marketing feature set.

**Reasoning:** Delivering one complete, tested workflow is more valuable than creating many disconnected or incomplete features.

**Implementation implications:**
- Prioritize website analysis and business-profile review.
- Add script generation and then a useful media-output workflow.
- Expand into additional content formats based on validated requirements.

## 6. Decisions Still Required

The following topics remain open until explicitly decided and recorded.

| ID | Topic | Decision Needed |
|---|---|---|
| OPEN-001 | Initial product scope | Videos only, multiple content types, or broader marketing studio |
| OPEN-002 | Initial target market and languages | East Africa first or international launch focus; whether Kiswahili and English are the launch languages |
| ~~OPEN-003~~ | ~~Provider budget~~ | **Resolved by DEC-016:** zero budget |
| OPEN-004 | Initial video method | Animation using authentic assets, generated footage, or a hybrid (DEC-016 recommends authentic-asset animation first) |
| OPEN-005 | Website crawl policy | Automatic relevant-page discovery, user-selected pages, or both |
| OPEN-006 | Initial editing depth | Basic settings and scripts, scene editor, or full timeline |
| OPEN-007 | Authentication | Initial account and access requirements |
| OPEN-008 | Background processing | When a job queue and separate workers become necessary; at zero budget, prefer a database-backed approach that needs no extra service |
| ~~OPEN-009~~ | ~~Storage~~ | **Resolved by DEC-018:** Supabase PostgreSQL and a private Supabase Storage bucket |
| ~~OPEN-010~~ | ~~Deployment~~ | **Resolved by DEC-025:** Render's free plan, one Docker container with the worker inside |
| OPEN-013 | Text AI provider | Which free hosted text-generation option to use first, after verifying current terms (local models are impractical on the 8 GB development laptop; see DEC-012) |
| OPEN-014 | Narration | Which free speech option, if any, is licensed for commercial use in the launch languages (until then, users can upload their own voice-over; DEC-023) |
| OPEN-011 | Usage limits | Project, crawl, generation, and export limits |
| OPEN-012 | Commercial model | Free access, subscriptions, usage-based pricing, or a combination |

An AI assistant must not silently convert an open question into an accepted project decision.

When a decision is necessary to proceed, the assistant should explain the trade-offs, recommend an option, and ask for approval if the choice materially affects the product or architecture.

## 7. How to Record New Decisions

Use this format for significant new decisions:

### DEC-XXX: Short Decision Title

**Status:** Proposed / Accepted / Provisional / Under Review / Superseded / Rejected

**Date:** YYYY-MM-DD

**Context:** Explain the problem or requirement that led to the decision.

**Decision:** State the selected approach clearly.

**Reasoning:** Explain why the approach was selected.

**Alternatives considered:** List meaningful alternatives.

**Consequences:** Describe benefits, costs, limitations, and implementation effects.

**Review conditions:** Explain what evidence would justify revisiting the decision.

## 8. Changing an Existing Decision

Do not silently rewrite an accepted decision when new information appears.

Instead:

1. Identify the existing decision.
2. Explain the new requirement or evidence.
3. Evaluate the consequences of changing it.
4. Record the revised decision.
5. Mark the previous decision as superseded where appropriate.
6. Update affected architecture, requirements, tasks, and tests.

This preserves the reasoning behind important technical and product choices.

## 9. Rules for AI Coding Assistants

Every AI coding assistant working on this project must:

- Read this document before making major architectural changes.
- Distinguish accepted decisions from provisional proposals.
- Avoid treating proposed options as approved requirements.
- Explain when a requested change conflicts with an accepted decision.
- Record significant approved changes.
- Prefer evidence and tests over assumptions.
- Preserve the project's core principles when proposing alternatives.

## 10. Final Principle

This decision log exists to maintain continuity, not to prevent improvement.

Decisions should remain stable enough to support consistent development but flexible enough to change when testing, user feedback, security analysis, or technical evidence demonstrates a better approach.

### DEC-030: Slim footer instead of the jamiitek.com footer (Dec 24, 2026)
- The owner asked to remove the jamiitek.com footer from studio. It is replaced by one line: © year, a link to www.jamiitek.com, "AI Studio". `static/jt/jt-footer.css` and `templates/includes/jt_footer.html` are gone; header and sidebar stay as in DEC-029. The menus' "Free web scan" now opens LeadScout at https://scan.jamiitek.co.tz/.

### DEC-031: Studio Gets Its Own Purple Look and a Content-First Home Page

- Date: 2026-12-26
- The owner said scan.jamiitek.co.tz and studio.jamiitek.co.tz looked the same though their jobs differ, and asked for less long text.
- Studio is now deep purple with a violet accent (`static/css/studio-theme.css`, loaded after `main.css` on every page). Scan is white and orange. JamiiTek Manage already shows scan orange and studio purple.
- The home page leads with what the studio makes: posters, reel videos and captions (an example gallery with an invented business), one website box ("Create my content", same `/scan/` start as before) and three one-line steps. The score ring, feature cards and plan table are gone; a line sends people who only want a score to JamiiTek Scan.
- Header layout from DEC-029 stays; only its colours change. The header link "Plans" is now "How it works".

### DEC-032: Studio Goes Back to JamiiTek's Own Colours

- Date: 2026-12-28
- The owner said the purple studio did not match JamiiTek at all and picked "JamiiTek colours" as the first fix of the studio review.
- `static/css/studio-theme.css` no longer re-colours the site: the navy and gold palette in `main.css` and `jt/jt-nav.css` applies again on every page (navy header, gold-to-orange buttons with dark text). The home page hero is light blue with a faint grid, navy text and an orange highlight, as on www.jamiitek.com. `theme-color` is navy (#0A2245).
- This replaces the colour part of DEC-031. Studio and scan now share the brand colours and differ by what they show: studio leads with posters, videos and captions; scan with a website score. The home page layout from DEC-031 stays.
- Fixes the "Create a free account" button on the guest scan page, which was white text on a white button because the purple theme forced white text on every `.button`.

### DEC-033: One-Click Content Pack

- Date: 2026-12-28
- The owner said the studio did not work the way he needs: getting a poster or a video took about ten manual steps (analysis, confirming each fact, brief, concepts, script, approval, image import, poster form, video form). He picked "one click" as the second fix of the studio review.
- New app `apps/content_packs`. On the project page, and straight after a signed-in owner enters a website on the home page, one form ("Make my content": language and one box to tick) starts a `ContentPack`. The worker (`run_worker`, handler "Content pack") then runs every step by itself: website analysis (an analysis from the last 24 hours is reused), importing up to 8 website images, writing all texts in one AI call (3 poster texts, 3 captions, a 4-scene 20-second script), drawing 3 posters (square, vertical, square) and rendering a vertical preview video. The pack page shows progress, then the posters (download), the posts (copy buttons) and the video (download).
- Facts: this changes DEC-020 for packs only. A pack uses confirmed facts first, then the website's unreviewed suggestions (rule-based quotes from the owner's own website, never inferred), then what the owner typed; rejected facts are never used. The review moves from each fact to the finished posters and posts: the page says to check everything before sharing, and the existing unsupported-claim checks flag texts that say something the facts do not. The manual tools keep DEC-020 unchanged.
- Consent: the ticked box ("This is my business, and I may use its website's text and photos") replaces the separate rights confirmation for imported images in packs.
- Without an AI key, or when the AI fails or its answer cannot be used, texts are built from the facts only, and the pack says so. Photos and the video are not essential: if they cannot be made, the pack still finishes with a note.
- Zero budget (DEC-016) holds: no new service, Groq free plan, one AI call per pack.

### DEC-034: Designed Posters, Designed Videos and a New Pack Page

- Date: 2026-12-28
- The owner said the pack's start form, its results page, the posters and the videos all looked very bad. All four were redesigned before the pack went live.
- Posters: new engine `apps/creative_assets/designs.py` with three layouts drawn in Sora and Inter (bundled fonts): "spotlight" (feed 4:5, framed photo, big headline, phone pill), "split" (square, headline beside a round photo, offer chips, contact bar) and "story" (Status 9:16, full photo with a glass panel). Colours come from the business brand colour (deepened when too light, with a gold accent); with no photo, a soft brand-coloured background with the business initials is drawn instead. Packs use these layouts; the manual poster tool keeps its existing templates.
- New poster format "feed" (1080×1350, 4:5), the size Instagram and Facebook feeds show best. `Poster.size_label` names each size by where it is used.
- Videos: the plan can ask for `style: "designed"`. Each scene then gets story progress bars, a brand chip with the business name, a bottom brand panel with large text that fades in and rises, and a designed end card (logo or initials, name, gold call-to-action pill). The classic style stays for the manual video tool.
- Pack page: a navy hero with Download all (one ZIP: posters, video, posts.txt) and Make a new set, posters in a three-size grid with their use, the video inside a phone frame, and the posts as social-style cards with copy buttons. Progress shows a ring and the steps. The start form is a navy panel listing the three outputs, with segmented language choice and one consent box. Styles live in `static/css/pack.css` (no inline styles, per the CSP).
- Header: for signed-in users the "How it works" link is hidden (it points to the home page section), so the "New project" button is no longer cut off at laptop widths.
- No new service or cost (DEC-016).

### DEC-035: Poster Design Studio in the Browser

- Date: 2026-12-28
- The owner asked that people can edit posters themselves, then asked for "a very powerful machine for poster design and editing", where people can edit everything, even from scratch, and the system is very fast.
- New page "Poster studio" (`creative_assets/design/new/` and `design/<id>/`). Editing runs in the browser with Fabric.js 6.9.1 (MIT, vendored in `static/vendor/fabric/`, loaded only on this page), so each change shows at once with no wait for the server. It works with a mouse and with touch.
- What people can do: start from six designs (the three pack layouts plus Bold offer, Minimal and a blank page) in the business's own colours, words and photo; change any text (font, size, weight, italics, capitals, alignment, colour, line and letter spacing; double-tap to type on the poster); add headings, body text, buttons, labels, the business-name badge and the logo; add shapes (box, rounded box, circle, triangle, line, pill, star, photo frame); add, replace, crop-round, flip or set as background any library photo, or upload a new one (with its own rights box); set the background colour or a ready gradient; change size (feed 4:5, square, Status 9:16, wide 16:9) with everything rescaled; move, resize, rotate, layer, duplicate, lock, delete, see-through and shadow; undo and redo; keyboard shortcuts; Download (made in the browser, instant) and Save.
- Fonts: Sora and Inter (JamiiTek) plus Poppins, Montserrat, Playfair Display, Bebas Neue, Pacifico and Oswald (SIL OFL, latin subsets in `static/vendor/fonts/`).
- Save sends the design (canvas JSON, stored in `Poster.design` so the poster can be opened and changed again) and the finished PNG, which the server checks (real PNG, right size) and stores as the poster's JPEG. Pictures in a design must come from the project's own library (no outside addresses). The unsupported-claim check runs on all words in the design, against the pack's facts (or the business profile), and flags the poster "Check text".
- A poster saved from a pack's studio page is added to that pack, so it is in "Download all". Pack posters and library posters open in the studio; "Design a new poster" on the pack page and "Design a poster" in the library start a new one.
- `Poster` gains `layout`, `design` and `updated_at` (added to poster links so browsers show the new picture at once).
- No new service or cost (DEC-016). The old server-side poster form stays for now under its existing address.
- Pack page: posters and posts are shown (download, edit, copy) as soon as they are made, while the video is still being rendered; the page then refreshes every 15 seconds instead of 4. On the free server the video can take many minutes.

### DEC-036: Video Studio That Makes Videos in the Browser

- Date: 2026-12-28
- The owner asked for video editing that works like the poster studio. The first live one-click run showed why it matters: posters and posts were ready in about a minute, but the FFmpeg video was still "joining scenes" after more than 30 minutes on Render's free plan.
- New page "Video studio" (`videos/studio/new/` and `videos/studio/<id>/`), opened from the pack page (Make the video / Edit video) and from Videos. Every scene can be changed: big and small text, length (1.5 to 10 seconds), photo (library or upload with a rights box), how the photo moves (zoom in or out, slide left or right, still), how the text comes in (rise, fade, pop, typing), text place, font, text and panel colours; scenes can be added, duplicated, moved and deleted. For the whole video: shape (vertical, square, wide), quality (standard 720 or HD 1080), brand colour, story bars, business-name badge, end card with call to action, and music from the project's licensed music library (mixed in the browser with fades).
- The preview plays at once on a canvas. "Make video" draws the frames on a canvas on the owner's own device and records them with MediaRecorder (MP4 where the browser supports it, else WebM, with the music track), so a 20-second video takes about 20 seconds and uses no server time. Save uploads the file and the timeline; the server checks it with ffprobe (real video, one video stream, the expected size, up to 90 seconds and 60 MB), copies a WebM once without re-encoding so its length is stored, keeps the timeline in `VideoRender.design` (`source="browser"`) and sets it as the pack's video, so it is in Download all.
- Pictures in a timeline must come from the project's library, and music from its own licensed tracks.
- CSP: `media-src` also allows `blob:`, so the studio can play the video it has just made before it is saved.
- The FFmpeg worker stays for the one-click pack and the server-side video form; the studio is the fast path. No new service or cost (DEC-016).

### DEC-037: Videos Are a Test Feature, Kept for 24 Hours

- Date: 2026-12-28
- The owner decided (his words): leave the video work for now, mark it "under development" or "coming soon", because on a free server it will be hard to compete with large companies. Videos that are made are a test, are not kept, and are deleted within 24 hours whether or not they were downloaded. The studio's effort goes to posters, flyers, business cards, business profiles and celebration cards such as weddings.
- Every video page (Videos, a video, the video studio, the pack's video section and the pack start form) shows a "Coming soon" badge and says that videos are a test and deleted after `VIDEO_KEEP_HOURS` (24) hours. A video's own page gives its deletion time.
- The worker deletes finished or failed videos, record and file, once `VIDEO_KEEP_HOURS` have passed since they were finished (the last save in the studio), when it starts and every 15 minutes. A video still being made is never deleted. A pack that pointed to a deleted video simply has none.
- Video making itself is unchanged: the browser studio, the one-click pack video and the server form still work.

### DEC-038: Flyers, Business Cards, Business Profile and Event Cards; the Owner Chooses What to Make

- Date: 2026-12-28
- The owner parked video work (DEC-037) and asked to put the effort into posters, flyers, business cards, a business profile and cards for celebrations such as weddings. He also asked that a website address leads to the website report and then to the studio, where the person chooses what to make, instead of everyone being sent to posters and a video; and that people without a website can use the studio.
- Flow: a signed-in owner who types a website address on the home page gets a project and a website analysis, and lands on the report. A finished (or failed) report, and the project page, lead to "What do you want to create?" (`projects/<id>/media/create/`). There the owner picks a product and size; the one-click pack stays as one choice ("Quick pack"). A box on that page brings in the website's photos (the same consent as the pack, DEC-033); while they download, the studio asks for new photos every 4 seconds and refills a design nobody has touched. Without a website: "No website? Start with your business name" on the home page opens the project form (`?studio=1`, project name optional) and then goes straight to the chooser; a phone number and email typed in the business details are used in the designs.
- One studio for every product (the Fabric.js poster studio, DEC-035). `Poster` gains `kind` (poster, flyer, card, profile, event) and print formats: `a5` and `a4` (no bleed), `card` (85 × 55 mm with 3 mm bleed, so 91 × 61 mm) and `invite` (5 × 7 in with 3 mm bleed, 133 × 184 mm). Every design canvas is 1080 pixels wide; print kinds keep the paper's shape. Event cards also come in WhatsApp square and Status sizes.
- Several pages: a business card is a front and a back; a business profile has 1 to 12 A4 pages (five to start: cover, about, services, why us with pictures, contact). The design is stored as `{"pages": [...], "info": {...}}`; the saved picture is page 1. The server checks every page like a poster (own pictures only, at most 400 parts a page and 2,400 in all) and the page count per kind.
- Templates (`static/js/design-kinds.js`): flyers (offer, price list, bold promo, clean), cards (navy, gold edge, photo, minimal), profile (corporate, modern, classic) and event cards (classic gold, royal, photo, modern) for weddings, send-offs, kitchen parties, contribution (pledge) cards, birthdays, graduations and other celebrations, in Kiswahili or English. A Details tab holds the words (filled from the business's own facts, or typed by the owner for events); "Put into the design" rebuilds the design with them. Anything we do not know is shown as an example in [brackets]. Template pictures in the Designs tab are drawn live from the owner's own words and photos. Event words are personal and are not checked against the business facts.
- QR codes (website, else a WhatsApp link to the first phone number) are drawn as one vector shape with qrcode-generator 1.4.4 (MIT, vendored in `static/vendor/qrcode/`). New fonts for event cards and the profile: Great Vibes and Cormorant Garamond (SIL OFL).
- Print PDF: made in the browser, no server work (DEC-016, Render free). Each page is drawn again at 300 dpi and saved as a JPEG inside a small PDF written in `design-studio.js`; the page is the paper's size with the bleed, and a TrimBox marks where the printer cuts. On screen a dashed line shows the cut; it is not in the picture, PNG or PDF. PNG downloads the page that is open.
- The classic server-side poster form only offers the social sizes.

### DEC-039: One Studio Dashboard, Like Canva

- Date: 2026-12-29
- The owner asked that touching the studio opens one big, advanced dashboard with everything, where people choose right there, like Canva, because people did not understand where to go. He asked that it be amazing and very fast (under 0.5 seconds), with modern templates of every kind.
- Signed in, the studio's home address (`/`, the "AI Studio" link) is the dashboard; logging in and signing up land there. Guests still see the public home page.
- The dashboard holds: a search box and a business picker ("For"); 17 product tiles filtered by group (social media, flyers, business, celebrations), including wedding, send-off, kitchen party, pledge, birthday and graduation cards, the quick pack and a blank design; a template gallery with real pictures of 24 templates; "Start from your website" (the website report, then designs); my designs from every business, filterable by kind; businesses; photos and logo; a banner to bring in website photos.
- A tile or template opens `studio/new/` (`core:studio_start`), which goes straight to the studio for the chosen business, or first asks who the design is for (a business, or a new one with just a name). The studio takes `template` and `event` so the gallery choice and the kind of celebration open directly.
- The old "What do you want to create?" address now sends people to the dashboard; the report, project page and library link there too.
- Speed: the page uses only the site's own CSS and a small script, no editor code; template pictures are 24 WebP files (177 KB in all) that load lazily; 7 database queries for any number of businesses and designs. Locally the HTML comes back in about 25 ms. Render's free plan still sleeps after a quiet spell, so the first visit after that waits for the server to wake.
- New templates: Gradient flyer, Bold business card, Soft floral and Emerald event cards. Poster templates now use the business's own words and first photo instead of examples when they have them.

### DEC-040: The Studio Works Like a Phone App on Phones

- Date: 2026-12-29
- The owner reminded us that the studio must be highly mobile responsive, because most people will make their designs on their phones.
- The editor on phones (narrower than 761 px, or a phone turned sideways) fills the whole screen like an app. The site header is hidden there (the back arrow returns to the dashboard), the top bar is two short rows (back, name, undo, redo, Save; size, PNG, Print PDF), and the tools are a bottom bar of seven equal buttons with no sideways scrolling.
- The canvas always stays in view. A tool opens as a sheet above the tool bar and the canvas shrinks to fit above it; tapping the same tool again, or the handle on the sheet, closes it. Tapping a part of the design shows its settings as the sheet instead. "Put into the design" closes the sheet so the words show on the design. The canvas does not resize while a finger is moving a part; it waits for the finger to lift.
- Turned sideways, the tools stand on the left and the sheet on the right, so the canvas keeps the height.
- Fields are 16 px on phones so phones do not zoom in when you type. Bigger touch targets for style buttons and colours.
- The dashboard on phones: no sideways page scrolling (the grid could grow past the screen), rows that scroll sideways show no scroll bar, the website box stacks the address and the button, and design pictures stay inside their frame.

### DEC-041: Phase 1 Template Library, Custom Sizes and a Canva-like Dashboard

- Date: 2026-12-29
- The owner showed Canva's template pages as the standard and approved phase 1 of the plan: 60 new templates. He also asked that designs be flexible and adjustable, not fixed, and that the dashboard keep improving to look pro.
- 60 new original templates in Kiswahili, drawn only with shapes, text and the business's own photos (no stock art, no cost), in `static/js/design-themes.js`: 24 social posts (offers, launch, hiring, notice, greetings, quotes, faith, Christmas, New Year, Eid, Jumaa, Easter, Independence Day), 6 YouTube thumbnails, 14 flyers (school, nursery, tuition, crusade, Sunday service, mosque talk, online course, coaching, jobs, two menus, salon, property, party), 8 event cards (save the date, kids and adult birthday, boho, art deco, garden, monogram) and 8 certificates. Together with the earlier 24 there are 84.
- New sizes: YouTube thumbnail (1280 × 720) for posts, and a new kind, Certificate (A4 landscape, print PDF), with its own Details (person, what it is for, issuer, date, two signatures). New event type: save the date.
- Flexible sizes: every template lays itself out from the canvas width and height, so it works at any size; changing the size of an untouched design redraws the template at the new size. Posts can have a custom size, any width and height from 200 to 4000 pixels, with common presets (link post, Facebook cover, YouTube banner, X header, Pinterest). The size is saved with the design.
- Poster templates now show as live pictures like the other kinds. Template pictures in the editor are drawn only when they scroll into view, one at a time, so a long list stays light on phones.
- Dashboard: "Explore what you can make" tiles are pastel cards with a real template picture (22 tiles, adding YouTube thumbnail, custom size, menu, certificate and save the date). Templates are shown in 10 rows by kind, each scrolling sideways with "See all" to open a full grid; search opens the rows and hides rows with no match. Template pictures are WebP files (about 780 KB for all 84) that load lazily.

### DEC-042: Designs Are Kept on the Person's Device

- Date: 2026-12-29
- The owner asked whether people's designs and work could be kept on their own phone instead of his database, and said yes to doing it with a backup file to move them.
- The editor saves designs in the browser's own storage (IndexedDB) on this phone or computer, with a small picture for the dashboard. Photos and logos uploaded in the editor are shrunk in the browser (photos to 1600 px, logos to 800 px) and kept there too. The server keeps accounts, businesses and the website photos it brings in; new designs and uploads no longer go to the database or the file storage.
- A design on the device opens by its id (`?local=…`, checked on the server only for its shape). Opening a design that is not on this device says so and points to the backup.
- Dashboard "My designs" lists the designs on this device, with Delete, "Back up my designs" (downloads one file with every design and photo) and "Restore a backup" (adds the designs from the file; a design already here is kept if it is newer). A line says the designs live on this device.
- Designs saved online before this change stay where they are, untouched, under "Saved online earlier". Opening and saving one keeps a copy on the device; the online copy is not changed or deleted.
- The browser is asked to keep the data (persistent storage), but clearing the browser or changing phones loses it without a backup. Where the browser has no IndexedDB, the editor saves online as before. The quick pack (posters made on the server) is unchanged.

### DEC-043: People Can Delete Designs Saved Online Earlier

- Date: 2026-12-29
- The owner asked that people can delete the designs under "Saved online earlier", so the server gets space back.
- Each design there has a Delete button, and the list has "Delete all (N)" for every design the person saved online. Both ask first in the browser, are sent as POST and only touch the signed-in person's own designs. Each design is deleted on its own so its picture file is removed from storage too.
- Photos and logos kept online are not deleted with the designs, because older designs and the quick pack may use them; they can still be removed one by one in the library.

### DEC-044: Dashboard Hero With Live Tiles

- Date: 2026-12-29
- The owner asked for five strong looks for the top of the dashboard, "active", attractive and pro, and picked the fifth: live tiles.
- The hero keeps its search, business picker and kind chips, and adds a slow moving grid, a greeting by the time of day (morning, afternoon, evening, in the site's time zone), the words "design today?" in moving gold, and four tiles that start a design in one tap: a seasonal pick (New Year from 10 December to 15 January, Easter in March and April, morning posts otherwise), certificates, wedding invitation cards and any size.
- It is CSS only, with no new requests beyond three template pictures already on the server, and no motion for people who ask for less. The other four looks were previews only and are not in the code.

### DEC-045: Public Home Page With A Wall Of Real Templates

- Date: 2026-12-30
- The owner said the public home page was not professional or attractive enough and asked for one better than Canva's. Three looks were built as previews (a moving wall of templates, the studio editor at work, a fan of cards); he picked the wall.
- The page shows real studio templates only, drawn by the studio's own editor for made-up sample businesses and saved as small WebP pictures in `static/img/showcase/` (30 pictures, about 12 KB each). The made-up poster, "Reel video" and caption cards are gone, because video is parked (coming soon) and the cards were not real output.
- Sections: dark hero with the website box and "No website?" link, three tilted rows of templates sliding slowly; "What will you make today?" tiles; Tanzanian holidays row; how it works (`#plans`); features; questions (says video is coming soon); final call to sign up. Every template and tile opens that template in the studio; visitors sign up first and come straight back to it (`signup?next=/studio/new/?...`).
- CSS only (`css/home.css`), no script, no new database queries, no motion for people who ask for less. The old home rules left `studio-theme.css`. Templates with photo spaces are left out of the showcase until it can use real photos.

### DEC-046: Sliding Photos Behind The Home Page Headline

- Date: 2026-12-30
- The owner asked for attractive background photos that slide behind the hero headline, in a style of their own, and to see them first. Three slide styles were built as previews (soft zoom, diagonal curtain, strips); he picked the diagonal curtain with a gold light. He turned down the first photo (a wedding) and picked a woman at her laptop from three new ones.
- Five free Pexels photos (licence checked on pexels.com/license), listed with their Pexels numbers in `static/img/hero/README.txt`. Each tag names what people make (business cards, Status posts, profiles, menus, flyers); no photo is shown as a customer or as backing the studio.
- CSS only for the motion: 6 seconds a photo, 30 second loop, progress bars, a dark shade so the headline stays readable, and no motion for people who ask for less. Phones get 600 px wide crops.
- Speed: only the first photo loads with the page (preloaded, 27 KB on a computer, 14 KB on a phone). `static/js/home.js` marks the hero as loaded after the page's load event, and only then are the other four photos asked for. No new database queries.

### DEC-047: Edit A Template Before Signing Up, Then A Small Sign-Up Window

- Date: 2026-12-30
- The owner asked that visitors start editing a template without an account, and that after about five changes, or when they save, a very smooth window (not a new page) asks them to create an account or log in to continue or save, without losing their work.
- `/studio/try/` opens the same editor for a visitor (`creative_assets/guest.py`). Templates on the home page now link there instead of to sign-up. Signed-in people are sent on to `/studio/new/` as before.
- Nothing is stored on the server for visitors: no project, no design, no upload. The design is kept in their own browser (IndexedDB, DEC-042) under the id `guest`, saved again 1.2 s after each change. Photos they add stay on the device too. No AI runs for visitors.
- `static/js/guest-gate.js` counts changes. After `GUEST_GATE_AFTER` changes (5) the window opens; the first time it may be closed ("Not now, keep editing"), the next time, after as many more changes, it must be answered. `GUEST_GATE_HARD=true` makes the first one required too. Save, PNG, print PDF and adding a photo without device storage always open it.
- The window shows the visitor's own design, has Create account and Log in tabs, and sends the form in the background (`X-Studio-Modal: 1`); sign-up and log-in answer with JSON (`{"ok": true}` or field errors). The same rate limits and password rules apply.
- When the account is ready the page goes to `/studio/claim/`, which uses their latest business or makes one called "Your Business", and opens the editor with `local=<id>&claim=1`. The editor moves the design (and photos) from `guest` to that business on this device and shows a short "You are in" note.
- Limits: a visitor whose browser blocks IndexedDB keeps the design only while the page is open; after sign-up they get a fresh copy of the template.

### DEC-048: "No Website?" Start Card On The Home Page

- Date: 2026-12-30
- The owner said the line under the hero form ("No website? Start with your business name · Free account · No card · Log in") looked hidden and asked for it to stand out with a luxurious look. Three looks were built as previews (a glass card, a gold outline button, a ribbon); he picked the glass card.
- The line is now a frosted glass card with a gold edge, a shop icon, "No website?", one short sentence and a "Start free" button; the whole card is one link to the same start (sign up, then the business-name page). Under it, "Free account" and "No card needed" carry green ticks, then "Have an account? Log in".
- CSS only, no new requests or queries. On phones the button takes the full width of the card.
- Fix the same day: the card and the "Start designing free" button at the bottom first still went to sign-up. The owner pointed out that visitors should start editing first (DEC-047), so both now open the navy business card in the editor for visitors (`/studio/try/?kind=card&format=card&template=navy`), where they type their business name and phone, and the card says no account is needed to start.

### DEC-049: "Start Free" Opens A Template Chooser For Visitors

- Date: 2026-12-30
- After DEC-048, "Start free" opened the navy business card straight away. The owner said it forced everyone to start with that card and asked for a template section first.
- `/studio/try/templates/` (`creative_assets/guest.py`, `guest_choose.html`) shows visitors the same choice signed-in people have on their dashboard: search, groups, every kind of design, "Start from scratch" and all the gallery rows. Each link opens the visitor editor (`/studio/try/?...`), with no account, and the sign-up window comes later as in DEC-047.
- The dashboard and this page share one list (`dashboard.catalog()`), so a new template shows in both. Signed-in people who open the address go to their dashboard's templates. The page makes no database queries.
- "Start free" on the home page card and "Start designing free" at the bottom now open this page.

