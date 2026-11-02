# Letterboxd Wrapped V2

An editorial film annual built from a public Letterboxd diary. Choose a calendar year to explore watches, known hours, ratings, rewatches, favorites, lowest-rated films, genres, directors, cast, release decades, TMDB keywords and recommendations. Warm paper, serif display typography, contact sheets and restrained green/orange/blue accents keep the films central. The creator signature, **by rafa**, persists throughout.

## Screenshots

Run the browser checks to generate screenshots in `artifacts/`:

- `landing-375.png`, `landing-768.png`, `landing-1440.png`
- `annual-375.png`, `annual-768.png`, `annual-1440.png`
- Real-data repair checks: `rafookie-live-opening.png`, `rafookie-live-favorites.png`

The responsive `annual-*.png` screenshots use explicit synthetic test fixtures. The `rafookie-live-*.png` screenshots show the actual public diary results. Landing artwork is CSS illustration, not fabricated film posters. Replace the screenshot placeholders here with real, consented annual images when available.

## Local setup

Python 3.9+ (3.11+ recommended) and Node 18+.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
npm ci
cp .env.example .env
```

Edit `.env` to set your TMDB v3 API key. It is optional: without it, the app returns a diary-only annual with explicit missing-data states.

Terminal 1:

```bash
source .venv/bin/activate
python app.py
```

Terminal 2:

```bash
npm run dev
```

Open **http://localhost:3000**. Vite proxies `/api` to Flask at `127.0.0.1:5000`; the frontend never receives the TMDB key.

Environment variables:

| Variable | Purpose |
| --- | --- |
| `TMDB_API_KEY` | Optional TMDB v3 key, used only by the backend |
| `TMDB_CACHE_PATH` | SQLite cache location; default `.cache/tmdb.sqlite3` |
| `PLAYWRIGHT_BROWSERS_PATH` | Optional alternative Chromium installation directory |
| `LOG_LEVEL` | Structured diagnostics level, default `INFO`; `DEBUG` includes the first parsed diary entry |

## Architecture and API

React + Vite + Framer Motion remain the frontend. `App.jsx` owns request state and polling; `Home` handles input; `Loading` displays backend stages and an early diary preview; `Annual` assembles the editorial sections from reusable film, ranking and section components. Shared CSS variables define the design system. Reduced motion, semantic headings, visible keyboard focus, a skip link and mobile layouts are included.

Flask runs two background jobs at a time, with in-memory state and one-hour retention. Busy servers reject additional work rather than building an unlimited queue. This is deliberately a **single-process** architecture; run one API worker. Production requires a WSGI server, a reverse proxy serving `dist/` and forwarding `/api`, and access/rate controls appropriate to deployment. `vite preview` only previews the static build and does not proxy the backend.

1. `POST /api/wrapped` with `{"username":"your_username","year":2026}` → HTTP 202, `{"job_id":"..."}`.
2. `GET /api/wrapped/:jobId/status` → `status`, `stage`, `progress`, `message`, `completed`, `total`, optional `preview` or structured `error: {code, message}`.
3. `GET /api/wrapped/:jobId` → final annual on completion; HTTP 202 while running, 422 on failure, 404 when missing.

The diary stage has indeterminate progress because the total is not known yet. Enrichment reports completed unique films; the overall percentage reflects stage completion, not estimated elapsed time. A basic year-scoped preview appears immediately after diary extraction. Recommendations are assembled locally from already retrieved metadata; they add no further requests.

## Performance changes

- **HTTP first** with a reusable session, using Letterboxd’s current `/{username}/diary/` route and following its actual pagination links. Every response is validated before parsing. A blocked/challenged response falls back to one reusable browser/context/page for that diary. No per-page Chromium launch, fixed three-second sleeps or per-film Letterboxd requests.
- **Four enrichment workers per job**, with session connection reuse per worker. Repeated watches enrich once.
- **Persistent SQLite cache** for title/year searches (including successful no-match responses) and movie-ID detail requests, expiring after 30 days. Credentials are never cache keys.
- Credits, keywords and recommendations are appended to a single TMDB details request.
- Bounded retries for transient HTTP failures and 429, capped server-requested backoff, connection/read timeouts, and partial results on film-level failures.
- Responsive polling replaces the giant blocking POST. Frontend request timeouts and a 20-minute job deadline prevent indefinite loading.

Repair measurements for `rafookie`: 190 entries over four HTTP pages; 14 watches in 2026; 13 matched films. Full pipeline: 3.20 seconds. Direct API request including polling: 2.44 seconds with the metadata cache warm. These are individual local observations, not a performance guarantee; diary size, network conditions, caches and access affect runtime. Worker threads cannot forcibly interrupt an underlying job after the public timeout; outstanding bounded requests finish in the background.

## Data semantics

- Calendar filtering uses **watch date**, not release year; every displayed statistic is scoped to that calendar year.
- Every diary entry counts as a watch, including repeated viewings. Rewatches count Letterboxd's explicit rewatch marker; repeats are not silently relabeled.
- Favorites/lowest-rated contact sheets show each film once, with its latest rated entry that year.
- Unrated watches are excluded from average and distribution; missing runtime is not estimated. Known hours show runtime coverage.
- Genres show percentage of watches with known genres and can overlap. Release decades use actual release years. Actor counts cover TMDB's first five credited cast members.
- Taste uses actual TMDB keywords. Letterboxd/Nanocrowd theme scraping was removed.
- Recommendation seeds are distinct highly rated films; repeat watches do not multiply scores. Recommendations exclude normalized watched titles across the entire diary and known watched TMDB IDs. Reasons explicitly describe TMDB relationships to rated seed films.
- All years discovered in the diary are included in the result contract; an empty selected year reports available years. The selector defaults to the current calendar year and supports previous years.

## Tests and build

```bash
python test_logic.py
python -m unittest discover -s tests -p 'test_*.py' -v
npm test
npm run build
```

With Vite running, run the browser suite:

```bash
PYTHONPATH=. python tests/browser_smoke.py
```

It checks landing, loading with progress and preview, success, partial data, missing posters, errors and retry at **375 / 768 / 1440 px**, checks horizontal overflow and JavaScript exceptions, and saves screenshots. Backend tests also use saved representative live diary markup and boundary fixtures to cover current title/date/year/rating/rewatch/like parsing, valid empty pages, challenges, changed markup, not-found/private classification, HTTP-first acquisition, browser reuse, timeouts, TMDB failures/missing credits and structured API errors. `npm test` checks frontend error-code mapping. Browser APIs are mocked so tests need no Letterboxd or TMDB credentials.

Opt-in live checks (not part of network-free CI):

```bash
PYTHONPATH=. python tests/live_smoke.py --username rafookie --diary-only
PYTHONPATH=. python tests/live_smoke.py --username rafookie --year 2026
# With Flask running:
PYTHONPATH=. python tests/live_api_smoke.py
# With Flask and Vite running:
PYTHONPATH=. python tests/live_browser_smoke.py
```

The API and browser repair checks target the captured 2026 diary; their assertions may need updating if the live diary changes. Structured acquisition failures distinguish `PROFILE_NOT_FOUND`, `PRIVATE_PROFILE`, `LETTERBOXD_BLOCKED`, `LETTERBOXD_TIMEOUT`, `LETTERBOXD_CHANGED`, and `NO_DIARY_ENTRIES`. TMDB failures are reported as `TMDB_ERROR` in partial-result enrichment diagnostics; they do not become Letterboxd errors. Internal failures use `INTERNAL_ERROR` with a safe public message. All API errors use `{ "error": { "code": "...", "message": "..." } }`.

CLI generation:

```bash
python main.py your_username YOUR_TMDB_V3_KEY --year 2026 --out wrapped.json
```

Omit the key for diary-only output. `--limit 20` limits enrichment to 20 unique films while retaining all diary statistics. The UI no longer silently imports `/wrapped.json` on startup.

## Limitations and data sources

- Letterboxd is an external public website, not an official diary API. Access blocks, private profiles and selector changes can prevent extraction; the app reports a useful failure instead of fabricating an annual. Respect the site's terms and access restrictions. There is no stealth/challenge bypass.
- The initial implementation used the legacy `/films/diary/` URL, which returned a Cloudflare 403 challenge. Repair verified that the canonical `/diary/` URL returns HTTP 200 for `rafookie`, parsed all 190 entries, completed TMDB enrichment, returned real annual JSON via the job API, and rendered it through the actual frontend. A genuinely nonexistent username returned `PROFILE_NOT_FOUND`; a year without entries returned `NO_DIARY_ENTRIES`. Access can still vary by client/network.
- Pagination is capped at 200 pages; exceeding it fails explicitly rather than silently truncating statistics. Reading the entire diary also enables all-history recommendation filtering.
- TMDB title matching can be ambiguous, particularly remakes/translations. Unmatched or unavailable enrichment remains partial. Recommendations cannot exclude films watched but never logged in the diary; cross-year title translations may evade title filtering.
- Jobs disappear on server restart and cannot be shared as permanent links. The UI's back action stops polling; it does not forcibly cancel running Python workers.
- Clipboard access depends on browser permissions/secure context; a selectable-text fallback is provided. Image export is intentionally omitted; the summary composition is available without a fragile export button.
- Genre, actor, runtime and keyword coverage is limited by TMDB records. Empty sections are honest empty states.

Data: [Letterboxd](https://letterboxd.com/) public diary entries and [TMDB](https://www.themoviedb.org/) metadata/poster artwork. This product uses the TMDB API but is not endorsed or certified by TMDB. TMDB batching/backoff follow the [append-to-response](https://developer.themoviedb.org/docs/append-to-response) and [rate-limiting](https://developer.themoviedb.org/docs/rate-limiting) guidance.
