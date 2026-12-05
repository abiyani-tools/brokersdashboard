"""Freshness check (08:00 IST): is every broker's latest published run as of the last trading day, and did the Groww IR
archive capture the page today?

1. Published runs. Target: AB wants day D's ADR published by 06:00 IST on D+1; since MCX's contract count only lands at
06:00-07:15 IST on D+1, daily.yml runs at 06:20 and 07:35 IST and this check at 08:00 IST (3 Dec 2026). The target day is the last date in
ExchangesDash's NSE file (the file only has trading days, so holidays and weekends need no list). Each broker's latest
'success' live run in sb_runs is compared with it. When a broker is behind, the cause is named:
  - upstream: an input series in the lake ends before the target (e.g. MCX contracts, filled a day late), or
  - pipeline: the lake has every series through the target but no run published it (run late, crashed or blocked).
If the NSE file itself ends before the previous weekday, that is reported too (a holiday, or NSE data not in yet).

2. Groww IR archive. groww.in/investor-relations keeps no daily history, so a day the page is not captured is lost for
good. The archive step in daily.yml is continue-on-error and failed unnoticed 18-27 Nov 2026 (the job stayed green and
the published runs stayed current). refresh_groww_ir.py dates each capture by the IST date of the fetch
(snapshot_date = fetched_at in IST), and daily.yml captures at 06:20 and 07:35 IST Tue-Sat. So on day T the latest
snapshot_date for GROWW in sb_broker_daily must be T (on a Sunday or Monday, when no daily run is scheduled, the
Saturday before). Older, or no Groww rows at all: stale, with the last capture date in the error. When stale, the check
also says why: it reads today's daily.yml runs from the GitHub API (GITHUB_TOKEN, actions: read) and, for each, the
archive step's outcome (artifact groww-ir-status: stage fetch / parse / write and the error), or the step at which the
job stopped before the archive ran, or that the run is still going, or that no daily run started today. The lookup only
adds words: it never changes the exit code.

Read only: sb_runs, sb_broker_daily (one row), the public ExchangesDash JSON and, when the archive is stale, this repo's
daily.yml runs. Exit 1 when any broker is behind or the
archive is stale.

    python -m src.live.freshness            # needs SUPABASE_URL / SUPABASE_SERVICE_KEY
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import sys
import zipfile

from .loader import ADR_MARKET_KEYS, MOSL_MARKET_KEYS

# The series each run's as-of date waits on (loader.py); the industry MTF book is published with a lag and left out,
# as in snapshot.complete_through / complete_through_mosl. Groww uses Angel One's inputs.
_LAGGED = "mtf_industry:book_cr"
ANGEL_KEYS = [k for k in ADR_MARKET_KEYS if k != _LAGGED]
MOSL_KEYS = [k for k in MOSL_MARKET_KEYS if k != _LAGGED]
# CDSL: the transaction tracker's live run (run_cdsl.py), which waits only on NSE and BSE cash trades
CDSL_KEYS = ["nse_cash:trades", "bse_cash:trades"]
BROKERS = {"ANGELONE": ANGEL_KEYS, "GROWW": ANGEL_KEYS, "MOSL": MOSL_KEYS, "CDSL": CDSL_KEYS}
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
REPO = "abiyani-tools/brokersdashboard"
STATUS_ARTIFACT = "groww-ir-status"


def lake_ends(rows: list[dict]) -> dict[str, str]:
    """Last 'ok', non-zero date per dataset:metric in sb_market_daily-shaped rows."""
    ends: dict[str, str] = {}
    for r in rows:
        if r.get("status", "ok") == "ok" and r["value"]:
            k = f"{r['dataset']}:{r['metric']}"
            ends[k] = max(ends.get(k, ""), r["trade_date"])
    return ends


def previous_weekday(today: dt.date) -> dt.date:
    d = today - dt.timedelta(days=1)
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d


def assess(runs: list[dict], ends: dict[str, str], nse_dates: list[str], today: dt.date) -> dict:
    """runs: sb_runs rows; ends: lake_ends(); nse_dates: dates in the NSE file; today: IST date of the check."""
    target = max(d for d in nse_dates if d < today.isoformat())
    prev = previous_weekday(today).isoformat()
    out = {"target": target, "nse_note": None, "brokers": {}}
    if target < prev:
        out["nse_note"] = f"NSE file ends {target}, before {prev}: a holiday, or NSE data for {prev} is not in yet"
    for broker, keys in BROKERS.items():
        ok = [r for r in runs if r["broker_id"] == broker and r.get("status") == "success"
              and r.get("mode", "live") == "live"]
        as_of = max((str(r["as_of_date"])[:10] for r in ok), default=None)
        late = sorted(f"{k} through {ends.get(k, 'none')}" for k in keys if ends.get(k, "") < target)
        if as_of and as_of >= target:
            status, cause = "ok", None
        elif late:
            status, cause = "behind", "upstream: " + "; ".join(late)
        else:
            status, cause = "behind", f"pipeline: the lake has every input through {target} but no run published it"
        out["brokers"][broker] = dict(as_of=as_of, status=status, cause=cause)
    return out


def archive_due(today: dt.date) -> dt.date:
    """The day the latest Groww IR capture should be dated on `today` (IST): today Tue-Sat, else the Saturday before."""
    d = today
    while d.weekday() not in (1, 2, 3, 4, 5):      # daily.yml captures Tue-Sat IST (Tue-Sat UTC crons)
        d -= dt.timedelta(days=1)
    return d


def assess_archive(latest_snapshot, today: dt.date, read_error: str | None = None) -> dict:
    """latest_snapshot: max(snapshot_date) of GROWW rows in sb_broker_daily (None if none); today: IST date of the check."""
    expected = archive_due(today).isoformat()
    latest = str(latest_snapshot)[:10] if latest_snapshot else None
    if read_error:
        return dict(latest=latest, expected=expected, status="stale", cause=f"sb_broker_daily not read: {read_error}")
    if latest is None:
        return dict(latest=None, expected=expected, status="stale",
                    cause=f"no GROWW rows in sb_broker_daily; expected {expected}")
    if latest >= expected:
        return dict(latest=latest, expected=expected, status="ok", cause=None)
    return dict(latest=latest, expected=expected, status="stale", cause=f"latest capture {latest}; expected {expected}")


def _hhmm_ist(ts: str) -> str:
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(IST).strftime("%H:%M")


def archive_reason(runs: list[dict]) -> str:
    """Why today's capture is missing, from today's daily.yml runs (oldest first). Each run: created_at, event, status,
    conclusion, and ir_status (the groww-ir-status JSON) or failed_step (the step the job stopped at), if known."""
    if not runs:
        return "no daily run started since 00:00 IST today (GitHub's cron has not fired, or the schedule is off)"
    parts = []
    for r in runs:
        label = f"daily run {_hhmm_ist(r['created_at'])} IST ({r.get('event', '?')})"
        st = r.get("ir_status")
        if r.get("status") != "completed":
            parts.append(f"{label}: still {r.get('status')}")
        elif st and st.get("ok"):
            parts.append(f"{label}: archive step ok, captured {st.get('snapshot_date')}, {st.get('rows_written')} rows")
        elif st:
            parts.append(f"{label}: {st.get('stage')} failed: {str(st.get('error'))[:300]}")
        elif r.get("failed_step"):
            parts.append(f"{label}: archive step did not run; the job failed at '{r['failed_step']}'")
        else:
            parts.append(f"{label}: no archive status recorded (run {r.get('conclusion')})")
    return "; ".join(parts)


def daily_runs_today(today: dt.date, session=None, repo: str | None = None, limit: int = 3) -> list[dict]:
    """Today's (IST) daily.yml runs, oldest first, each with ir_status or failed_step where they can be read."""
    if session is None:
        import requests
        session = requests.Session()
    repo = repo or os.environ.get("GITHUB_REPOSITORY") or REPO
    api = f"https://api.github.com/repos/{repo}/actions"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "brokersdashboard-freshness"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"

    def get(url, **params):
        resp = session.get(url, params=params, headers=headers, timeout=60)
        if resp.status_code != 200:
            raise RuntimeError(f"GET {url} answered HTTP {resp.status_code}")
        return resp

    day = [dt.datetime.combine(today + dt.timedelta(days=i), dt.time(0, 0), IST).astimezone(dt.timezone.utc)
           .strftime("%Y-%m-%dT%H:%M:%SZ") for i in (0, 1)]                   # 00:00 IST today .. 00:00 IST tomorrow
    runs = get(f"{api}/workflows/daily.yml/runs", created=f"{day[0]}..{day[1]}", per_page=limit).json()["workflow_runs"]
    out = []
    for w in runs[:limit]:
        r = {k: w.get(k) for k in ("id", "created_at", "event", "status", "conclusion")}
        if r["status"] == "completed":
            arts = [x for x in get(f"{api}/runs/{w['id']}/artifacts", name=STATUS_ARTIFACT).json()["artifacts"]
                    if x["name"] == STATUS_ARTIFACT and not x.get("expired")]
            if arts:
                with zipfile.ZipFile(io.BytesIO(get(arts[0]["archive_download_url"]).content)) as z:
                    r["ir_status"] = json.loads(z.read("status.json"))
            else:
                steps = [s for j in get(f"{api}/runs/{w['id']}/jobs").json()["jobs"] for s in j.get("steps", [])]
                r["failed_step"] = next((s["name"] for s in steps if s.get("conclusion") == "failure"), None)
        out.append(r)
    return sorted(out, key=lambda r: r["created_at"])


