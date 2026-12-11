"""9_PL_Model orchestrator: builds every row 10-62 for the 24 quarters (D..AA) and the 6 FY columns (AC..AH).

Order of calculation (formula map section 2, "Order of calculation"):
  1. levers (levers.compute_levers) and the actual quarters (typed constants + derived rows)
  2. rows 10-15, 17-21, 23 (aic_m1.build_rows)  [+ method 2 / average switch for FY28+ via aic_m2]
  3. 11_Online_Data -> accounts (row 62) and online data (row 26); 12 txn (row 24); 10 IPO/CA (row 25);
     13 e-CAS / e-voting / other operating (row 29)   -- none of these reads a P&L output of its own quarter
  4. quarter by quarter, in time order (treasury is SEQUENTIAL: investment income of t uses the PAT of t-1):
        28 -> 27 -> 30, 31 -> 36, 37, 39 -> 38 (needs 31) -> 40 -> 45 -> 46 -> 47 -> 50
     then the treasury end-of-quarter balance (uses PAT of the quarter and the dividend of the quarter)
  5. FY columns and ratio / growth rows.

FY column rules (parity quirks, named):
  QUIRK_FY_POINT_LINKS   rows 11, 13, 17, 20: the FY value is the Q4 column (AC = G ... AH = AA).
  QUIRK_FY_EPS_SUM       row 50 FY = SUM of the four quarterly EPS (not FY PAT / shares).
  QUIRK_FY27_515         row 23 FY27 = 128+129+129+129 = 515 while row 20 FY27 = 514.
  QUIRK_FY_GROWTH        rows 56-58 FY growth compares with the previous FY column; FY25 empty.
  rows 28, 29 FY only from FY27 (AE..AH); rows 32, 33, 41, 42, 48, 49 exist for actual quarters only.
"""
from __future__ import annotations

from . import aic_m1, aic_m2, online, txn, ipo_ca, cas_other, treasury, costs_workbook, costs_v2, actuals
from .levers import compute_levers
from .periods import (QUARTERS, FYS, N_ACTUAL, fy_of, quarters_of_fy, quarter_end_date)

DEFAULT_SWITCHES = {'aic_source': 'm1', 'm2_k_choice': 'last', 'm2_basis': 'monthly',
                    'costs_mode': 'workbook', 'txn_nowcast_source': 'typed', 'ipo_mode': 'workbook',
                    'share_mode': 'flat', 'residual_mode': 'flat'}

SUM_ROWS = (23, 24, 25, 26, 27, 30, 31, 36, 37, 38, 39, 40, 45, 46, 47, 50)
SUM_ROWS_EST_ONLY = (28, 29)          # FY27..FY30 only
POINT_ROWS = (11, 13, 17, 20)


def _ratio(a, b):
    return a / b


