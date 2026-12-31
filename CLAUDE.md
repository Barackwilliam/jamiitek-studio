# CLAUDE.md — JamiiTek AI Marketing Studio (studio.jamiitek.co.tz)

Faili hili ni "kumbukumbu" ya project. Linasomwa kiotomatiki mwanzoni mwa kila session. Ni chanzo kikuu cha ukweli kuhusu project hii: lisome kwanza, liamini, na liweke likiwa sahihi.

## 🔒 SHERIA ZA KUDUMU (Claude: soma na fuata hizi kila session)

**A. Mwanzo wa session**
1. Soma faili hili lote kabla ya kufanya kitu chochote.
2. Kama sehemu zilizo chini bado zina `[placeholders]`: project hii haijaandikiwa bado. Chunguza code (folders, package.json/requirements, config files), jaza kila sehemu, commit na push, kisha nieleze kwa ufupi ulichojaza.
3. Kama faili tayari limejazwa: nieleze kwa mistari 3-5 hali ilivyo sasa na hatua inayofuata, kisha niulize tuanze na nini. Usianze kazi kabla sijajibu.
4. Usisome files nyingi bila sababu. Soma tu zinazohitajika kwa kazi iliyopo, ili kuokoa token.

**B. Wakati wa kazi**
1. Fuata Maamuzi muhimu na Conventions zilizo hapa chini. Usizijadili upya bila sababu.
2. Ukitaka kufanya kitu kinachopingana na faili hili, niulize kwanza.
3. Kabla ya mabadiliko makubwa (kufuta files, kubadilisha database schema, kubadilisha stack, ku-install dependencies mpya), nieleze mpango kwa ufupi na usubiri nikubali.
4. Kazi ikiwa na hatua nyingi, fanya hatua moja baada ya nyingine na uthibitishe kila moja inafanya kazi.
5. Majibu yawe mafupi na ya moja kwa moja. Usirudie code nzima kama umebadilisha mistari michache tu.

**C. Ku-update faili hili (kiotomatiki)**
1. Kila unapokamilisha kazi kamili (feature, bug fix, refactor, au badiliko la muundo), update faili hili KABLA ya ku-commit, na mabadiliko yake yaingie kwenye commit ile ile.
2. Sehemu za ku-update: Hali ilivyo sasa; Hatua zinazofuata; Maamuzi muhimu (uamuzi + sababu, mstari mmoja); Bugs zinazojulikana; Stack / Muundo / Commands / Env vars ikiwa zimebadilika.
3. Usi-update kwa kila badiliko dogo (typo, mstari mmoja). Ni kwa kila kazi iliyokamilika tu.
4. Nikisema "tumemaliza", fanya update ya mwisho, commit, push, kisha nionyeshe kwa ufupi ulichobadilisha.

**D. Ubora wa faili hili**
- Andika hali ya sasa tu, sio historia ("leo tulifanya…" hapana).
- Lisizidi mistari ~200. Likikaribia, fupisha na ondoa maelezo yaliyopitwa na wakati.
- Usiguse sehemu ambazo hazijabadilika.
- KAMWE usiweke password, API keys, tokens, au data binafsi humu.

**E. Git**
- Commit messages ziwe wazi, kwa mfano: `feat: ongeza login ya Google`, `fix: rekebisha hesabu ya bei`.
- Usi-push kwenye `main` moja kwa moja kama project inatumia branches. Angalia sehemu ya Conventions.
- Usi-commit `.env` au files zenye siri.

## 📌 Project ni nini
JamiiTek AI Marketing Studio inageuza taarifa za tovuti ya biashara (au jina la biashara bila tovuti) kuwa vitu vya matangazo: ripoti ya tovuti, concepts na scripts za AI, posta, flyers, business cards, kadi za matukio, business profile, na video za majaribio. Ni studio kama Canva (templates + editor kwenye browser). Ni bidhaa tofauti ya JamiiTek (repo, Render na database yake) iliyounganishwa na JamiiTek Manage kwa API + SSO, na inatoa posta za mfano kwa LeadScout.

## 🛠️ Tech stack
- Lugha: Python 3.13 (Docker), JavaScript ya kawaida
- Frontend: Django templates + HTML/CSS/vanilla JS (`static/js/design-studio.js`, `studio-store.js` = IndexedDB, `guest-gate.js`, `home.js`)
- Backend: Django 5.2 LTS, gunicorn (worker 1, threads 4), WhiteNoise, BeautifulSoup, Pillow, FFmpeg (video)
- Database: SQLite kwa default; PostgreSQL/Supabase ikiwa `DATABASE_URL` (RLS `DJANGO_DB_ENABLE_RLS`, transaction pooler `DJANGO_DB_TRANSACTION_POOLER`)
- Auth: Django auth (jina, email, password moja; login kwa email); admin kwa SSO ya Manage (`/admin/login/`, `/sso/manage/`)
- Hosting / Deploy: Render free, Docker container MOJA (web + `run_worker`, `deploy/start.sh`)
- Huduma za nje: AI ya maandishi kupitia adapter ya OpenAI-compatible (`integrations/ai/`, provider yoyote kwa env), Supabase Storage (S3, faili binafsi), FFmpeg

