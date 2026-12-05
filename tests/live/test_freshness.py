import datetime as dt
import io
import json
import zipfile

from src.live.freshness import (ANGEL_KEYS, MOSL_KEYS, archive_due, archive_reason, assess, assess_archive,
                                daily_runs_today, lake_ends, report_md)


def _rows(through, mcx_through):
    out = []
    for k in set(ANGEL_KEYS) | set(MOSL_KEYS):
        ds, m = k.split(":")
        out.append(dict(trade_date=mcx_through if k == "mcx:contracts" else through, dataset=ds, metric=m,
                        value=1.0, status="ok"))
    return out


def _runs(as_of):
    return [dict(broker_id=b, status="success", mode="live", as_of_date=as_of) for b in ("ANGELONE", "GROWW", "MOSL", "CDSL")]


NSE = ["2026-11-05", "2026-11-06", "2026-11-09"]
TUE = dt.date(2026, 11, 10)


def test_ok_when_published_through_target():
    a = assess(_runs("2026-11-09"), lake_ends(_rows("2026-11-09", "2026-11-09")), NSE, TUE)
    assert a["target"] == "2026-11-09" and all(r["status"] == "ok" for r in a["brokers"].values())


def test_upstream_mcx_lag_is_named():
    a = assess(_runs("2026-11-06"), lake_ends(_rows("2026-11-09", "2026-11-06")), NSE, TUE)
    assert a["brokers"]["ANGELONE"]["cause"] == "upstream: mcx:contracts through 2026-11-06"


def test_cdsl_waits_on_cash_trades_only():
    # the CDSL tracker reads NSE and BSE cash trades only, so an MCX lag does not hold it back
    a = assess(_runs("2026-11-09"), lake_ends(_rows("2026-11-09", "2026-11-06")), NSE, TUE)
    assert a["brokers"]["CDSL"]["status"] == "ok"
    a = assess(_runs("2026-11-06"), lake_ends(_rows("2026-11-09", "2026-11-09")), NSE, TUE)
    assert a["brokers"]["CDSL"]["status"] == "behind" and a["brokers"]["CDSL"]["cause"].startswith("pipeline:")


def test_pipeline_fault_when_lake_complete():
    a = assess(_runs("2026-11-06"), lake_ends(_rows("2026-11-09", "2026-11-09")), NSE, TUE)
    assert a["brokers"]["MOSL"]["cause"].startswith("pipeline:")


def test_failed_runs_and_zeros_do_not_count():
    runs = _runs("2026-11-06") + [dict(broker_id="GROWW", status="failed", mode="live", as_of_date="2026-11-09")]
    rows = _rows("2026-11-09", "2026-11-09") + [dict(trade_date="2026-11-10", dataset="mcx", metric="contracts",
                                                     value=0.0, status="ok")]
    a = assess(runs, lake_ends(rows), NSE, TUE)
    assert a["brokers"]["GROWW"]["status"] == "behind"
    assert lake_ends(rows)["mcx:contracts"] == "2026-11-09"


def test_monday_targets_friday_and_flags_missing_nse():
    a = assess(_runs("2026-11-06"), lake_ends(_rows("2026-11-06", "2026-11-06")), NSE[:2], TUE)
    assert a["target"] == "2026-11-06" and a["nse_note"]          # 9 Nov missing: holiday or late
    assert assess(_runs("2026-11-06"), {}, NSE, dt.date(2026, 11, 9))["nse_note"] is None


# Groww IR archive: snapshot_date is the IST date of the fetch; daily.yml captures 06:20 / 07:35 IST Tue-Sat.

def test_archive_captured_today_is_ok():
    a = assess_archive("2026-11-10", TUE)
    assert a["status"] == "ok" and a["expected"] == "2026-11-10" and a["cause"] is None


def test_archive_captured_yesterday_is_stale():
    a = assess_archive("2026-11-09", TUE)
    assert a["status"] == "stale" and a["cause"] == "latest capture 2026-11-09; expected 2026-11-10"


def test_archive_18_to_27_nov_failure_is_caught():
    # the incident: last capture 17 Nov, every check from 18 Nov should have failed
    assert assess_archive("2026-11-17", dt.date(2026, 11, 18))["status"] == "stale"
    assert assess_archive(dt.date(2026, 11, 17), dt.date(2026, 11, 27))["cause"].startswith("latest capture 2026-11-17")


def test_archive_no_rows_is_stale():
    a = assess_archive(None, TUE)
    assert a["status"] == "stale" and a["latest"] is None and "no GROWW rows" in a["cause"]


def test_archive_read_error_is_stale():
    a = assess_archive(None, TUE, read_error="RuntimeError: HTTP 404")
    assert a["status"] == "stale" and "HTTP 404" in a["cause"]


def test_archive_due_on_days_without_a_scheduled_capture():
    # Tue-Sat: that day; Sunday and Monday (manual runs): the Saturday before
    assert archive_due(dt.date(2026, 11, 28)) == dt.date(2026, 11, 28)        # Saturday
    assert archive_due(dt.date(2026, 11, 29)) == dt.date(2026, 11, 28)        # Sunday
    assert archive_due(dt.date(2026, 11, 30)) == dt.date(2026, 11, 28)        # Monday
    assert assess_archive("2026-11-30", dt.date(2026, 11, 30))["status"] == "ok"   # a manual capture on Monday