def run(inputs, levers=None, switches=None, v2_evidence=None):
    """costs_mode 'v2' (the switch `costs_v2`) needs the AR evidence: pass `v2_evidence` (costs_v2.load_evidence()) or it is
    loaded from data/extracted. Costs-v2 lever overrides are the keys of `levers` that start with 'v2_'."""
    sw = dict(DEFAULT_SWITCHES)
    sw.update(switches or {})
    if sw['costs_mode'] not in ('workbook', 'v2'):
        raise NotImplementedError("costs_mode '%s' (known: 'workbook', 'v2')" % sw['costs_mode'])
    v2on = sw['costs_mode'] == 'v2'
    v2_ov = {}
    if levers:
        v2_ov = {k[3:]: v for k, v in levers.items() if k.startswith('v2_')}
        levers = {k: v for k, v in levers.items() if not k.startswith('v2_')}
    if v2_ov and not v2on:
        raise KeyError('v2_ lever(s) given but costs_mode is not v2: %s' % ', '.join(sorted(v2_ov)))
    if sw['txn_nowcast_source'] != 'typed':
        raise NotImplementedError('live nowcast (src/engine/cdsl.py) is not wired; only the typed nowcast exists')
    L = compute_levers(inputs, levers)
    shares = L['shares_cr']
    est = QUARTERS[N_ACTUAL:]

    rows = {r: {} for r in range(10, 63)}
    act = actuals.actual_rows(inputs, shares)
    for r, cells in act.items():
        rows[r].update(cells)

    # ---- rows 10-15, 17-21, 23 (method 1) ----
    m1 = aic_m1.build_rows(inputs, L, L['nifty_view'], sw['share_mode'], sw['residual_mode'])
    rp = aic_m1.residual_path(L, sw['residual_mode'])
    for r, cells in m1.items():
        rows[r].update(cells)

    # ---- sheet 11: accounts (row 62) and online data (row 26) ----
    on = online.project(inputs, L, L['share'])
    for q in QUARTERS[:N_ACTUAL]:
        rows[62][q] = inputs['pl_actual'][62][q]['value']
    for q in est:
        rows[62][q] = on[25][q]
        rows[26][q] = on[24][q]
    # ---- sheet 12, 10, 13 (non-sequential parts) ----
    accounts_est = {q: rows[62][q] for q in est}
    tx = txn.project(inputs, L, accounts_est)
    ip = ipo_ca.project(inputs, L, accounts_est, L['share'], sw['ipo_mode'])
    cas = cas_other.project(inputs, L)
    for q in est:
        rows[24][q] = tx[19][q]
        rows[25][q] = ip[41][q]
        rows[29][q] = cas[29][q]

    # ---- AIC source switch (FY28+ only; FY27 bill is already raised) ----
    aic_alt = None
    if sw['aic_source'] != 'm1':
        qe = {quarter_end_date(q): rows[62][q] for q in est}
        m2 = aic_m2.project_bills(inputs['m2_inputs'], qe, L['tariff'], rp, sw['m2_k_choice'])
        m1_by_fy = {fy: {'folios': rows[17][quarters_of_fy(fy)[0]], 'aic': rows[20][quarters_of_fy(fy)[0]]}
                    for fy in ('FY28', 'FY29', 'FY30')}
        aic_alt = aic_m2.aic_by_source(sw['aic_source'], m1_by_fy, m2)
        for fy, v in aic_alt.items():
            for q in quarters_of_fy(fy):
                rows[17][q] = v['folios']
                rows[18][q] = v['folios'] * L['tariff']
                rows[19][q] = rp[fy]
                rows[20][q] = rows[18][q] + rows[19][q]
                rows[23][q] = rows[20][q] / 4
        aic_alt = {'m2': m2, 'm1': m1_by_fy, 'chosen': aic_alt}

    # ---- quarter loop, estimates in time order ----
    for r in (28, 27, 30, 31, 38, 40, 45, 46, 47, 50, 36, 37, 39):
        rows.setdefault(r, {})
    tre = {r: {} for r in (31, 32, 33, 34, 35, 36)}
    start = L['treasury_start']
    fy_pat = {}
    if v2on:
        ev = v2_evidence or costs_v2.load_evidence()
        V = costs_v2.levers(L, ev, act, v2_ov)
        S = costs_v2.new_state(V)
        pbt_by_fy = dict(V['pbt_hist'])
        v2q, v2cap, v2start = {}, {}, {}
    for q in est:
        i = QUARTERS.index(q)
        tre[31][q] = start
        rows[28][q] = treasury.investment_income(start, L['treasury_yield'])
        tre[32][q] = rows[28][q]
        rows[27][q] = rows[28][q] + rows[29][q]
        rows[31][q] = rows[23][q] + rows[24][q] + rows[25][q] + rows[26][q]
        rows[30][q] = rows[31][q] + rows[27][q]
        c = costs_workbook.cost_rows(L, rows, q)
        if v2on:
            fy_q = fy_of(q)
            for fy in ('FY27', 'FY28', 'FY29', 'FY30'):        # FY PBT of earlier FYs is complete when its successor starts
                qs_ = quarters_of_fy(fy)
                if fy not in pbt_by_fy and all(x in rows[45] for x in qs_):
                    pbt_by_fy[fy] = sum(rows[45][x] for x in qs_)
            costs_v2.fy_params(V, S, fy_q, pbt_by_fy)
            v2q[q], four = costs_v2.quarter_costs(V, S, q, rows, {26: cas[26], 27: cas[27]}, L, c)
            rows[36][q], rows[37][q], rows[38][q], rows[39][q] = four[36], four[37], four[38], four[39]
            v2cap[q], v2start[q] = V['capex_cr_year'] / 4.0, start
        else:
            rows[36][q], rows[37][q], rows[39][q] = c[36], c[37], c[39]
            rows[38][q] = rows[31][q] * L['sebi_ipf_ratio']
        rows[40][q] = rows[36][q] + rows[37][q] + rows[38][q] + rows[39][q]
        rows[45][q] = rows[30][q] - rows[40][q]
        rows[46][q] = rows[45][q] * L['tax_rate']
        rows[47][q] = rows[45][q] - rows[46][q]
        rows[50][q] = rows[47][q] / shares
        # treasury end of quarter
        tre[33][q] = rows[47][q]
        for fy in ('FY27', 'FY28', 'FY29'):            # FY PAT of the previous FY is complete by the time it is paid
            qs = quarters_of_fy(fy)
            if all(x in rows[47] for x in qs):
                fy_pat[fy] = sum(rows[47][x] for x in qs)
        tre[34][q] = treasury.dividend(inputs, L, q, fy_pat)
        if v2on:
            tre[35][q] = v2cap[q]
            tre[36][q] = costs_v2.treasury_step(start, tre[33][q], v2q[q]['depreciation'], tre[35][q], tre[34][q])
        else:
            tre[35][q] = L['capex'] / 4
            tre[36][q] = treasury.step(start, tre[33][q], tre[34][q], tre[35][q])
        start = tre[36][q]

    # ---- FY columns ----
    for fy in FYS:
        qs = quarters_of_fy(fy)
        last = qs[-1]
        for r in POINT_ROWS:
            rows[r][fy] = rows[r][last]
        for r in SUM_ROWS:
            rows[r][fy] = sum(rows[r][q] for q in qs)
        if fy in ('FY27', 'FY28', 'FY29', 'FY30'):
            for r in SUM_ROWS_EST_ONLY:
                rows[r][fy] = sum(rows[r][q] for q in qs)
    for p in QUARTERS + FYS:
        rows[53][p] = rows[45][p] / rows[30][p]
        rows[54][p] = rows[47][p] / rows[30][p]
        rows[55][p] = rows[40][p] / rows[30][p]
    for i, q in enumerate(QUARTERS):
        if i >= 4:
            p4 = QUARTERS[i - 4]
            rows[56][q] = rows[30][q] / rows[30][p4] - 1
            rows[57][q] = rows[23][q] / rows[23][p4] - 1
            rows[58][q] = rows[47][q] / rows[47][p4] - 1
    for j, fy in enumerate(FYS):
        if j >= 1:
            pf = FYS[j - 1]
            rows[56][fy] = rows[30][fy] / rows[30][pf] - 1
            rows[57][fy] = rows[23][fy] / rows[23][pf] - 1
            rows[58][fy] = rows[47][fy] / rows[47][pf] - 1

    tag = {q: ('actual' if QUARTERS.index(q) < N_ACTUAL else 'estimate') for q in QUARTERS}
    tag.update({fy: ('actual' if fy in ('FY25', 'FY26') else 'estimate') for fy in FYS})
    # drop the empty helper rows
    rows = {r: v for r, v in rows.items() if v}
    out = {'rows': rows, 'tag': tag, 'levers': L, 'switches': sw,
           'aux': {'online': on, 'txn': tx, 'ipo': ip, 'cas': cas, 'treasury': tre, 'aic_alt': aic_alt,
                   'aic_share': aic_m1.share_path(L, sw['share_mode']), 'aic_residual': rp}}
    if v2on:
        lines = costs_v2.component_lines(v2q, S, V, ev, tag, v2cap, v2start)
        out['v2'] = {'levers': V, 'components': v2q, 'lines': lines, 'state': S, 'evidence': ev}
    return out