## 📁 Muundo wa project
```
config/                  # settings (moja, inaendeshwa na env), urls
apps/core/               # home ya umma (landing.py, showcase, hero), dashboard ya studio, health, admin_summary, pitch_poster
apps/accounts/           # sign up / log in (JSON kwa dirisha la guest)
apps/projects/           # miradi ya kila mtumiaji
apps/website_analyzer/   # uchambuzi salama wa tovuti (SSRF), guest scan /scan/, ripoti
apps/business_profiles/  # taarifa za biashara zilizothibitishwa na mtumiaji (zenye chanzo)
apps/marketing_content/  # concepts na scripts za AI kutoka taarifa zilizothibitishwa tu
apps/creative_assets/    # maktaba ya picha, posta, design studio, templates, guest.py (kuhariri kabla ya kujisajili)
apps/media_production/   # video kwa FFmpeg (majaribio, zinakaa saa 24)
apps/content_packs/      # "one-click content pack"
integrations/ai/         # adapter ya AI (openai_compatible.py, registry.py)
docs/                    # ARCHITECTURE, DECISIONS (DEC-001..048), PROJECT_STATUS, TASKS, TESTING, REQUIREMENTS
AGENTS.md, AI_PROJECT_GUIDE.md, PROJECT_MASTER.md  # sheria za jumla na maono; soma tu kwa kazi kubwa
Dockerfile, deploy/start.sh  # Render
```

## ▶️ Jinsi ya ku-run
```
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && cp .env.example .env
```
```
python manage.py migrate && python manage.py runserver   # worker: python manage.py run_worker
```
```
docker build .   # Render inajenga Dockerfile; start = deploy/start.sh (migrate → worker → gunicorn)
```
```
DJANGO_DEBUG=true python manage.py check && DJANGO_DEBUG=true python manage.py test   # ~521 tests (Des 30)
```

## 🔑 Environment variables
Majina tu, bila values (`.env.example`, Render → Environment).
- `DJANGO_SECRET_KEY DJANGO_DEBUG DJANGO_ALLOWED_HOSTS DJANGO_CSRF_TRUSTED_ORIGINS DJANGO_TIME_ZONE DJANGO_LOG_LEVEL DJANGO_SECURE_* DJANGO_TRUST_PROXY_SSL_HEADER DJANGO_TRUSTED_PROXY_COUNT DJANGO_STATIC_* DJANGO_MEDIA_ROOT RENDER_EXTERNAL_HOSTNAME`: msingi
- `DATABASE_URL DJANGO_DB_CONN_MAX_AGE DJANGO_DB_SSL_REQUIRE DJANGO_DB_ENABLE_RLS DJANGO_DB_TRANSACTION_POOLER DJANGO_SQLITE_PATH`: database
- `STORAGE_S3_BUCKET STORAGE_S3_ENDPOINT_URL STORAGE_S3_REGION STORAGE_S3_ACCESS_KEY_ID STORAGE_S3_SECRET_ACCESS_KEY`: Supabase Storage (bila bucket = diski ya container)
- `AI_TEXT_BASE_URL AI_TEXT_API_KEY AI_TEXT_MODEL AI_TEXT_PROVIDER_NAME AI_TEXT_TIMEOUT AI_TEXT_REASONING_EFFORT AI_TEXT_DATA_NOTICE AI_REPORT_* AI_PACK_MAX_OUTPUT_TOKENS`: AI ya maandishi
- `GUEST_SCANS_PER_DAY GUEST_SCANS_PER_IP_PER_DAY GUEST_SCAN_MAX_PAGES GUEST_SCAN_FINDINGS_SHOWN GUEST_SCAN_KEEP_DAYS GUEST_GATE_AFTER GUEST_GATE_HARD`: wageni bila akaunti
- `FFMPEG_PATH FFPROBE_PATH FFMPEG_THREADS VIDEO_KEEP_HOURS MAX_IMAGE_BYTES MAX_AUDIO_BYTES RUN_WORKER_IN_WEB WEB_CONCURRENCY GUNICORN_*`: media na seva
- `JAMIITEK_ADMIN_KEY`: `/api/admin/summary/` ya Manage; = `STUDIO_ADMIN_KEY` kwenye JamiiTek
- `MANAGE_SSO_SECRET MANAGE_SSO_URL MANAGE_SSO_AUDIENCE`: SSO; secret = `STUDIO_SSO_SECRET` kwenye JamiiTek
- `PITCH_API_KEY`: `/api/pitch-poster/` kwa LeadScout; = `STUDIO_PITCH_KEY` kwenye LeadScout

