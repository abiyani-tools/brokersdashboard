"""CDSL transaction revenue from cash-market trades (AB's method, 'backtesting cash' sheet of the 09.11.26 workbook).

CDSL earns transaction charges on demat debits, which come from cash-market (delivery) trades. Per quarter:

    CDSL trades (mn)   = (NSE + BSE cash trades, mn) x CDSL share                    share = cdsl_share_of_trades
    demat debits (mn)  = reported transaction charges (Rs mn) / Rs per debit          tariff = cdsl_tariff_rs_per_debit
    trades per debit   = CDSL trades / demat debits                                   (the ratio; ~10-11)

and per trading day:

    revenue (Rs mn)    = cash trades (mn) x share x tariff / ratio of the day's quarter

A reported quarter uses its own ratio, so its days add up to the reported figure exactly (regime 'actual'). A quarter CDSL has
not reported uses the average ratio of the last `cdsl_trailing_quarters` (2) reported quarters (AB, 24 Nov 2026, after the backtest; regime
'projected'). Share and tariff cancel in a reported quarter, and since both are the same in every quarter here they also
cancel from the trailing estimate: in effect the estimate is cash trades x the reported quarters' revenue per trade.

Differences from the workbook (named, so a reader can bridge them):
  - the workbook's ratio lookup (VLOOKUP TRUE on text labels) hands each quarter the ratio of the FY26 quarter with the same
    number; here a reported quarter uses its own and an open one the trailing average;
  - the workbook types 0.8 into column X although its share column says 0.798 for Q1/Q2 FY26; here one share is used
    throughout (it cancels);
  - reported charges are CDSL's deck figures in whole Rs Cr (62 / 59 / 60 for Q1-Q3 FY26), not the workbook's
    618 / 588 / 599 Rs mn: at most 0.3 % apart.

The series starts with the first reported quarter (Q3 FY25, the first wholly at Rs 3.5 per debit); nothing is back-cast.
Special sessions (Muhurat, DR test) keep their revenue in the quarter but are left out of the averages, as for the brokers.
"""
from __future__ import annotations

from statistics import mean

from .inputs import q_of

BROKER = 'CDSL'
SEGMENT = 'txn'
PANEL = 'Transaction charges'
FACT_METRIC = 'cdsl_txn_charges_cr'
A_TARIFF = 'cdsl_tariff_rs_per_debit'
A_SHARE = 'cdsl_share_of_trades'
A_TRAILING = 'cdsl_trailing_quarters'


class CdslError(ValueError):
    """The CDSL inputs are incomplete or inconsistent; nothing is computed."""


def qkey(q):
    """'Q3 FY 2027' -> 202703, for chronological order."""
    return int(q[-4:]) * 100 + int(q[1])


def market_trades(lake_rows):
    """{date: (nse_count, bse_count)} from sb_market_daily-shaped rows (raw counts) of nse_cash / bse_cash 'trades'.
    A row whose status is not 'ok' (a zero on a trading day is 'suspect') is left out, so the day reads as missing."""
    nse, bse = {}, {}
    for r in lake_rows:
        if r.get('metric') != 'trades' or r.get('status', 'ok') != 'ok':
            continue
        if r['dataset'] == 'nse_cash':
            nse[r['trade_date']] = float(r['value'])
        elif r['dataset'] == 'bse_cash':
            bse[r['trade_date']] = float(r['value'])
    return {d: (nse[d], bse[d]) for d in sorted(set(nse) & set(bse))}, nse, bse


def complete_through(calendar, nse, bse, start):
    """(as_of, gaps): the last equity day from `start` on which both NSE and BSE cash trades are in, and every equity day
    before it that lacks one of them (a gap blocks the run: a missing day would shrink a quarter's trades)."""
    days = sorted(d for d, r in calendar.items() if r['is_equity_day'] and d >= start)
    have = [d for d in days if d in nse and d in bse]
    if not have:
        raise CdslError(f'no equity day from {start} has both NSE and BSE cash trades')
    as_of = have[-1]
    gaps = [(d, 'NSE' if d not in nse else 'BSE') for d in days if d <= as_of and not (d in nse and d in bse)]
    return as_of, gaps


