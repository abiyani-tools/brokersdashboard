# CDSL forensic check: API and infrastructure of depository-tracking.vercel.app

Checked 5 Dec 2026, ~17:50–18:00 UTC. Read-only: about 60 GET requests to the site, `gh run list` / `gh run view --log` on
the daily and freshness workflows, and the source code. No edits, deploys or database writes.

Source: `exchangesdash-cdsl/dashboard/api/{cdsl,brokers}.js`, `dashboard/middleware.js`, `scripts/build_depository_site.py`,
`deploy/depository-tracking/`. Engine: `brokersdashboard-cdsl/src/live/cdsl_model_publish.py`, `run_cdsl.py`,
`.github/workflows/{daily,freshness}.yml`, `src/live/freshness.py`, `src/live/cdsl_nse_prices.py`.

The deployment matches the local deploy copy: index.html, js/35-cdsl*.js, js/30-brokers.js, js/99-init.js and cdsl.css have
the same hashes live and in `deploy/depository-tracking/`, and the git tree is clean at 2b2b1d02. The deployed `api/cdsl.js` is
the same as `dashboard/api/cdsl.js`. The deployed `api/brokers.js` differs only in `ONLY_BROKERS = ['CDSL']`.

## Summary

| # | Severity | Finding |
|---|---|---|
| 1 | Medium | The freshness workflow does not check CDSL at all: not the tracker, the model or the valuation |
| 2 | Medium | The CDSL model/valuation step has no `id` and no failure step, so a failure is silent. A missing valuation does not fail the step either |
| 3 | Medium | The five /api/cdsl views are cached separately at the edge, so after a new model run the page can mix runs for up to about 65 min. The run doc has no run_id to pin the other views to |
| 4 | Low | `/api/brokers?broker=CDSL&mode=parity` serves the CDSL **model** run as if it were a tracker run: it returns 200 with empty cells, and `runs.parity` in the broker list points at the model run. This is latent: the page always asks for `live` |
| 5 | Low | An unknown `?run=` answers 200 with `null`, `[]` or `{}` instead of 404, and that answer is cacheable at the edge |
| 6 | Low | 4xx/5xx responses carry the public Cache-Control from vercel.json. Edge-cached 404s were observed |
| 7 | Low | `run.json` reports `counts.sb_cdsl_valuation: 0`, a hard-coded value that is misleading. The model run's `as_of_date` is the workbook date, so it never advances |
| 8 | Low | og:image and twitter:image point at exchangesdash.vercel.app. The local og-image.png is shipped but unused |
| 9 | Info | Dead code and settings are shipped: exchange data fetches in 01-data.js and 02-banner-glance.js, middleware PUBLIC_PATHS for cron endpoints, and "Exchanges dashboard" text on the logout page |
| 10 | Info | A bare `/api/brokers` defaults to ANGELONE, so it answers 404 on this site |
| 11 | Info | GitHub ran the scheduled daily jobs 6–8 h late on 5 Dec, so freshness at "08:00 IST" ran at 16:26 IST |

No defect was found in these areas:
- **No data from other brokers leaks.** ANGELONE and GROWW answer 404 `unknown_broker` for summary and prices. `findRun`, `patLines` and `valuationLines` filter `broker_id=eq.CDSL`, so a `?run=` id belonging to another broker cannot be read. The broker list is filtered in the query (`brokers.js:330-333`).
- **No secrets leak.** Error bodies name only the table (`Supabase returned N for sb_runs`) or the env var name. `/api/cdsl.js` runs the function and does not serve its source. `/middleware.js`, `/vercel.json` and `/.vercel/project.json` answer 404.
- **CORS:** the API sends no Access-Control-* headers, so other origins cannot read it from a browser. The page is same-origin, so that is correct.
- **Bad parameters:** a bad view, mode or run (not a UUID) answers 400 on both APIs.
- **A clean page load:** the page loads 8 JS and 4 CSS files, the 5 /api/cdsl views, and 2 /api/brokers views when the tracker is opened. All answered 200. The console showed no errors and no request went to /data.
- **/api/cdsl cannot pick a tracker run:** `latestRun` filters `mode=eq.parity` (`cdsl.js:53`). `?run=<tracker run 9db4b431…>` returns `null` on view=run and `[]` on view=lines.
- **Compression:** responses are Brotli-compressed (`content-encoding: br`).

## 1. API views (live results)

