"""Dashboard METHOD 1 = market-holders method = WORKBOOK "Method 2" (sheets 4-9).  [naming is reversed]

Formula in words
  Annual issuer charges (AIC) for a bill year = billed folios x Rs 11 + residual.
  Billed folios (bill year t+1, raised in April) = average market holders over FY t x CDSL share of
  demat accounts x k, where k is the multiplier calibrated on the previous bill (k = m / share, with
  m = billed folios / average holders).  Holders grow each quarter by a + b x (Nifty 500 return over the
  12 months to the PRIOR quarter-end); a, b come from an OLS fit on past quarters.

Workbook cells reproduced
  8a_Mkt_Data   AP/AQ -> 9a_PL_Drivers B7 (a), B8 (b), B9 (R2)       -> `holder_equation`
  5_CDSL_Share  E (monthly share), C62:C66 (FY average)             -> `share_by_fy`
  6_Method2     rows 8-13 (avg holders), 18-21 (billed, m, share, k) -> `calibration`
  6_Method2     rows 27-39 and 44-49 (walk-forward back-test)        -> `walk_forward`
  6_Method2     G13 + 7_FY28_Estimate B5:B8 (FY28 nowcast)           -> `nowcast_fy28`
  1_Inputs      F14:F17, F21:F24 (reported AIC, residual)            -> `aic_and_residual`
  9_PL_Model    rows 10-15, 17-21, 23                                -> `build_rows`
  trended-k back-test (map 6.1, text of 9_PL_Model!A71)              -> `trended_k_backtest`

Parity quirks (each is named so a later switch can replace it)
  QUIRK_FIXED_REG_WINDOW   regression window is 8a rows 8..50 and the date gate DATE(2022,3,1): 19 points.
  QUIRK_FY27_SHARE_HELD    the CDSL share for every projected year is the FY27-to-date average (6 months).
  QUIRK_FY27_BILL_514      FY27 reported AIC = (H1) x 2 = 514 is used for the residual and the back-test,
                           but the P&L FY27 AIC row 23 sums 128+129+129+129 = 515 (N23, O23 = M23).
  QUIRK_K_EXPONENT_TYPED   k growth compounds with typed exponents 1, 2, 3 per FY block (FY28, FY29, FY30).
  QUIRK_ROW17_ANCHORS      FY28 bill uses the FY27 average held in column O (Q4FY27), FY29 uses S, FY30 uses W.
  QUIRK_FY27_AVG_SHAPE     6_Method2!G13 = (0.5*Mar + Jun + 0.5*Sep)/2 (two intervals, not four).
  QUIRK_K_ADDITIVE_SHEET7  7_FY28_Estimate!F21 trended k is additive, the P&L is multiplicative (not ported).

Switch share_mode 'decay' (named switch `share_decay`, not in the workbook; AB approved 11 Dec 2026)
  The workbook holds the CDSL share at the FY27-to-date average for every projected bill.  Under 'decay' the share of
  each projected holder year rises by share_step (2.15 pp, AB: the average of the FY24..FY27 rises on the table's
  one-decimal figures 2.8 / 4.0 / 1.4 / 0.4) decaying by share_step_decay (0.95) a year:
    holder FY27 = share (to date, actual)        -> FY28 bill
    holder FY28 = share + step                   -> FY29 bill
    holder FY29 = share + step x (1 + 0.95)      -> FY30 bill
    holder FY30 = share + step x (1 + 0.95 + 0.95^2)   (no bill inside the model)
  Only the AIC bills use this path; the `share` lever elsewhere (accounts, online data, demerger fees) is unchanged.

Switch residual_mode 'grow' (named switch `residual_growth`, not in the workbook; AB approved 11 Dec 2026)
  The workbook holds the residual (AIC beyond folios x Rs 11) at the FY27 value for every projected bill.  Under 'grow'
  it rises residual_growth (10%) a year from the FY28 bill: FY28 = FY27 x 1.10, FY29 = x 1.10^2, FY30 = x 1.10^3.
  Both AIC methods (market holders and BO accounts) use the same path.
"""
from __future__ import annotations

from .periods import QUARTERS, QCOLS, N_ACTUAL, quarter_end_date, quarters_of_fy
from .stats import ols

