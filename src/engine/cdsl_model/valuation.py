"""Valuation helpers for the CDSL tab: pure functions, no workbook oracle.

Definitions
  TTM EPS steps on each RESULTS DATE: after the 4th reported quarter, the TTM EPS in force from a results date is
  the sum of the last four reported quarterly EPS (Rs); it stays flat until the next results date.
  P/E on a day = close / TTM EPS in force that day (days with no TTM EPS, or TTM EPS <= 0, are skipped).
  Bands over a window of daily P/E: mean, standard deviation, mean +/- 1 SD, mean +/- 2 SD.
  SD default is the SAMPLE standard deviation (ddof = 1); pass ddof=0 for the population SD.   [open question to AB]
  Percentile of current = percent of window observations <= the current P/E (0-100, weak inequality).
  Implied price = band P/E x EPS (for example FY28E EPS).
Dates are ISO strings 'YYYY-MM-DD' (they sort correctly as text).
"""
from __future__ import annotations

import math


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


def mean(values):
    return sum(values) / len(values)


def sd(values, ddof=1):
    m = mean(values)
    return math.sqrt(sum((v - m) ** 2 for v in values) / (len(values) - ddof))


def bands(values, ddof=1):
    """Mean, SD and the +/-1, +/-2 SD levels."""
    m, s = mean(values), sd(values, ddof)
    return {'mean': m, 'sd': s, 'plus1': m + s, 'minus1': m - s, 'plus2': m + 2 * s, 'minus2': m - 2 * s}


def percentile_of_current(values, current):
    """Percent (0-100) of observations <= current."""
    return 100.0 * sum(1 for v in values if v <= current) / len(values)


def implied_price(pe, eps):
    """Band P/E x EPS."""
    return pe * eps


def implied_prices(band, eps):
    """Implied price at every band level for a given EPS."""
    return {k: implied_price(band[k], eps) for k in ('minus2', 'minus1', 'mean', 'plus1', 'plus2')}