| Request | Status | Size | Notes |
|---|---|---|---|
| /api/cdsl?view=run | 200 | 787 B | run_doc of c8e65cd8; as_of 2026-12-04; counts {evidence 27, valuation **0**, lines 1379} |
| view=lines | 200 | 271 KB | 1,379 rows (matches the count) |
| view=evidence | 200 | 160 KB | 27 rows: 29 inserted, less the 2 'inputs' docs |
| view=inputs | 200 | 70 KB | |
| view=valuation | 200 | 156 KB | daily[-1].date 2026-12-04, close 1434, TTM P/E 59.36 |
| (no view) | 200 | 271 KB | defaults to lines |
| view=bogus / run=not-a-uuid | 400 | 37 B | |
| view=run&run=0000…0000 | **200** | 4 B | `null` (finding 5) |
| view=lines / inputs &run=0000… | **200** | 2 B | `[]` / `{}` |
| /api/brokers?view=brokers | 200 | 441 B | CDSL only; live 9db4b431, parity **c8e65cd8 (the model run)** |
| broker=CDSL view=summary / daily / calibration | 200 | 60 / 68 / 16 KB | live run 9db4b431, as_of 2026-12-04 |
| view=calendar / prices / pat / valuation | 200 | <1 KB | prices `[]`; pat and valuation `run:null` with a reason (CDSL has none: expected) |
| broker=CDSL&mode=parity&view=summary | 200 | 1.1 KB | **run = model run c8e65cd8, panels [], cells []** (finding 4) |
| broker=ANGELONE / GROWW | 404 | ~70 B | `unknown_broker` |
| /api/brokers (no broker) | 404 | 71 B | defaults to ANGELONE (finding 10) |
| bad view / mode | 400 | 51 B | |

**Cache-Control:** `public, max-age=60, s-maxage=300, stale-while-revalidate=3600` (`cdsl.js:29`, `brokers.js:58`,
`vercel.json` headers). Vercel strips `s-maxage` from what the client sees on cacheable responses (`public, max-age=60` was
observed, with `x-vercel-cache: HIT, age: 6`).

**How stale can data be after a new daily run?** The edge serves a copy fresh for 5 min. Between 5 and 65 min old, the next
request still gets the stale copy while the edge refreshes it in the background. A browser can then keep that copy for another
60 s (max-age), and a warm function instance holds its own reads for another 60 s (`brokers.js` CACHE_MS). Worst case: data up
to about 66 min older than the publish. This happens once per URL per region: on a low-traffic site, the first visitor after a
publish usually sees the previous run. Because the publish happens around 13:10 UTC (daily job, see finding 11), this matters
little. The real risk is finding 3.

## Findings

### 1. Medium: the freshness check does not cover CDSL
- **Evidence:** `src/live/freshness.py:45` sets `BROKERS = {"ANGELONE": …, "GROWW": …, "MOSL": …}`, and the check loops only
  over these (`:75-77`, live runs only). Neither the CDSL tracker's live run nor `sb_cdsl_valuation.as_of` nor
  `sb_cdsl_series` is read. The comment in `freshness.yml` says "every broker".
- **Effect:** if the CDSL tracker, the closes or the valuation stop advancing, no alert fires. The CDSL steps in
  `daily.yml:91-122` are all continue-on-error.
- **Fix:** add CDSL to freshness.py. Check three things:
  - the tracker's latest live run `as_of` equals the last NSE day; its inputs are the NSE and BSE cash turnover keys
  - `max(sb_cdsl_series.period_date)` equals the last NSE day
  - `max(sb_cdsl_valuation.as_of)` equals the last NSE day

  The model run's `as_of_date` is the workbook date by design (finding 7), so do not check it.

### 2. Medium: model and valuation step failures and gaps are silent
- **Evidence:** `daily.yml:105-108`. The step has `continue-on-error: true` but no `id:`, and no step like
  "CDSL model not published" exists. The closes step (`:96-100`) and the tracker step (`:118-122`) both have one.
  Separately, `cdsl_model_publish.py:491-492` handles a missing valuation (`valuation is None`) by only logging
  `no closes in sb_cdsl_series: valuation not published` and returning success.
- **Effect:** a parity failure, a Supabase error or a missing valuation leaves the job green, with no summary line and no
  annotation. With finding 1, nothing alerts.
- **Fix:** add `id: cdsl_model` and a failure step that writes `::warning` plus a `$GITHUB_STEP_SUMMARY` line, like the
  other steps. Make `run_cdsl_model.py` exit non-zero when the valuation is not published.

### 3. Medium: mixed runs across views after a new model run, and no run_id to pin them
- **Evidence:**
  - `js/35-cdsl.js:99` fetches `/api/cdsl?view=${view}` five times with no `run=`. Each URL is a separate edge cache entry with its own age.
  - The run doc served by view=run (the evidence payload `run_doc`) has **no `run_id` field**: the keys are as_of, notes, broker, counts, parity_*, switches_*, engine_version, workbook_sha256, valuation_note.
  - On 4–5 Dec the model published three runs: 04e1a097, then c8e65cd8. The evidence count changed from 14 to 29 between them (logs of runs 47384788776 and 47518928000).