def run(lake_rows, calendar, facts, assumptions, as_of=None):
    """CDSL's daily transaction revenue and quarterly calibration.

    lake_rows: sb_market_daily rows (nse_cash / bse_cash trades, raw counts); calendar: {iso: sb_calendar row};
    facts: [{period_key, value (Rs Cr), status, source_ref, ...}] of metric cdsl_txn_charges_cr;
    assumptions: {key: value}. Returns dict(as_of, daily, calib, quarters, reported, gaps)."""
    for k in (A_TARIFF, A_SHARE, A_TRAILING):
        if k not in assumptions:
            raise CdslError(f'assumption {k} is missing')
    tariff, share, n_trail = float(assumptions[A_TARIFF]), float(assumptions[A_SHARE]), int(assumptions[A_TRAILING])
    reported = {}
    for f in facts:
        if f.get('metric', FACT_METRIC) != FACT_METRIC:
            continue
        if f['period_key'] in reported:
            raise CdslError(f"two facts for {f['period_key']}")
        reported[f['period_key']] = float(f['value']) * 10            # Rs Cr -> Rs mn
    if len(reported) < n_trail:
        raise CdslError(f'{len(reported)} reported quarters; the trailing ratio needs {n_trail}')
    first_q = min(reported, key=qkey)
    start = min(d for d in calendar if q_of(d) == first_q)
    trades, nse, bse = market_trades(lake_rows)
    last_day, gaps = complete_through(calendar, nse, bse, start)
    as_of = min(as_of, last_day) if as_of else last_day
    gaps = [g for g in gaps if g[0] <= as_of]

    days = sorted(d for d in trades if start <= d <= as_of and calendar.get(d, {}).get('is_equity_day'))
    stray = sorted(d for d in trades if start <= d <= as_of and d not in calendar)
    if stray:
        raise CdslError(f'cash trades on days missing from sb_calendar: {stray[:5]}')
    q_trades = {}
    for d in days:
        q_trades[q_of(d)] = q_trades.get(q_of(d), 0.0) + sum(trades[d]) / 1e6
    quarters = sorted(q_trades, key=qkey)
    unreported_past = [q for q in quarters if q not in reported and qkey(q) < qkey(max(reported, key=qkey))]
    if unreported_past:
        raise CdslError(f'quarters inside the reported span without a fact: {unreported_past}')
    last_reported = max(reported, key=qkey)
    if last_reported not in q_trades:
        raise CdslError(f'{last_reported} is reported but has no trades up to {as_of}')

    calib = {}
    for q in quarters:
        t = q_trades[q]
        c = dict(trades_mn=t, share=share, tariff=tariff, cdsl_trades_mn=t * share)
        if q in reported:
            c.update(regime='actual', reported_mn=reported[q], debits_mn=reported[q] / tariff)
            c['ratio'] = c['cdsl_trades_mn'] / c['debits_mn']
        calib[q] = c
    # the out-of-sample check: each reported quarter estimated from the n_trail reported quarters before it
    rep_order = sorted(reported, key=qkey)
    for i, q in enumerate(rep_order):
        if i >= n_trail and q in calib:
            src = rep_order[i - n_trail:i]
            r = mean(calib[s]['ratio'] for s in src)
            est = calib[q]['cdsl_trades_mn'] * tariff / r
            calib[q].update(check_ratio=r, check_est_mn=est, check_err=est / reported[q] - 1, check_from=src)
    for q in quarters:
        if q in reported:
            continue
        src = [s for s in rep_order if qkey(s) < qkey(q)][-n_trail:]
        c = calib[q]
        c.update(regime='projected', ratio=mean(calib[s]['ratio'] for s in src), ratio_from=src)
        c['debits_mn'] = c['cdsl_trades_mn'] / c['ratio']
        c['est_mn'] = c['debits_mn'] * tariff

    daily = {}
    for d in days:
        q = q_of(d)
        t = sum(trades[d]) / 1e6
        c = calib[q]
        rev = t * share * tariff / c['ratio']
        daily[d] = dict(trades_mn=t, nse_trades_mn=trades[d][0] / 1e6, bse_trades_mn=trades[d][1] / 1e6,
                        debits_mn=t * share / c['ratio'], rev_mn=rev, regime=c['regime'],
                        special=bool(calendar[d].get('special_session')))
    return dict(as_of=as_of, daily=daily, calib=calib, quarters=quarters, reported=reported, gaps=gaps,
                first_quarter=first_q, last_reported=last_reported)


def period_rows(res, calendar):
    """sb_summary_cells rows (summary_periods.period_rows) for the one panel, special sessions left out of the averages."""
    from .summary_periods import GuardedSeg, period_rows as rows_for
    start = min(res['daily'])
    special = {d for d, r in res['daily'].items() if r['special']}
    series = {d: r['rev_mn'] for d, r in res['daily'].items() if d not in special}
    trading = [d for d, r in calendar.items() if r['is_equity_day'] and d >= start and d <= res['as_of']
               and not r.get('special_session')]
    return rows_for({PANEL: GuardedSeg(PANEL, series, trading, scale=10)})
