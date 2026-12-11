"""All model levers, computed from inputs exactly as the workbook does, with an override dict.

`compute_levers(inputs, overrides)` returns ONE flat dict.  Any name in `overrides` replaces the computed value
and flows into every lever that depends on it (the workbook's own coupling is kept: for example a new `share`
changes the demerger fees and so the calibrated IPO intercept and slope; a new `k` changes the AIC path).
Scenarios are overrides.  Names (workbook cell in brackets):

  a, b, r2, n_regression_points        [9a B7, B8, B9]            holder equation
  share, k, k_growth                   [9a B10, B11, B12]         FY27-to-date CDSL share, k FY26, last growth in k
  tariff, residual, billed_folios_fy27 [9a B14, B15, B16]
  share_step, share_step_decay         (share_mode 'decay' only; not workbook cells)
  residual_growth                      (residual_mode 'grow' only; not a workbook cell)
  nifty_view                           [9_PL_Model N10:AA10]      {qkey: QoQ}; override with a number (all 14 quarters),
                                                                   a list of 14, or a partial dict
  txn_nowcast_avg_session, txn_q3fy27_nowcast, txn_rs_per_debit, txn_drift_raw, txn_drift   [9a B22, B24; 12 B7, B8, B9]
  ipo_growth_fy27, ipo_growth_after, ipo_base, ipo_slope, ipo_seasonality (list Q1..Q4), ipo_fee_per_record,
  ipo_h1_actual, ipo_fy26_count, ipo_appetite ({FY: x})                                      [10 B7..B18, B24, C25:F25]
  ipo_q3fy27_count, ipo_runrate_growth_after          (ipo_mode 'runrate' only; not workbook cells)
  online_growth_h2fy27, online_taper, online_growth_fy28/29/30, online_base, online_slope    [11 B7..B13]
  ecas_growth, evoting_growth, other_operating                                               [13 B7, B8, B9]
  treasury_yield, dps, payout, capex, treasury_start                                         [13 B13, B14, B15, B16, B17]
  sebi_ipf_ratio, tax_rate, shares_cr, taper_employee_pp, taper_it_pp,
  employee_growth / it_growth / admin_growth ({'H2FY27','FY28','FY29','FY30'})              [9a B29..B33, B41:E43]
"""
from __future__ import annotations

from . import aic_m1, online, txn, ipo_ca, cas_other, treasury, costs_workbook, actuals
from .periods import QUARTERS, N_ACTUAL


def resolve_nifty_view(inputs, spec):
    base = dict(inputs['nifty_view'])
    est = QUARTERS[N_ACTUAL:]
    if spec is None:
        return base
    if isinstance(spec, (int, float)):
        return {q: float(spec) for q in est}
    if isinstance(spec, (list, tuple)):
        if len(spec) != len(est):
            raise ValueError('nifty_view list needs %d values' % len(est))
        return dict(zip(est, spec))
    base.update(spec)
    return base


def compute_levers(inputs, overrides=None):
    ov = dict(overrides or {})
    L = {}
    L.update(aic_m1.levers(inputs, ov))
    L['nifty_view'] = resolve_nifty_view(inputs, ov.get('nifty_view'))
    L.update(online.levers(inputs, ov))
    L.update(txn.levers(inputs, ov))
    L.update(ipo_ca.levers(inputs, L['share'], ov))
    if isinstance(ov.get('ipo_appetite'), dict):
        merged = dict(inputs['ipo']['appetite_factor'])
        merged.update(ov['ipo_appetite'])
        L['ipo_appetite'] = merged
    L.update(cas_other.levers(inputs, ov))
    # costs and treasury need the actual rows (typed constants), with the final share count
    shares = ov.get('shares_cr', inputs['shares_cr'])
    act = actuals.actual_rows(inputs, shares)
    L.update(costs_workbook.levers(inputs, act, ov))
    fy26_eps = sum(act[50]['Q%dFY26' % q] for q in (1, 2, 3, 4))
    inv = sum(act[28][q] for q in ('Q2FY26', 'Q3FY26', 'Q4FY26'))
    L.update(treasury.levers(inputs, act[47]['Q1FY27'], act[47]['Q2FY27'], fy26_eps, inv, ov))
    unknown = [k for k in ov if k not in L]
    if unknown:
        raise KeyError('unknown lever(s): %s' % ', '.join(sorted(unknown)))
    return L