SHARE_STEP = 0.0215          # share_mode 'decay': first-year rise in the CDSL share (AB, 11 Dec 2026)
SHARE_STEP_DECAY = 0.95      # each later year's rise = previous rise x 0.95
SHARE_MODES = ('flat', 'decay')
RESIDUAL_GROWTH = 0.10       # residual_mode 'grow': yearly growth of the residual from the FY28 bill (AB, 11 Dec 2026)
RESIDUAL_MODES = ('flat', 'grow')
BILL_YEARS = ['FY24', 'FY25', 'FY26', 'FY27']      # 1_Inputs rows 6-9 / 21-24
AVG_YEARS = ['FY23', 'FY24', 'FY25', 'FY26']        # 6_Method2 columns C..F (year averaged over)


def _fy_num(fy):
    return int(fy[2:])


def _fy(n):
    return 'FY%d' % n


# ---------------------------------------------------------------- 8a: Nifty / holders series
def mkt_series(inputs):
    """List of dict rows for 8a rows 6..50: date, row, close, holders_cr (None before Dec-15)."""
    out = []
    for i, d in enumerate(inputs['mkt_dates']):
        h = inputs['holders_qe_cr'].get(d)
        if h is None:
            h = inputs['holders_typed_cr'].get(d)
        out.append({'row': 6 + i, 'date': d, 'close': inputs['nifty500_close'][d], 'holders_cr': h})
    return out


def _derived(series):
    """8a L (holder growth QoQ), O (Nifty QoQ), R (trailing 4Q to this qtr-end), S (R of prior row)."""
    n = len(series)
    L, O, R, S = [None] * n, [None] * n, [None] * n, [None] * n
    for i in range(n):
        if i >= 1:
            O[i] = series[i]['close'] / series[i - 1]['close'] - 1
            if series[i]['holders_cr'] is not None and series[i - 1]['holders_cr'] is not None:
                L[i] = series[i]['holders_cr'] / series[i - 1]['holders_cr'] - 1
        if i >= 4:
            R[i] = series[i]['close'] / series[i - 4]['close'] - 1
        if i >= 1 and R[i - 1] is not None:
            S[i] = R[i - 1]
    return L, O, R, S


def holder_equation(inputs):
    """9a B7 (a), B8 (b), B9 (R2) and the number of points. QUIRK_FIXED_REG_WINDOW: rows 8..50, date gate."""
    series = mkt_series(inputs)
    L, _, _, S = _derived(series)
    gate = inputs['typed_in_formula']['holder_regression_first_date']
    ys, xs = [], []
    for i, rec in enumerate(series):
        if rec['row'] < 8 or rec['row'] > 50:
            continue
        if rec['date'] >= gate and L[i] is not None and S[i] is not None:
            ys.append(L[i])
            xs.append(S[i])
    fit = ols(xs, ys)
    return {'a': fit['intercept'], 'b': fit['slope'], 'r2': fit['rsq'], 'n': fit['n']}


def actual_market_rows(inputs, qkey):
    """P&L rows 10-14 for an actual quarter: 8a O, E, S, G, L at the quarter-end date."""
    series = mkt_series(inputs)
    L, O, R, S = _derived(series)
    d = quarter_end_date(qkey)
    i = [r['date'] for r in series].index(d)
    return {10: O[i], 11: series[i]['close'], 12: S[i], 13: series[i]['holders_cr'], 14: L[i]}


# ---------------------------------------------------------------- 5_CDSL_Share
def monthly_share(inputs):
    """5_CDSL_Share col E: CDSL / (CDSL + NSDL), blank when either is missing."""
    out = {}
    for d, c in inputs['cdsl_bo_lakh'].items():
        n = inputs['nsdl_lakh'].get(d)
        out[d] = c / (c + n) if (c is not None and n is not None) else None
    return out


def share_by_fy(inputs):
    """5_CDSL_Share C62:C66 and B62:B66. QUIRK: simple average of monthly shares, blank months dropped."""
    sh = monthly_share(inputs)
    acc = {}
    for d, v in sh.items():
        if v is None:
            continue
        acc.setdefault(inputs['cdsl_share_fy_key'][d], []).append(v)
    return {fy: {'months': len(vs), 'share': sum(vs) / len(vs)} for fy, vs in acc.items()}