- **Effect:** for up to about 65 min after a new model run, the page can show lines from one run with inputs or evidence from
  another. The browser recomputes scenarios from `inputs` (`35-cdsl-model.js`), so its figures may not tie to the lines on
  show.
- **Fix:** in `cdsl.js:69`, return `{...runDoc, run_id: run.run_id, started_at: run.started_at}`. The page then fetches
  `view=run` first and passes `run=<id>` to lines, evidence and inputs. Those URLs never change, so `s-maxage` can be a day.
  Keep the short TTL for view=run and view=valuation only.

### 4. Low (latent): a mode collision on /api/brokers for CDSL
- **Evidence:**
  - `brokers.js:245` `findRun` selects `mode=eq.${mode}` for the broker only. The CDSL model writes `sb_runs` with `mode='parity'` (`cdsl_model_publish.py:448`), and the tracker writes `mode='live'` (`run_cdsl.py:61`).
  - Live: `?broker=CDSL&mode=parity&view=summary` returns 200 with `run.code_version "cdsl_model engine (b8bfea430abd) costs_v2"`, `panels: [], cells: []`. view=daily returns `rows: []`.
  - `?view=brokers` lists `runs.parity = c8e65cd8` (`brokers.js:336-338`).
- **Not triggered today:** `js/30-brokers.js:74` fixes `BRK.mode = 'live'`, and no UI toggles it.
- **The reverse is safe:** /api/cdsl cannot pick a tracker run (see "No defect was found" above). But if the tracker ever
  published a 'parity' run, `latestRun` (`cdsl.js:53`) and `latest_model_run` (`cdsl_model_publish.py:424`) would treat it
  as the model run, and the hash comparison would trigger a re-publish.
- **Fix:** give the model its own mode, for example `mode='model'`. Change `cdsl_model_publish.py:448`, `:424` and
  `cdsl.js:53`, and widen the sb_runs mode check if one exists. Or, in brokers.js, filter `code_version=not.like.cdsl_model*`
  (or answer 400 for `mode=parity`) when the broker is CDSL.

### 5. Low: unknown run id → 200 (null / [] / {})
- **Evidence:** `cdsl.js:69-70`: `view=run&run=00000000-…` returns 200 `null`, lines returns `[]` and inputs returns `{}`, each with
  public Cache-Control. `brokers.js:403` similarly returns 200 `run:null` for an unknown `run`.
- **Effect:** a mistyped or deleted run id looks like an empty model.
- **Fix:** when `runId` is given and `latestRun` returns null, answer `404 {error:'unknown run'}`. The no-run-yet case
  (no runId) can stay 200.

### 6. Low: error responses carry the public cache header
- **Evidence:** `vercel.json` headers apply `public, max-age=60, s-maxage=300, stale-while-revalidate=3600` to every
  response on /api/cdsl and /api/brokers.
  - 400 responses showed the full header.
  - 404 responses showed the stripped form (`public, max-age=60`), which means the edge treats them as cacheable.
  - A 502 from a Supabase blip (`cdsl.js:87`, `brokers.js:406`) would carry the same header, and the browser may hold it for 60 s.