## 🧭 Maamuzi muhimu
Maamuzi kamili yako `docs/DECISIONS.md` (DEC-001 hadi DEC-048); hapa ni muhtasari.
- Bajeti sifuri (DEC-016): zana za bure/open-source na free tiers tu, leseni ikaguliwe; providers wabadilishwe kwa urahisi (DEC-011, DEC-021 adapter ya OpenAI-compatible).
- Usahihi kwanza (DEC-002, DEC-020): maudhui yatoke kwenye taarifa zilizothibitishwa na mtumiaji zenye chanzo; AI isibuni bei, testimonials, vyeti.
- Usalama (DEC-005, DEC-024): ulinzi wa SSRF kwenye uchambuzi wa tovuti, faili binafsi kwenye storage ya siri.
- Hosting (DEC-025): Render free, container moja (web + worker), gunicorn worker 1 ili RAM ibaki ndani ya 512MB.
- Supabase kwa Postgres na storage (DEC-018) wakati `DATABASE_URL`/`STORAGE_S3_BUCKET` zimewekwa.
- Posta/video bila AI ya picha (DEC-022, DEC-023): templates + FFmpeg; video ni kipengele cha majaribio, zinafutwa baada ya saa 24 (DEC-037).
- Rangi na header/footer za JamiiTek (DEC-029, DEC-032), footer fupi (DEC-030).
- Studio kama Canva: dashibodi moja (DEC-039), simu kama app (DEC-040), templates za awamu 1 + ukubwa maalum (DEC-041).
- Designs zinahifadhiwa kwenye kifaa cha mtu (IndexedDB, DEC-042); designs za zamani mtandaoni zinaweza kufutwa (DEC-043).
- Guest scan bure, akaunti kwa studio kamili (DEC-027); kuhariri template kabla ya kujisajili, kisha dirisha dogo la kujisajili (DEC-047); kadi ya "No website?" (DEC-048).
- Bidhaa tofauti ya JamiiTek: repo, Render na database yake, imeunganishwa na Manage kwa API + SSO (mmiliki, Des 31 2026, sheria ya bidhaa zote).

## 📐 Conventions
- Naming: snake_case (Python), apps kwa jina la eneo (`creative_assets`, `media_production`).
- Mtindo wa code: kila uamuzi mpya = DEC mpya kwenye `docs/DECISIONS.md`; ushahidi wa majaribio kwenye `docs/PROJECT_STATUS.md`; tests kwenye `apps/<app>/tests/`; usiseme kipengele kinafanya kazi bila ushahidi (AGENTS.md).
- Lugha ya UI: Kiingereza (maudhui ya mtumiaji yanaweza kuwa Kiswahili au Kiingereza).
- Git workflow: branch `claude/<jambo>` → PR kwenda `main` → mmiliki anaunganisha.
- Epuka: huduma za kulipia; kubuni taarifa za biashara; kuondoa ulinzi wa SSRF; kutegemea free hosting kwa rendering nzito.

## ✅ Hali ilivyo sasa
Imekamilika (kwa tests, kulingana na `docs/PROJECT_STATUS.md`):
- Salamu ya Mwaka Mpya 2027 (fataki + kadi, SW/EN, mara moja kwa kila kikao, inajifunga baada ya sekunde 8): `static/js/newyear.js`, inapakiwa na `templates/base.html`. Template inaipakia tarehe 1-7 Jan 2027 tu (saa za EAT, wiki 1 kwa ombi la mmiliki), JS inajizima 8 Jan 00:00 EAT; ondoa baada ya hapo.
- Msingi wa Django, akaunti, miradi, uchambuzi wa tovuti za HTML + guest scan, business profile, concepts/scripts za AI, maktaba ya picha + posta, video za MP4, content pack
- Design studio ya browser, templates za awamu 1, dashibodi kama Canva, designs kwenye kifaa, home ya umma yenye templates halisi na picha zinazoteleza, kuhariri kabla ya kujisajili, kadi ya "No website?"
- SSO ya Manage + `/api/admin/summary/`, `/api/pitch-poster/` kwa LeadScout
Inaendelea:
- PR #46 (branch `claude/start-free-picker`): kuchagua template kabla editor haijafunguka — inasubiri ndiyo ya mmiliki

## 🐛 Bugs zinazojulikana
- GitHub Actions (`.github/workflows/tests.yml`) zinasimama kabla ya hatua yoyote (kwa mujibu wa PROJECT_STATUS; sababu haijathibitishwa, huenda ni mipangilio ya account).
- `docs/PROJECT_STATUS.md` inajipinga: sehemu moja inasema Supabase haijaunganishwa (SQLite ya muda inapotea kila restart), nyingine inasema Supabase halisi imethibitishwa Render. Pia inasema repo ni private, GitHub inaonyesha public. Haijathibitishwa hapa.
- AI halisi ya maandishi (ripoti kamili 4.11) na bucket halisi ya Supabase Storage hazijajaribiwa (PROJECT_STATUS).

## 🎯 Hatua zinazofuata (kwa kipaumbele)
1. Kuthibitisha Render ya studio inatumia Supabase (data isipotee kwenye restart) na bucket ya storage.
2. Kujaribu AI ya maandishi na provider halisi wa bure.
3. Kuamua PR #46.
4. Maamuzi yaliyo wazi (PROJECT_STATUS 5.2): vikomo vya matumizi/usajili, lugha za kuanzia (Kiswahili + Kiingereza zimependekezwa).

Ilisasishwa mwisho: 2026-12-31