def test_report_has_archive_row_and_publish_rows_unchanged():
    a = assess(_runs("2026-11-09"), lake_ends(_rows("2026-11-09", "2026-11-09")), NSE, TUE)
    md = report_md(a, "2026-11-10 06:15", assess_archive("2026-11-09", TUE))
    assert "| GROWW IR archive | captured 2026-11-09 | stale | latest capture 2026-11-09; expected 2026-11-10 |" in md
    assert "| GROWW | 2026-11-09 | ok |  |" in md
    assert report_md(a, "2026-11-10 06:15") == md.replace(
        "| GROWW IR archive | captured 2026-11-09 | stale | latest capture 2026-11-09; expected 2026-11-10 |\n", "")


# Why the capture is missing: today's daily.yml runs (artifact groww-ir-status, or the step the job failed at)

def _run(created, id=1, **kw):
    return {**dict(id=id, created_at=created, event="schedule", status="completed", conclusion="success"), **kw}


def test_reason_quotes_the_archive_steps_error():
    st = dict(ok=False, stage="parse", error="chart id(s) missing: ['mf_sip']", snapshot_date="2026-11-18")
    r = archive_reason([_run("2026-11-17T20:31:05Z", ir_status=st), _run("2026-11-17T23:02:00Z", ir_status=st)])
    assert r == ("daily run 02:01 IST (schedule): parse failed: chart id(s) missing: ['mf_sip']; "
                 "daily run 04:32 IST (schedule): parse failed: chart id(s) missing: ['mf_sip']")


def test_reason_names_the_step_the_job_stopped_at_and_a_run_still_going():
    r = archive_reason([_run("2026-11-17T20:31:05Z", conclusion="failure", failed_step="Parity gate"),
                        dict(created_at="2026-11-17T23:02:00Z", event="schedule", status="in_progress")])
    assert "02:01 IST (schedule): archive step did not run; the job failed at 'Parity gate'" in r
    assert r.endswith("04:32 IST (schedule): still in_progress")


def test_reason_when_no_daily_run_today():
    assert archive_reason([]).startswith("no daily run started since 00:00 IST today")


def test_report_has_the_reason_line():
    a = assess(_runs("2026-11-09"), lake_ends(_rows("2026-11-09", "2026-11-09")), NSE, TUE)
    arc = dict(assess_archive("2026-11-09", TUE), reason="daily run 02:01 IST (schedule): fetch failed: HTTP 403")
    assert report_md(a, "x", arc).endswith("\nGroww IR archive, why: daily run 02:01 IST (schedule): fetch failed: HTTP 403\n")


class _Resp:
    def __init__(self, status=200, js=None, content=b""):
        self.status_code, self._js, self.content = status, js, content

    def json(self):
        return self._js


class _GH:
    """Fake api.github.com: two runs today; the first kept its status artifact, the second stopped at the parity gate."""
    def __init__(self, status_json):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("status.json", json.dumps(status_json))
        self.zip, self.calls = buf.getvalue(), []

    def get(self, url, params, headers, timeout):
        self.calls.append((url, dict(params), dict(headers)))
        base = "https://api.github.com/repos/o/r/actions"
        if url == f"{base}/workflows/daily.yml/runs":
            return _Resp(js={"workflow_runs": [_run("2026-11-17T23:02:00Z", id=2, conclusion="failure"),
                                               _run("2026-11-17T20:31:05Z")]})  # newest first, as GitHub lists them
        if url == f"{base}/runs/1/artifacts":
            return _Resp(js={"artifacts": [{"name": "groww-ir-status", "expired": False,
                                            "archive_download_url": f"{base}/artifacts/9/zip"}]})
        if url == f"{base}/runs/2/artifacts":
            return _Resp(js={"artifacts": []})
        if url == f"{base}/runs/2/jobs":
            return _Resp(js={"jobs": [{"steps": [{"name": "Check secrets are present", "conclusion": "success"},
                                                 {"name": "Parity gate", "conclusion": "failure"},
                                                 {"name": "Archive Groww's investor-relations page", "conclusion": "skipped"}]}]})
        if url == f"{base}/artifacts/9/zip":
            return _Resp(content=self.zip)
        return _Resp(status=404)


def test_daily_runs_today_reads_runs_artifacts_and_jobs(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "ghs_TEST_ONLY")
    st = dict(ok=False, stage="fetch", error="GET https://groww.in/investor-relations returned HTTP 403")
    gh = _GH(st)
    runs = daily_runs_today(dt.date(2026, 11, 18), session=gh, repo="o/r")
    assert [r["id"] for r in runs] == [1, 2]                                   # oldest first
    assert runs[0]["ir_status"] == st and runs[1]["failed_step"] == "Parity gate"
    url, params, headers = gh.calls[0]
    assert params == {"created": "2026-11-17T18:30:00Z..2026-11-18T18:30:00Z", "per_page": 3}   # 18 Nov IST
    assert headers["Authorization"] == "Bearer ghs_TEST_ONLY"
    assert archive_reason(runs) == ("daily run 02:01 IST (schedule): fetch failed: GET https://groww.in/investor-relations "
                                    "returned HTTP 403; daily run 04:32 IST (schedule): archive step did not run; "
                                    "the job failed at 'Parity gate'")