# ---------------------------------------------------------------- 6_Method2
def avg_holders(inputs, avg_fy):
    """6_Method2 row 13: (0.5*opening Mar + Jun + Sep + Dec + 0.5*closing Mar) / 4 for avg_fy in FY23..FY26."""
    n = _fy_num(avg_fy)
    ds = [quarter_end_date('Q4FY%d' % (n - 1))] + [quarter_end_date('Q%dFY%d' % (q, n)) for q in (1, 2, 3, 4)]
    h = [inputs['holders_qe_cr'][d] for d in ds]
    return (0.5 * h[0] + h[1] + h[2] + h[3] + 0.5 * h[4]) / 4


def avg_holders_fy27_to_date(inputs):
    """6_Method2!G13 = (0.5*G8 + G9 + 0.5*G10)/2. QUIRK_FY27_AVG_SHAPE (Mar-26, Jun-26, Sep-26)."""
    h = inputs['holders_qe_cr']
    return (0.5 * h['2026-03-31'] + h['2026-06-30'] + 0.5 * h['2026-09-30']) / 2


def aic_and_residual(inputs):
    """1_Inputs: reported AIC by FY (F14:F17) and residual (F21:F24). FY27 = H1 x typed 2 (QUIRK_FY27_BILL_514)."""
    q = inputs['aic_quarterly_cr']
    fac = inputs['typed_in_formula']['fy27_aic_annualisation_factor']
    aic = {'FY24': sum(q['FY24']), 'FY25': sum(q['FY25']), 'FY26': sum(q['FY26']),
           'FY27': (q['FY27'][0] + q['FY27'][1]) * fac}
    tariff = inputs['tariff_rs_per_folio']
    res = {fy: aic[fy] - inputs['billed_folios_cr'][fy] * tariff for fy in BILL_YEARS}
    return {'aic': aic, 'residual': res, 'folio_aic': {fy: inputs['billed_folios_cr'][fy] * tariff
                                                       for fy in BILL_YEARS}}


def calibration(inputs):
    """6_Method2 rows 13, 18-21 for the averaged years FY23..FY26 (columns C..F) plus FY27 to date."""
    shares = share_by_fy(inputs)
    out = {'avg_holders': {}, 'billed': {}, 'm': {}, 'share': {}, 'k': {}}
    for avg_fy, bill_fy in zip(AVG_YEARS, BILL_YEARS):
        out['avg_holders'][avg_fy] = avg_holders(inputs, avg_fy)
        out['billed'][avg_fy] = inputs['billed_folios_cr'][bill_fy]
        out['m'][avg_fy] = out['billed'][avg_fy] / out['avg_holders'][avg_fy]
        out['share'][avg_fy] = shares[avg_fy]['share']
        out['k'][avg_fy] = out['m'][avg_fy] / out['share'][avg_fy]
    out['avg_holders']['FY27'] = avg_holders_fy27_to_date(inputs)
    out['share']['FY27'] = shares['FY27']['share']
    return out


def walk_forward(inputs):
    """6_Method2 rows 27-39 and 44-49. Predict each bill with only information up to the prior year.

    Keyed by bill year (FY25, FY26, FY27); t = FY24, FY25, FY26 is the year averaged over.
    """
    cal = calibration(inputs)
    ar = aic_and_residual(inputs)
    tariff = inputs['tariff_rs_per_folio']
    out = {}
    for bill_fy, t, tprev, tprev2 in (('FY25', 'FY24', 'FY23', None), ('FY26', 'FY25', 'FY24', 'FY23'),
                                      ('FY27', 'FY26', 'FY25', 'FY24')):
        pred = cal['avg_holders'][t] * cal['share'][t] * cal['k'][tprev]
        actual = inputs['billed_folios_cr'][bill_fy]
        aic_pred = pred * tariff + ar['residual'][t]
        rec = {'avg_holders': cal['avg_holders'][t], 'share': cal['share'][t], 'k_prev': cal['k'][tprev],
               'pred_folios': pred, 'actual_folios': actual, 'folio_error': pred / actual - 1,
               'pred_aic_folio_part': pred * tariff, 'residual_prev': ar['residual'][t],
               'pred_aic': aic_pred, 'reported_aic': ar['aic'][bill_fy], 'aic_error': aic_pred / ar['aic'][bill_fy] - 1}
        # variants (a) last m, (b) m trend; (c) is the row above
        va = cal['avg_holders'][t] * cal['m'][tprev]
        rec['variant_a_pred'] = va
        rec['variant_a_error'] = va / actual - 1
        if tprev2 is not None:
            vb = cal['avg_holders'][t] * (2 * cal['m'][tprev] - cal['m'][tprev2])
            rec['variant_b_pred'] = vb
            rec['variant_b_error'] = vb / actual - 1
        out[bill_fy] = rec
    out['mae_folios'] = sum(abs(out[f]['folio_error']) for f in ('FY25', 'FY26', 'FY27')) / 3
    out['mae_aic'] = sum(abs(out[f]['aic_error']) for f in ('FY25', 'FY26', 'FY27')) / 3
    return out


