"""CDSL live run: transaction revenue from NSE + BSE cash trades (src/engine/cdsl.py), published like a broker's run.

CDSL needs nothing from any broker's calibration: the shared calendar, the two cash-trade series and its own facts
(quarterly transaction charges from its investor presentations) and three assumptions. Only reviewed facts move numbers:
a run with a staged fact is refused unless allow_staged=True, which is for a local preview and is written into the notes.

    run = live_run_cdsl(lake_rows, calendar, facts, assumptions)      # raises CdslRefused
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from ..engine import cdsl as C
from .integrity import Issue, Report

BROKER = C.BROKER
SEED = Path(__file__).resolve().parents[2] / 'seed' / 'cdsl_facts.json'


class CdslRefused(RuntimeError):
    def __init__(self, reasons):
        self.reasons = list(reasons)
        super().__init__('CDSL live run refused: ' + ' | '.join(self.reasons))


def seed_inputs(path=SEED):
    """(facts, assumptions {key: value}) from seed/cdsl_facts.json (the rows the DB load would insert)."""
    d = json.loads(Path(path).read_text())
    return d['facts'], {a['key']: a['value'] for a in d['assumptions']}


def db_inputs(reader):
    """(facts, assumptions, lake_rows, calendar) from the sb_* tables."""
    facts = [f for f in reader.table('sb_disclosure_facts', broker_id=BROKER)
             if f['status'] != 'rejected' and f['metric'] == C.FACT_METRIC]
    assumptions = {a['key']: a['value'] for a in reader.table('sb_assumptions', broker_id=BROKER)}
    lake = [r for r in reader.table('sb_market_daily') if r['dataset'] in ('nse_cash', 'bse_cash')
            and r['metric'] == 'trades' and r['source'] == 'exchangesdash_json']
    calendar = reader.table('sb_calendar')
    return facts, assumptions, lake, calendar


def live_run_cdsl(lake_rows, calendar_rows, facts, assumptions, as_of=None, allow_staged=False):
    staged = [f['period_key'] for f in facts if f.get('status') != 'reviewed']
    if staged and not allow_staged:
        raise CdslRefused([f'{len(staged)} CDSL facts are not reviewed: {", ".join(staged)}'])
    cal = {str(r['trade_date']): r for r in calendar_rows}
    rows = [dict(r, trade_date=str(r['trade_date'])) for r in lake_rows]
    try:
        res = C.run(rows, cal, facts, assumptions, as_of)
    except C.CdslError as e:
        raise CdslRefused([str(e)])
    issues = [Issue('E5', f'{who.lower()}_cash:trades', 'error', (dt.date.fromisoformat(d),),
                    f'no {who} cash trades on an equity day', 'exchangesdash_json') for d, who in res['gaps']]
    report = Report(issues)
    open_q = [q for q in res['quarters'] if res['calib'][q]['regime'] == 'projected']
    note = (f"CDSL transaction revenue as of {res['as_of']}: reported quarters {res['first_quarter']}..{res['last_reported']} "
            f"use their own trades-per-debit ratio; "
            + (f"{', '.join(open_q)} uses the average ratio of {', '.join(res['calib'][open_q[-1]]['ratio_from'])}. "
               if open_q else 'no open quarter. ')
            + f"Share {assumptions[C.A_SHARE]:.0%} and Rs {assumptions[C.A_TARIFF]} per debit are assumptions; both cancel.")
    if staged:
        note = f'PREVIEW on staged facts ({", ".join(staged)}). ' + note
    return dict(as_of=res['as_of'], broker=BROKER, report=report, daily=res['daily'], calib=res['calib'],
                rows=C.period_rows(res, cal), facts_reviewed=not staged, note=note, switches='', res=res)
