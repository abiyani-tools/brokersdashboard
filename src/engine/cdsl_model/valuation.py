"""Valuation helpers for the CDSL tab: pure functions, no workbook oracle.

Definitions
  TTM EPS steps on each RESULTS DATE: after the 4th reported quarter, the TTM EPS in force from a results date is
  the sum of the last four reported quarterly EPS (Rs); it stays flat until the next results date.
  P/E on a day = close / TTM EPS in force that day (days with no TTM EPS, or TTM EPS <= 0, are skipped).
  Bands over a window of daily P/E: mean, sample SD (STDEV.S), mean +/- 1 SD and +/- 2 SD, exactly as the brokers'
  P/E bands (`src/engine/valuation.py` pe_bands; AB, 4 Dec 2026: no percentile).
  Implied price = band P/E x EPS (for example FY28E EPS).
Dates are ISO strings 'YYYY-MM-DD' (they sort correctly as text).
"""
from __future__ import annotations

from ..valuation import mean, stdev_s


def ttm_eps_series(quarters):
    """quarters = [(results_date, quarterly_eps)] in chronological order.
    Returns [(results_date, ttm_eps)] starting at the 4th quarter."""
    out = []
    for i in range(3, len(quarters)):
        out.append((quarters[i][0], sum(q[1] for q in quarters[i - 3:i + 1])))
    return out


def ttm_eps_on(series, date):
    """TTM EPS in force on `date` (latest results date <= date), or None."""
    cur = None
    for d, v in series:
        if d <= date:
            cur = v
        else:
            break
    return cur


def pe_series(prices, series):
    """prices = [(date, close)] chronological; returns [(date, pe)] where TTM EPS exists and is positive."""
    out = []
    for d, close in prices:
        e = ttm_eps_on(series, d)
        if e is not None and e > 0:
            out.append((d, close / e))
    return out


def window(pe, start=None, end=None):
    """Keep observations with start <= date <= end (either bound may be None)."""
    return [(d, v) for d, v in pe if (start is None or d >= start) and (end is None or d <= end)]


def bands(values):
    """Mean, sample SD (STDEV.S, as the brokers' pe_bands) and the +/-1, +/-2 SD levels."""
    m, s = mean(values), stdev_s(values)
    return {'mean': m, 'sd': s, 'plus1': m + s, 'minus1': m - s, 'plus2': m + 2 * s, 'minus2': m - 2 * s}


def implied_price(pe, eps):
    """Band P/E x EPS."""
    return pe * eps


def implied_prices(band, eps):
    """Implied price at every band level for a given EPS."""
    return {k: implied_price(band[k], eps) for k in ('minus2', 'minus1', 'mean', 'plus1', 'plus2')}


# ── daily P/E on price x shares / TTM PAT (AB, 4 Dec 2026: NSE closes, reported PAT, no sell-side) ──────────────────
import datetime as _dt

SHARES_PRE_CR, SHARES_POST_CR = 10.45, 20.9     # before / from the 1:1 bonus ex-date (data/extracted/cdsl_input_confirmations.json)
WINDOWS = ('3Y', '1Y', '2Y', '6M', 'since_2025-04-01')


def shares_on(date, ex_date, pre=SHARES_PRE_CR, post=SHARES_POST_CR):
    """Shares in force (crore) on `date`: `post` from the ex-date, `pre` before it."""
    return post if date >= ex_date else pre


def ttm_quarters_on(quarters, date):
    """Last four reported quarters in force on `date`: [(quarter, pat, results_date)] or None. `quarters` is
    [(quarter, results_date, pat)] in chronological order."""
    done = [q for q in quarters if q[1] <= date]
    return [(q, p, d) for q, d, p in done[-4:]] if len(done) >= 4 else None


def daily_pe(prices, quarters, ex_date, sales=None):
    """[{date, close, shares_cr, ttm_pat_cr, ttm_quarters, pe[, ttm_sales_cr, mcap_sales]}]: close x shares in force /
    TTM PAT in force (a quarter counts from its results date). Days before four quarters are reported, or with TTM PAT
    <= 0, are skipped. sales = {quarter: total income}: adds TTM sales and mcap / TTM sales where all four quarters have one."""
    out = []
    for d, close in prices:
        t = ttm_quarters_on(quarters, d)
        if not t:
            continue
        pat = sum(p for _, p, _ in t)
        if pat <= 0:
            continue
        sh = shares_on(d, ex_date)
        row = {'date': d, 'close': close, 'shares_cr': sh, 'ttm_pat_cr': pat,
               'ttm_quarters': [q for q, _, _ in t], 'pe': close * sh / pat}
        if sales and all(sales.get(q) for q, _, _ in t):
            ts = sum(sales[q] for q, _, _ in t)
            row.update(ttm_sales_cr=ts, mcap_sales=close * sh / ts)
        out.append(row)
    return out


def _minus(iso, years=0, months=0):
    d = _dt.date.fromisoformat(iso)
    m = d.year * 12 + d.month - 1 - years * 12 - months
    y, mo = divmod(m, 12)
    mo += 1
    day = d.day
    while True:
        try:
            return _dt.date(y, mo, day).isoformat()
        except ValueError:
            day -= 1


def window_starts(latest):
    return {'3Y': _minus(latest, years=3), '2Y': _minus(latest, years=2), '1Y': _minus(latest, years=1),
            '6M': _minus(latest, months=6), 'since_2025-04-01': '2025-04-01'}


def window_bands(daily, latest):
    """{window: {mean, sd, plus1, minus1, plus2, minus2, n, from, to}} over the daily P/E, each window ending at the
    latest close (STDEV.S)."""
    pe = [(r['date'], r['pe']) for r in daily]
    out = {}
    for name, start in window_starts(latest).items():
        w = window(pe, start, latest)
        if len(w) < 2:
            out[name] = None
            continue
        b = bands([v for _, v in w])
        b.update({'n': len(w), 'from': w[0][0], 'to': w[-1][0], 'window_start': start})
        out[name] = b
    return out


def build_valuation(prices, quarters, ex_dates, eps, notes=()):
    """The valuation.json document. prices [(date, close)]; quarters [{quarter, pat_cr, results_date, source}] in
    chronological order; ex_dates [{ex_date, ...}] (exactly one: the bonus); eps {'FY27': .., 'FY28': ..} from the
    run's model r50."""
    if len(ex_dates) != 1:
        raise ValueError('expected exactly one corporate-action day (the 1:1 bonus), found %d' % len(ex_dates))
    ex = ex_dates[0]['ex_date']
    qs = [(q['quarter'], q['results_date'], q['pat_cr']) for q in quarters]
    daily = daily_pe(prices, qs, ex, {q['quarter']: q['sales_cr'] for q in quarters if q.get('sales_cr')})
    latest_d, latest_c = prices[-1]
    bd = window_bands(daily, latest_d)
    fwd = {'close_latest': latest_c, 'date_latest': latest_d, 'fy27_eps': eps['FY27'], 'fy28_eps': eps['FY28'],
           'fwd_pe_fy27': latest_c / eps['FY27'], 'fwd_pe_fy28': latest_c / eps['FY28']}
    b3 = bd.get('3Y')
    return {'daily': daily, 'quarters': list(quarters), 'ex_dates': list(ex_dates), 'bands': bd, 'forward': fwd,
            'implied_price_fy28': implied_prices(b3, eps['FY28']) if b3 else None,
            'notes': ['No historical forward-P/E bands: no non-sell-side record of past forward EPS.'] + list(notes)}
