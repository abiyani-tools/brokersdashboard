"""Plain-Python equivalents of the Excel statistics the workbook uses (INTERCEPT, SLOPE, RSQ, STEYX).

Same definitions as Excel (ordinary least squares of y on x; STEYX divides by n-2).
"""
from __future__ import annotations

import math


def ols(xs, ys):
    """Return dict(intercept, slope, rsq, steyx, n) for y = intercept + slope * x."""
    n = len(xs)
    if n != len(ys) or n < 3:
        raise ValueError('need at least 3 paired points')
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    intercept = my - slope * mx
    rsq = (sxy * sxy) / (sxx * syy)
    steyx = math.sqrt((syy - sxy * sxy / sxx) / (n - 2))
    return {'intercept': intercept, 'slope': slope, 'rsq': rsq, 'steyx': steyx, 'n': n}


def mean(xs):
    return sum(xs) / len(xs)
