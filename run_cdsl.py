"""CDSL transaction revenue (the CDSL tracker): a run from local files or from the database, published with --publish.

    python3 run_cdsl.py --exchangesdash <ExchangesDash checkout> --calendar <sb_calendar rows .json> --out out/cdsl \
        [--allow-staged] [--as-of YYYY-MM-DD]
    python3 run_cdsl.py --db [--publish] [--out out/cdsl]          # needs SUPABASE_URL / SUPABASE_SERVICE_KEY

Local: NSE / BSE cash trades from the checkout's dashboard/data/{nse,bse}_dashboard_data.json (as refresh_market does),
facts and assumptions from seed/cdsl_facts.json. --db: the same inputs from sb_market_daily, sb_calendar,
sb_disclosure_facts and sb_assumptions (src/live/cdsl_run.db_inputs; loaded by out/cdsl/tracker_load.sql). Either way
it writes <out>/<as_of>/tables.json (sb_runs + the three child tables) and report.md. --publish (with --db only) then
writes the run to sb_runs / sb_daily_revenue / sb_calibration / sb_summary_cells as a 'live' CDSL run
(src/live/publish.publish); it is refused unless every fact is reviewed and E5 has no blocking issue.
"""
import argparse
import datetime as dt
import json
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.live import cdsl_run as R                                   # noqa: E402
from src.live.publish import publish, rows_for                       # noqa: E402
from src.live.refresh_market import FILES, lake_rows                 # noqa: E402


def main(argv=None, reader_factory=None, writer_factory=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--exchangesdash')
    ap.add_argument('--calendar')
    ap.add_argument('--db', action='store_true')
    ap.add_argument('--publish', action='store_true')
    ap.add_argument('--out', default='out/cdsl')
    ap.add_argument('--as-of')
    ap.add_argument('--allow-staged', action='store_true')
    a = ap.parse_args(argv)
    if a.publish and (not a.db or a.allow_staged):
        ap.error('--publish needs --db and reviewed facts (no --allow-staged)')
    if a.db:
        from src.live.db import SupabaseReader
        facts, assumptions, lake, calendar = R.db_inputs((reader_factory or SupabaseReader)())
    else:
        if not (a.exchangesdash and a.calendar):
            ap.error('a local run needs --exchangesdash and --calendar (or use --db)')
        root = Path(a.exchangesdash)
        data = {k: json.loads((root / FILES[k]).read_text()) for k in ('nse', 'bse')}
        lake = lake_rows(data, {'nse': 'local', 'bse': 'local'}, dt.datetime.now(dt.timezone.utc).isoformat())
        lake = [r for r in lake if r['dataset'] in ('nse_cash', 'bse_cash') and r['metric'] == 'trades']
        calendar = json.loads(Path(a.calendar).read_text())
        facts, assumptions = R.seed_inputs()
    run = R.live_run_cdsl(lake, calendar, facts, assumptions, a.as_of, a.allow_staged)
    if a.publish:   # first, so tables.json carries the published run's id and rows
        from src.live.db import SupabaseWriter
        run_id, counts = publish(run, (writer_factory or SupabaseWriter)())
        print(f'published CDSL live run {run_id} as of {run["as_of"]}: ' + ', '.join(f'{k} {v}' for k, v in counts.items()))
    else:
        run_id = str(uuid.uuid4())
    tables = rows_for(run, run_id)
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    tables['sb_runs'] = [dict(run_id=run_id, broker_id=R.BROKER, mode='live', as_of_date=run['as_of'], started_at=now,
                              finished_at=now, status='success', parity_pass=None,
                              code_version='broker_db engine (run_cdsl.py)', notes=run['note'])]
    out = Path(a.out) / run['as_of']
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tables.json').write_text(json.dumps(tables, indent=1, default=str))
    res = run['res']
    lines = [f"# CDSL transaction revenue — {'published' if a.publish else 'local'} run as of {run['as_of']}", '', run['note'], '',
             run['report'].summary(), '',
             '| Quarter | Regime | Cash trades (mn) | Reported (Rs Cr) | Trades / debit | Model (Rs Cr) | Check est. | Check err |',
             '|---|---|---|---|---|---|---|---|']
    for q in res['quarters']:
        c = res['calib'][q]
        model = sum(r['rev_mn'] for d, r in res['daily'].items() if R.C.q_of(d) == q) / 10
        lines.append(f"| {q} | {c['regime']} | {c['trades_mn']:,.1f} | "
                     f"{c['reported_mn'] / 10 if 'reported_mn' in c else '—'} | {c['ratio']:.3f} | {model:.2f} | "
                     f"{c['check_est_mn'] / 10:.1f} | {c['check_err']:+.1%} |" if 'check_est_mn' in c else
                     f"| {q} | {c['regime']} | {c['trades_mn']:,.1f} | "
                     f"{c['reported_mn'] / 10 if 'reported_mn' in c else '—'} | {c['ratio']:.3f} | {model:.2f} | — | — |")
    (out / 'report.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    print(f'\nwrote {out}/tables.json ({", ".join(f"{k} {len(v)}" for k, v in tables.items())})')


if __name__ == '__main__':
    main()
