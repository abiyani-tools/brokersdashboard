"""Dashboard METHOD 2 = BO-accounts method = WORKBOOK "method 1" (no workbook sheet; naming is reversed).

Formula in words
  Billed folios (bill year t+1) = average CDSL BO accounts over FY t x k / 100, where k = folios per
  account (billed folios x 100 / average accounts, folios in crore, accounts in lakh).
  AIC = billed folios x Rs 11 + residual of the previous bill year (backtest) or the residual lever (projection).
  Average accounts, "monthly" basis (default, the SEBI-style average):
      (0.5 x Mar(t-1) + 11 month-ends Apr..Feb + 0.5 x Mar(t)) / 12
  "quarter-end" basis: mean of Jun, Sep, Dec, Mar month-ends.
  k rules for bill B (FY25..FY27), prediction uses avg(B-1):
      a_last  : k(B-2)                       (the latest k known)
      b_mean  : mean of all k known before B (k(FY23)..k(B-2))
      c_trend : 2 x k(B-2) - k(B-3)          (additive trend, exactly)
  FY28 nowcast (from the CSV): FY27 to date (Apr-Oct 2026, 7 intervals) or Oct-26 carried flat to Mar-27.

Reproduces: every `monthly`, `quarter-end` and `nowcast` row of `AIC_method1_backtest.csv` (inputs = its `input`
rows, kept in inputs['m2_inputs']).  CSV values are printed with 2-4 decimals; tests compare at the printed precision.

Projection FY28..FY30 (no oracle): bill (t+1) = monthly SEBI average of CDSL BO accounts over FY t x k choice / 100;
k choice 'last' (default = k FY26 = 2.3348), 'mean4' (mean of k FY23..FY26) or 'trend' (2k(t-1) - k(t-2), applied
recursively on its own estimates).  AIC = folios x 11 + the residual lever (same as method 1).

  ASSUMPTION - Tusk assumption pending AB (4 Dec 2026): no month-end exists after the last actual month (Oct-26).
  Projected month-ends are a GEOMETRIC interpolation between the last actual month-end (Oct-26) and the projected
  quarter-end CDSL accounts (P&L row 62 path: Dec-26, Mar-27, Jun-27, ...), and between successive projected
  quarter-ends.

P&L AIC by source: 'm1' (default, parity with the workbook), 'm2', or 'avg' (mean of m1 and m2) for FY28+.  FY27
quarters are unaffected (the bill is already raised; Q3/Q4 FY27 = Q2 FY27 as in the workbook).
"""
from __future__ import annotations

K_RULES = ('a_last', 'b_mean', 'c_trend')
BILL_YEARS = ['FY24', 'FY25', 'FY26', 'FY27']
AVG_YEARS = ['FY23', 'FY24', 'FY25', 'FY26']


def _n(fy):
    return int(fy[2:])


def month_end(year, month):
    dim = [31, 29 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 28, 31, 30, 31, 30,
           31, 31, 30, 31, 30, 31][month - 1]
    return '%04d-%02d-%02d' % (year, month, dim)


def fy_month_ends(fy):
    """Apr..Mar month-end dates of a FY (Apr..Dec in year-1, Jan..Mar in year)."""
    y = 2000 + _n(fy)
    return [month_end(y - 1, m) for m in range(4, 13)] + [month_end(y, m) for m in (1, 2, 3)]


def avg_monthly(bo, fy):
    """Monthly basis: (0.5*Mar(t-1) + Apr..Feb + 0.5*Mar(t)) / 12."""
    ds = fy_month_ends(fy)
    prev_mar = month_end(2000 + _n(fy) - 1, 3)
    return (0.5 * bo[prev_mar] + sum(bo[d] for d in ds[:11]) + 0.5 * bo[ds[11]]) / 12


def avg_quarter_end(bo, fy):
    """Quarter-end basis: mean of Jun, Sep, Dec, Mar month-ends."""
    ds = fy_month_ends(fy)
    q = [ds[2], ds[5], ds[8], ds[11]]
    return sum(bo[d] for d in q) / 4