- **Fix:** drop the `headers` entries for /api/* in vercel.json (the functions already set Cache-Control on 200). In the
  error branches, set `Cache-Control: no-store`.

### 7. Low: run doc `counts.sb_cdsl_valuation: 0` and a static model as_of
- **Evidence:**
  - `cdsl_model_publish.py:303` hard-codes `'sb_cdsl_valuation': 0`. The run doc's own `valuation_note` explains that valuation rows are not tied to the run, so this is by design, not a counting bug.
  - `counts.sb_cdsl_evidence` is 27 while 29 rows are written (the 2 'inputs' docs, `:427-430`).
  - `as_of(fx)` = workbook mtime (`:81-82`), so `sb_runs.as_of_date` for the model stays 2026-12-04 until the workbook changes.
- **Fix:** drop the `sb_cdsl_valuation` key from counts, or rename it (for example `valuation: 'daily, see sb_cdsl_valuation'`).
  Label the run as_of in the UI as "workbook as of". Take the date shown for the valuation from `daily[-1].date`.

### 8. Low: link-preview image is on the other site
- **Evidence:** the live index.html lines 13 and 17 point `og:image` and `twitter:image` at
  `https://exchangesdash.vercel.app/og-image.png`. That URL answers 200 today, but it shows the ExchangesDash image and
  depends on that site. `build_depository_site.py:61-64` rewrites the title and description but not the image. The local
  `/og-image.png` (62 KB) is deployed and listed in the middleware PUBLIC_PATHS, but nothing references it.
- **Fix:** in `index_html()`, rewrite both image meta tags to `https://depository-tracking.vercel.app/og-image.png`, and ideally
  make a CDSL-branded image.

### 9. Info: dead code and settings shipped
- `js/01-data.js:35,155-168` and `js/02-banner-glance.js:9,18,65,206,218` reference `./data/*.json`, `/api/live` and
  `/api/revenue`. All of these answer 404 here. They were not requested during a page load or the tracker view, so they are
  dead, not broken.
- `middleware.js:45-47` lists `/api/trigger-live-polls` and `/api/trigger-scheduled`, which do not exist here. `:257` says
  "Exchanges dashboard".
- The middleware runs on every request but enforces nothing, because AUTH_REQUIRED is not set (`/auth/login` answers 404,
  so it passes through).
- Note: if AUTH_REQUIRED were ever set, AUTH_URL would have to be this origin.

### 10. Info: bare /api/brokers → 404
- `brokers.js:378` defaults to `ANGELONE`. Default to the first entry of `ONLY_BROKERS` when it is set.

### 11. Info: GitHub ran the scheduled jobs late
- The cron is `50 0` and `5 2` UTC. On 5 Dec the scheduled runs started at 08:30:52Z and 10:31:47Z (runs 47499489763 and
  47509836273), and the freshness check (cron `30 2`) started at 10:56:53Z. These are known GitHub delays (PLAN 4.1), but they
  push every CDSL publish to the afternoon IST.

## 3. Daily job, CDSL steps (last 8 runs, all green)

| Run | Start (UTC) | Closes step | Model | Valuation as_of | Tracker |
|---|---|---|---|---|---|
| 47384788776 | 4 Dec 17:14 | (no output line) | **published 04e1a097** (evidence 14) | 2026-12-04 | not enabled |
| 47421181078 | 4 Dec 20:41 | – | unchanged (1ce2c654…) | 2026-12-04 | – |
| 47444020032 | 4 Dec 23:06 | – | unchanged | 2026-12-04 | – |
| 47471578651 | 5 Dec 03:08 | 0 new sessions (latest 2026-12-04) | unchanged | 2026-12-04 | – |
| 47499489763 | 5 Dec 08:30 (sched) | 0 new | unchanged | 2026-12-04 | – |
| 47509836273 | 5 Dec 10:31 (sched) | 0 new | unchanged | 2026-12-04 | – |
| 47518928000 | 5 Dec 12:18 | 0 new | **published c8e65cd8** (evidence 29) | 2026-12-04 | – |
| 47522867418 | 5 Dec 13:03 | 0 new | unchanged (c27c61b6… = c8e65cd8) | 2026-12-04 | **published live 9db4b431** as of 2026-12-04 (cells 229, daily 540, calib 75) |

- **No "NSE archive blocked":** the closes step succeeded every time, and its failure step was skipped. `cdsl_nse_prices.fetch`
  raises on any non-404 HTTP error, so a block would fail the step and trigger the warning step (`daily.yml:96-100`). It does
  not fail silently.
- **The valuation as_of has not advanced, but correctly so:** 4 Dec 2026 (Friday) is the last trading day before the checks on
  5 Dec (Saturday). Whether it advances can only be confirmed after the 8 Dec run; see finding 1 for why nothing would flag it
  if it did not.
- **The model is "unchanged" as designed:** the content hash ignores the code version. The two new runs on 4–5 Dec came from
  content changes (evidence went from 14 to 29 rows).
- **sb_cdsl_valuation 0 in counts is not a counting bug:** it is hard-coded (finding 7). The table is written every day
  (`valuation published for 2026-12-04` in every run).
- **The tracker is enabled from 5 Dec:** `CDSL_TRACKER_PUBLISH` was set at 13:02:57Z, and only run 47522867418 published a
  tracker run.

## 4. Static assets

- **All referenced files answer 200:** base, style, brokers and cdsl CSS; the 8 JS files; favicon.ico, favicon-16/32,
  apple-touch-icon; tusk-investments-emblem.png (used); og-image.png.
- **Fonts:** Google Fonts are loaded through `@import` in `style.css:3` (IBM Plex Sans, Plex Sans Condensed and Plex Mono). The
  index.html `preconnect` tags therefore help.
- **404s:**
  - `/tusk-exchange-logo.png` was correctly dropped, and nothing references it.
  - `/robots.txt` is missing: Info.
- **Unused shipped files:** og-image.png (finding 8), and the dead exchange code paths in 01-data.js and 02-banner-glance.js
  (finding 9).
- **Middleware:** passes through, because AUTH_REQUIRED is not set, so the site is public as intended. `/auth/*` answers 404
  as a result.
