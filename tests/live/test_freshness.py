import datetime as dt

from src.live.freshness import ANGEL_KEYS, MOSL_KEYS, archive_due, assess, assess_archive, lake_ends, report_md


def _rows(through, mcx_through):
    out = []
    for k in set(ANGEL_KEYS) | set(MOSL_KEYS):
        ds, m = k.split(":")
        out.append(dict(trade_date=mcx_through if k == "mcx:contracts" else through, dataset=ds, metric=m,
                        value=1.0, status="ok"))
    return out


def _runs(as_of):
    return [dict(broker_id=b, status="success", mode="live", as_of_date=as_of) for b in ("ANGELONE", "GROWW", "MOSL")]


NSE = ["2026-11-05", "2026-11-06", "2026-11-09"]
TUE = dt.date(2026, 11, 10)


def test_ok_when_published_through_target():
    a = assess(_runs("2026-11-09"), lake_ends(_rows("2026-11-09", "2026-11-09")), NSE, TUE)
    assert a["target"] == "2026-11-09" and all(r["status"] == "ok" for r in a["brokers"].values())


def test_upstream_mcx_lag_is_named():
    a = assess(_runs("2026-11-06"), lake_ends(_rows("2026-11-09", "2026-11-06")), NSE, TUE)
    assert a["brokers"]["ANGELONE"]["cause"] == "upstream: mcx:contracts through 2026-11-06"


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


# Groww IR archive: snapshot_date is the IST date of the fetch; daily.yml captures 02:00 / 04:30 IST Tue-Sat.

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