def avg_to_date(bo, fy, last_date):
    """Partial FY average with half weight on the opening Mar and on the last month: (0.5*Mar + ... + 0.5*last)/n."""
    ds = [d for d in fy_month_ends(fy) if d <= last_date]
    prev_mar = month_end(2000 + _n(fy) - 1, 3)
    pts = [prev_mar] + ds
    n = len(pts) - 1
    return (0.5 * bo[pts[0]] + sum(bo[d] for d in pts[1:-1]) + 0.5 * bo[pts[-1]]) / n


def avg_flat(bo, fy, last_date):
    """Last actual month carried flat to the end of the FY (CSV ASSUMPTION row), 12-interval monthly average."""
    full = dict(bo)
    for d in fy_month_ends(fy):
        if d > last_date:
            full[d] = bo[last_date]
    return avg_monthly(full, fy)


def _avg(bo, fy, basis):
    return avg_monthly(bo, fy) if basis == 'monthly' else avg_quarter_end(bo, fy)


def calibrate_k(m2, basis='monthly'):
    """avg accounts and k (folios per account) for FY23..FY26 (k uses the NEXT year's bill)."""
    bo = m2['bo_accounts_monthly_lakh']
    avg = {fy: _avg(bo, fy, basis) for fy in AVG_YEARS}
    k = {fy: m2['billed_folios_cr'][bf] * 100 / avg[fy] for fy, bf in zip(AVG_YEARS, BILL_YEARS)}
    return {'avg': avg, 'k': k}


def residuals(m2, tariff):
    """Residual by bill year: reported AIC - billed x tariff."""
    return {fy: m2['reported_aic_cr'][fy] - m2['billed_folios_cr'][fy] * tariff for fy in BILL_YEARS}


def k_rule(rule, k, bill_fy):
    """k used for bill B: a_last = k(B-2); b_mean = mean(k(FY23)..k(B-2)); c_trend = 2k(B-2) - k(B-3)."""
    b = _n(bill_fy)
    k1 = k['FY%d' % (b - 2)]
    if rule == 'a_last':
        return k1
    if rule == 'b_mean':
        known = ['FY%d' % y for y in range(23, b - 1)]
        return sum(k[f] for f in known) / len(known)
    if rule == 'c_trend':
        return 2 * k1 - k['FY%d' % (b - 3)]
    raise ValueError(rule)


def backtest(m2, tariff, basis='monthly'):
    """Back-test rows of the CSV. Returns {(rule, bill_fy): dict(k, folios, folio_error, aic, aic_error)}."""
    cal = calibrate_k(m2, basis)
    res = residuals(m2, tariff)
    out = {}
    for rule, bills in (('a_last', ('FY25', 'FY26', 'FY27')), ('b_mean', ('FY26', 'FY27')),
                        ('c_trend', ('FY26', 'FY27'))):
        for b in bills:
            t = 'FY%d' % (_n(b) - 1)
            kk = k_rule(rule, cal['k'], b)
            folios = cal['avg'][t] * kk / 100
            actual = m2['billed_folios_cr'][b]
            aic = folios * tariff + res[t]
            rep = m2['reported_aic_cr'][b]
            out[(rule, b)] = {'k': kk, 'avg': cal['avg'][t], 'folios': folios, 'actual_folios': actual,
                              'folio_error': folios / actual - 1, 'aic': aic, 'reported_aic': rep,
                              'aic_error': aic / rep - 1}
    return out


def nowcast_fy28(m2, tariff):
    """FY28 bill nowcast: to-date and flat variants x a_last / b_mean / c_trend k (CSV `nowcast` section)."""
    bo = m2['bo_accounts_monthly_lakh']
    last = max(bo)
    cal = calibrate_k(m2, 'monthly')
    res27 = residuals(m2, tariff)['FY27']
    avgs = {'to_date': avg_to_date(bo, 'FY27', last), 'flat': avg_flat(bo, 'FY27', last)}
    k = cal['k']
    ks = {'a_last': k['FY26'], 'b_mean': sum(k.values()) / 4, 'c_trend': 2 * k['FY26'] - k['FY25']}
    out = {'avg': avgs, 'k': ks, 'last_month': last}
    for var, a in avgs.items():
        for rule, kk in ks.items():
            f = a * kk / 100
            out[(rule, var)] = {'folios': f, 'aic': f * tariff + res27}
    return out