def trended_k_backtest(inputs):
    """Map 6.1 trended-k back-test (no workbook cell; text of 9_PL_Model!A71 quotes -1.8% / -0.5%).

    pred bill(t+1) = avg_holders(t) x share(t) x k(t-1) x (k(t-1)/k(t-2)), multiplicative growth as in the P&L.
    FY26 bill: t = FY25; FY27 bill: t = FY26.  Expected -1.830% and -0.475%.
    """
    cal = calibration(inputs)
    out = {}
    for bill_fy, t, t1, t2 in (('FY26', 'FY25', 'FY24', 'FY23'), ('FY27', 'FY26', 'FY25', 'FY24')):
        pred = cal['avg_holders'][t] * cal['share'][t] * cal['k'][t1] * (cal['k'][t1] / cal['k'][t2])
        actual = inputs['billed_folios_cr'][bill_fy]
        out[bill_fy] = {'pred_folios': pred, 'actual_folios': actual, 'error': pred / actual - 1}
    return out


def nowcast_fy28(inputs, residual=None):
    """6_Method2!G13 x G20 x F21 (= 7_FY28_Estimate B5*B6*B7): FY28 billed folios and AIC (530.775)."""
    cal = calibration(inputs)
    folios = cal['avg_holders']['FY27'] * cal['share']['FY27'] * cal['k']['FY26']
    res = aic_and_residual(inputs)['residual']['FY27'] if residual is None else residual
    return {'folios': folios, 'aic': folios * inputs['tariff_rs_per_folio'] + res}


# ---------------------------------------------------------------- levers owned by this method
def levers(inputs, overrides=None):
    """Levers 9a B7:B12, B14:B16 computed exactly as the workbook; `overrides` replace any of them."""
    ov = overrides or {}
    eq = holder_equation(inputs)
    cal = calibration(inputs)
    ar = aic_and_residual(inputs)
    L = {'a': eq['a'], 'b': eq['b'], 'r2': eq['r2'], 'n_regression_points': eq['n'],
         'share': cal['share']['FY27'], 'k': cal['k']['FY26'],
         'k_growth': cal['k']['FY26'] / cal['k']['FY25'] - 1,
         'tariff': inputs['tariff_rs_per_folio'], 'residual': ar['residual']['FY27'],
         'billed_folios_fy27': inputs['billed_folios_cr']['FY27'],
         'share_step': SHARE_STEP, 'share_step_decay': SHARE_STEP_DECAY,      # share_mode 'decay' only
         'residual_growth': RESIDUAL_GROWTH}                                 # residual_mode 'grow' only
    for key in list(L):
        if key in ov:
            L[key] = ov[key]
    return L


def share_path(L, mode='flat'):
    """CDSL share by HOLDER year FY27..FY30 (the FY27 holder year feeds the FY28 bill). 'flat' = the workbook."""
    if mode not in SHARE_MODES:
        raise NotImplementedError("share_mode '%s' (known: %s)" % (mode, ', '.join(SHARE_MODES)))
    out, s, step = {'FY27': L['share']}, L['share'], L['share_step']
    for fy in ('FY28', 'FY29', 'FY30'):
        if mode == 'decay':
            s = s + step
            step = step * L['share_step_decay']
        out[fy] = s
    return out


def residual_path(L, mode='flat'):
    """Residual (Rs crore) by BILL year FY28..FY30. 'flat' = the workbook (the FY27 residual every year)."""
    if mode not in RESIDUAL_MODES:
        raise NotImplementedError("residual_mode '%s' (known: %s)" % (mode, ', '.join(RESIDUAL_MODES)))
    g = L['residual_growth'] if mode == 'grow' else 0.0
    return {fy: L['residual'] * (1 + g) ** n for n, fy in enumerate(('FY28', 'FY29', 'FY30'), 1)}