def report_md(a: dict, now: str, archive: dict | None = None) -> str:
    lines = [f"## Freshness check, {now} IST: target day {a['target']}", "",
             "| Broker | Published as of | Status | Cause |", "|---|---|---|---|"]
    for b, r in a["brokers"].items():
        lines.append(f"| {b} | {r['as_of'] or 'none'} | {r['status']} | {r['cause'] or ''} |")
    if archive is not None:
        lines.append(f"| GROWW IR archive | captured {archive['latest'] or 'never'} | {archive['status']} | "
                     f"{archive['cause'] or 'expected ' + archive['expected']} |")
        if archive.get("reason"):
            lines += ["", f"Groww IR archive, why: {archive['reason']}"]
    if a["nse_note"]:
        lines += ["", a["nse_note"]]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    from .db import SupabaseReader
    from .refresh_market import fetch, lake_rows, _rows
    now = dt.datetime.now(IST)
    data, shas = fetch()
    rows = lake_rows(data, shas, now.isoformat())
    special = {r["date"] for r in data["nse"].get("special_sessions", [])} if isinstance(data["nse"], dict) else set()
    nse_dates = [r["date"] for r in _rows(data["nse"]) if r["date"] not in special]   # Muhurat etc. not targeted
    reader = SupabaseReader()
    runs = reader.table("sb_runs")
    a = assess(runs, lake_ends(rows), nse_dates, now.date())
    try:
        arc = assess_archive(reader.latest("sb_broker_daily", "snapshot_date", broker_id="GROWW"), now.date())
    except Exception as e:                       # a failed read is reported as stale, after the publish table
        arc = assess_archive(None, now.date(), read_error=f"{type(e).__name__}: {e}")
    if arc["status"] != "ok":                    # why: today's daily runs (words only; the exit code is already set)
        try:
            arc["reason"] = archive_reason(daily_runs_today(now.date()))
        except Exception as e:
            arc["reason"] = f"daily runs not read: {type(e).__name__}: {e}"
    md = report_md(a, now.strftime("%Y-%m-%d %H:%M"), arc)
    print(md)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as fh:
            fh.write(md)
    behind = {b: r for b, r in a["brokers"].items() if r["status"] != "ok"}
    for b, r in behind.items():
        print(f"::error title={b} not published for {a['target']}::as of {r['as_of']}; {r['cause']}")
    if arc["status"] != "ok":
        why = f". Why: {arc['reason']}" if arc.get("reason") else ""
        print(f"::error title=Groww IR archive stale::{arc['cause']}{why}".replace("\n", " "))
    if a["nse_note"]:
        print(f"::warning title=NSE file behind::{a['nse_note']}")
    return 1 if behind or arc["status"] != "ok" else 0


if __name__ == "__main__":
    sys.exit(main())