# ------------------------------------------------------------------ projection FY28..FY30
def project_month_ends(bo, quarter_end_accounts):
    """ASSUMPTION - Tusk assumption pending AB (4 Dec 2026): geometric interpolation of month-end accounts.

    bo = actual monthly accounts (last actual month = max key); quarter_end_accounts = {ISO quarter-end date:
    projected accounts} in date order.  Between two anchors n months apart the value at month i is
    a0 x (a1/a0)^(i/n).  Returns bo extended with every month-end up to the last projected quarter-end.
    """
    out = dict(bo)
    last = max(bo)
    anchors = [(last, bo[last])] + sorted(quarter_end_accounts.items())
    for (d0, a0), (d1, a1) in zip(anchors, anchors[1:]):
        y0, m0 = int(d0[:4]), int(d0[5:7])
        y1, m1 = int(d1[:4]), int(d1[5:7])
        n = (y1 - y0) * 12 + (m1 - m0)
        for i in range(1, n + 1):
            mm = m0 + i
            yy = y0 + (mm - 1) // 12
            mm = (mm - 1) % 12 + 1
            out[month_end(yy, mm)] = a0 * (a1 / a0) ** (float(i) / n)
    return out


def k_choice(m2, choice='last', basis='monthly'):
    """k applied to bills FY28..FY30: {bill_fy: k}. 'last' = k FY26; 'mean4' = mean k FY23..FY26; 'trend' recursive."""
    k = dict(calibrate_k(m2, basis)['k'])
    out = {}
    if choice == 'last':
        for b in ('FY28', 'FY29', 'FY30'):
            out[b] = k['FY26']
    elif choice == 'mean4':
        mean4 = sum(k[f] for f in AVG_YEARS) / 4
        for b in ('FY28', 'FY29', 'FY30'):
            out[b] = mean4
    elif choice == 'trend':
        for b in ('FY28', 'FY29', 'FY30'):
            y = _n(b)
            kb = 2 * k['FY%d' % (y - 2)] - k['FY%d' % (y - 3)]
            out[b] = kb
            k['FY%d' % (y - 1)] = kb           # the estimate of k(FY y-1) feeds the next year's trend
    else:
        raise ValueError(choice)
    return out


def project_bills(m2, quarter_end_accounts, tariff, residual, choice='last'):
    """Bills FY28..FY30: {fy: dict(avg_accounts, k, folios, aic)} (no oracle).

    quarter_end_accounts = {ISO date: projected CDSL BO accounts (lakh)} from P&L row 62 (Dec-26 .. Mar-30).
    """
    bo = project_month_ends(m2['bo_accounts_monthly_lakh'], quarter_end_accounts)
    ks = k_choice(m2, choice)
    out = {}
    for b in ('FY28', 'FY29', 'FY30'):
        t = 'FY%d' % (_n(b) - 1)
        a = avg_monthly(bo, t)
        f = a * ks[b] / 100
        r = residual[b] if isinstance(residual, dict) else residual      # {bill FY: residual} (residual_mode) or one value
        out[b] = {'avg_accounts': a, 'k': ks[b], 'folios': f, 'aic': f * tariff + r}
    return out


def aic_by_source(source, m1_by_fy, m2_by_fy):
    """P&L AIC (and folios) per FY by source: 'm1' (default), 'm2', 'avg' = mean of the two. Dicts keyed by FY."""
    out = {}
    for fy in m1_by_fy:
        if source == 'm1':
            out[fy] = dict(m1_by_fy[fy])
        elif source == 'm2':
            out[fy] = dict(m2_by_fy[fy])
        elif source == 'avg':
            out[fy] = {'folios': (m1_by_fy[fy]['folios'] + m2_by_fy[fy]['folios']) / 2,
                       'aic': (m1_by_fy[fy]['aic'] + m2_by_fy[fy]['aic']) / 2}
        else:
            raise ValueError(source)
    return out