# ---------------------------------------------------------------- 9_PL_Model rows 10-15, 17-21, 23
def build_rows(inputs, L, nifty_view=None, share_mode='flat', residual_mode='flat'):
    """Rows 10-15, 17-21 and 23 (method-1 AIC) for all 24 quarters: {row: {qkey: value}}.

    L = levers dict (names as in `levers`).  nifty_view = {qkey: QoQ} for the 14 estimate quarters
    (default inputs['nifty_view']).  Estimates follow the 9_PL_Model formulas column by column.
    """
    view = nifty_view if nifty_view is not None else inputs['nifty_view']
    shp = share_path(L, share_mode)
    rp = residual_path(L, residual_mode)
    ar = aic_and_residual(inputs)
    cal = calibration(inputs)
    rows = {r: {} for r in (10, 11, 12, 13, 14, 15, 17, 18, 19, 20, 21, 23)}
    tariff = L['tariff']
    pla = inputs['pl_actual']
    # actual quarters
    for i in range(N_ACTUAL):
        k = QUARTERS[i]
        m = actual_market_rows(inputs, k)
        for r in (10, 11, 12, 13, 14):
            rows[r][k] = m[r]
        fy = k[2:]
        if fy in ('FY25', 'FY26'):
            bill = inputs['billed_folios_cr'][fy]
        else:
            bill = L['billed_folios_fy27']
        rows[17][k] = bill
        rows[18][k] = bill * tariff
        rows[19][k] = ar['residual'][fy]
        rows[20][k] = ar['aic'][fy]
        rows[21][k] = cal['k'][{'FY25': 'FY24', 'FY26': 'FY25', 'FY27': 'FY26'}[fy]]
        rows[23][k] = pla[23][k]['value']
    # K15 (Q4FY26): FY26 average holders
    rows[15]['Q4FY26'] = (0.5 * rows[13]['Q4FY25'] + rows[13]['Q1FY26'] + rows[13]['Q2FY26']
                          + rows[13]['Q3FY26'] + 0.5 * rows[13]['Q4FY26']) / 4
    # estimates, column by column (order of calculation: 10 -> 11..14 -> 15 at Q4 -> 17..21 -> 23)
    for i in range(N_ACTUAL, len(QUARTERS)):
        k, p1, p4, p5 = QUARTERS[i], QUARTERS[i - 1], QUARTERS[i - 4], QUARTERS[i - 5]
        fy = k[2:]
        rows[10][k] = view[k]
        rows[11][k] = rows[11][p1] * (1 + rows[10][k])
        rows[12][k] = rows[11][p1] / rows[11][p5] - 1
        rows[13][k] = rows[13][p1] * (1 + L['a'] + L['b'] * rows[12][k])
        rows[14][k] = rows[13][k] / rows[13][p1] - 1
        if k.startswith('Q4'):   # FY average of THIS FY, held in the Q4 column only
            q = quarters_of_fy(fy)
            rows[15][k] = (0.5 * rows[13][QUARTERS[i - 4]] + rows[13][q[0]] + rows[13][q[1]]
                           + rows[13][q[2]] + 0.5 * rows[13][k]) / 4
        if fy == 'FY27':
            rows[17][k] = L['billed_folios_fy27']
            rows[19][k] = ar['residual']['FY27']          # '1_Inputs'!F24 (QUIRK: two routes to 87.97)
            rows[20][k] = ar['aic']['FY27']               # 514 (QUIRK_FY27_BILL_514)
            rows[21][k] = cal['k']['FY26']
        else:
            prev_q4 = 'Q4FY%d' % (int(fy[2:]) - 1)       # QUIRK_ROW17_ANCHORS: O15, S15, W15
            expo = inputs['typed_in_formula']['k_growth_exponent_by_fy'][fy]   # QUIRK_K_EXPONENT_TYPED
            rows[21][k] = L['k'] * (1 + L['k_growth']) ** expo
            rows[17][k] = rows[15][prev_q4] * shp[prev_q4[2:]] * rows[21][k]   # holder year = FY before the bill
            rows[19][k] = rp[fy]
        rows[18][k] = rows[17][k] * tariff
        if fy != 'FY27':
            rows[20][k] = rows[18][k] + rows[19][k]
        rows[23][k] = rows[23]['Q2FY27'] if fy == 'FY27' else rows[20][k] / 4   # N23, O23 = $M$23
    return rows
