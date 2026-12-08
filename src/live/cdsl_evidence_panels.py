"""CDSL evidence panels the spec lists (docs/CDSL_DASHBOARD_SPEC.md sections 3.1, 3.3, 3.4, 3.5, 5) beyond the calibration and
back-test panels of cdsl_model_publish.evidence_rows.  Pure builders: every figure comes from the workbook fixture cells, the
engine's own inputs, or the sourced files in data/extracted/ (page references travel with the numbers); what cannot be sourced is
published as an explicit [SOURCE NEEDED: ...] payload, never as a number.

`extra_panels(inputs, model, fx)` -> [(panel, chart_key, payload, refs)], appended by cdsl_model_publish.evidence_rows.
"""
from __future__ import annotations

import json
import os
import re

from ..engine.cdsl_model import aic_m1, aic_m2, ipo_ca, costs_v2 as C2

_EXTRACTED = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'extracted')
HIST_FYS = C2.HIST_FYS
SOURCE_NEEDED = 'status'            # key of a payload that has no figure to show; value 'source_needed'


def _load(name):
    with open(os.path.join(_EXTRACTED, name)) as fh:
        return json.load(fh)


def _cell(fx, sheet, ref):
    x = fx['cells'][sheet].get(ref)
    return None if x is None else x['v']


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _fy_of_month(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return 'FY%02d' % ((y + (1 if m >= 4 else 0)) % 100)


# ---------------------------------------------------------------- AIC method 1: the shareholder-DB evidence (workbook 8a / 8b)
def _mkt_rows(fx):
    """8a_Mkt_Data rows 8-50 (Mar-2016 to Sep-2026): the quarterly holder series from shareholder_db_master.xlsx (cleaned)."""
    out = []
    for r in range(8, 51):
        c = lambda col: _cell(fx, '8a_Mkt_Data', '%s%d' % (col, r))
        out.append({'quarter': c('A'), 'row': r, 'cleaned_holders_cr': c('G'), 'same_cos_prior_cr': c('H'),
                    'same_cos_this_cr': c('I'), 'new_isin_holders_cr': c('J'), 'seasoned_organic_qoq': c('K'),
                    'total_qoq': c('L'), 'organic_qoq': c('M'), 'new_isin_contribution': c('N'), 'n500_qoq': c('O')})
    return out


def m1_up_down(fx):
    """Holder growth in quarters the Nifty 500 rose vs fell (8b rows 27-28 are the cached check)."""
    rows = _mkt_rows(fx)
    pts = [r for r in rows if _num(r['organic_qoq']) and _num(r['n500_qoq'])]

    def bucket(label, sel):
        xs = [r for r in pts if sel(r)]
        return {'type': label, 'quarters': len(xs), 'avg_organic_qoq': sum(r['organic_qoq'] for r in xs) / len(xs),
                'quarters_organic_negative': sum(1 for r in xs if r['organic_qoq'] < 0),
                'avg_total_qoq': sum(r['total_qoq'] for r in xs) / len(xs)}
    up = bucket('Market up (Nifty 500 QoQ > 0)', lambda r: r['n500_qoq'] > 0)
    dn = bucket('Market down (Nifty 500 QoQ <= 0)', lambda r: r['n500_qoq'] <= 0)
    cached = {'up_quarters': _cell(fx, '8b_Mkt_Results', 'C27'), 'up_avg_organic': _cell(fx, '8b_Mkt_Results', 'D27'),
              'up_organic_negative': _cell(fx, '8b_Mkt_Results', 'E27'), 'down_quarters': _cell(fx, '8b_Mkt_Results', 'C28'),
              'down_avg_organic': _cell(fx, '8b_Mkt_Results', 'D28'), 'down_organic_negative': _cell(fx, '8b_Mkt_Results', 'E28')}
    return {'rows': [up, dn], 'quarters': [{'quarter': r['quarter'], 'n500_qoq': r['n500_qoq'], 'organic_qoq': r['organic_qoq'],
                                            'total_qoq': r['total_qoq']} for r in pts],
            'cached_8b': cached, 'n_quarters': len(pts),
            'note': 'Organic = the same companies in both quarters; Nifty 500 QoQ from niftyindices.com closes. '
                    'Cached 8b rows 27-28 are shown as a check, not used.'}


def m1_organic_vs_new(fx):
    """Organic vs new-listing holder growth by quarter (8a G:N; the shareholder DB cleaned of spikes, gaps filled)."""
    rows = _mkt_rows(fx)
    last = rows[-6:]                                    # Jun-25 .. Sep-26
    cum = 1.0
    for r in last:
        cum *= 1 + r['organic_qoq']
    g = {r['quarter']: r['cleaned_holders_cr'] for r in rows}
    return {'rows': [{k: v for k, v in r.items() if k != 'row'} for r in rows],
            'cumulative_organic': {'from': last[0]['quarter'], 'to': last[-1]['quarter'], 'quarters': len(last), 'value': cum - 1,
                                   'cached_8b_C40': _cell(fx, '8b_Mkt_Results', 'C40')},
            'cleaned_growth': {'from': 'Mar-2025', 'to': 'Sep-2026', 'value': g['Sep-2026'] / g['Mar-2025'] - 1,
                               'cached_8b_C41': _cell(fx, '8b_Mkt_Results', 'C41')},
            'definitions': {'organic_qoq': 'same-company holders this quarter / prior quarter - 1 (each company must have a valid '
                                           'count in both)',
                            'new_isin_contribution': 'holders of companies appearing for the first time that quarter (IPOs, '
                                                     'demergers, coverage additions) / prior-quarter total holders',
                            'seasoned_organic_qoq': 'organic growth of companies listed 5+ quarters'}}


def _correl(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    return sxy / (sxx * syy) ** 0.5


def m1_index_choice(fx):
    """Why the holder equation uses the Nifty 500 12-month return to the PRIOR quarter-end: the same quarterly holder growth
    (8a L, Mar-22 to Sep-26, the 9a B7:B9 window) correlated with the alternative drivers, plus the annual check (8c)."""
    rows8a = range(32, 51)                                       # Mar-2022 .. Sep-2026
    c = lambda col, r: _cell(fx, '8a_Mkt_Data', '%s%d' % (col, r))
    y = [c('L', r) for r in rows8a]
    tests = [('Nifty 500, 12 months to prior quarter-end (used)', 'S', True),
             ('Smallcap 100, 12 months to prior quarter-end', 'T', False),
             ('Nifty 500, same quarter (no lag)', 'O', False),
             ('Nifty 500, prior quarter only', 'U', False)]
    out = []
    for label, col, used in tests:
        x = [c(col, r) for r in rows8a]
        pairs = [(a, b) for a, b in zip(x, y) if _num(a) and _num(b)]
        r = _correl([a for a, _ in pairs], [b for _, b in pairs])
        out.append({'label': label, 'used': used, 'correlation': r, 'r2': r * r, 'n': len(pairs),
                    'cells': '8a_Mkt_Data L32:L50 vs %s32:%s50' % (col, col)})
    annual = [{'label': 'Nifty 500, prior FY', 'correlation': _cell(fx, '8c_Mkt_FY', 'B19'), 'cells': '8c_Mkt_FY!B19'},
              {'label': 'Smallcap 100, prior FY', 'correlation': _cell(fx, '8c_Mkt_FY', 'B20'), 'cells': '8c_Mkt_FY!B20'}]
    return {'rows': out, 'annual': annual, 'y_label': 'Total holder growth QoQ (market-wide), Mar-2022 to Sep-2026',
            'note': 'Holders do not move with the market in the same quarter; they follow a sustained rally with a lag. '
                    'The Smallcap 100 fits as well or better; the Nifty 500 is kept because it is the broad market and the '
                    'index the house view is set on.'}


def _bo_series():
    m = _load('cdsl_market_series.json')['series']['cdsl_bo_lakh']
    return {x['period_key']: x for x in m}


def m1_implied_folios_monthly(inputs):
    """Billed folios of each FY's bill / CDSL BO accounts at each month-end of the FY the bill is based on.  FY27 months use the
    to-date Method 1 nowcast (7_FY28_Estimate), labelled."""
    m2 = inputs['m2_inputs']
    cal = aic_m1.calibration(inputs)
    nc = aic_m1.nowcast_fy28(inputs)
    folios = {fy: ('actual billed folios', v) for fy, v in cal['billed'].items()}
    folios['FY27'] = ('Method 1 nowcast of the FY28 bill (not yet billed)', nc['folios'])
    rows, per_fy = [], {}
    for d, acc in sorted(m2['bo_accounts_monthly_lakh'].items()):
        fy = _fy_of_month(d[:7])
        if fy not in folios:
            continue
        basis, f = folios[fy]
        v = f * 100.0 / acc                              # crore folios -> lakh; per lakh accounts
        rows.append({'month': d[:7], 'avg_fy': fy, 'accounts_lakh': acc, 'folios_cr': f, 'basis': basis,
                     'implied_folios_per_account': v})
        per_fy.setdefault(fy, []).append(v)
    ck = aic_m2.calibrate_k(m2, 'monthly')
    fys = [{'avg_fy': fy, 'folios_cr': folios[fy][1], 'basis': folios[fy][0], 'months': len(v), 'min': min(v), 'max': max(v),
            'mean_of_months': sum(v) / len(v), 'k_monthly_basis': ck['k'].get(fy)} for fy, v in per_fy.items()]
    return {'rows': rows, 'fys': fys,
            'note': 'Implied folios per account = folios billed in April after the FY (Cr x 100) / CDSL BO accounts at the month-end '
                    '(lakh). The model calibrates k on the average of the 12 monthly intervals (column k_monthly_basis); this '
                    'shows how far each month sits from it.'}


def m2_bo_monthly(inputs):
    off = _bo_series()
    rows = []
    for d, acc in sorted(inputs['m2_inputs']['bo_accounts_monthly_lakh'].items()):
        o = off.get(d[:7])
        rows.append({'month': d[:7], 'accounts_lakh': acc, 'official_lakh': o['value'] if o else None,
                     'source_ref': o['source_ref'] if o else None})
    ck = aic_m2.calibrate_k(inputs['m2_inputs'], 'monthly')
    return {'rows': rows, 'fy_average_lakh': ck['avg'],
            'note': 'accounts_lakh is the value the model uses (CDSL_BO_accounts_monthly.csv, whole lakh before Nov-26); '
                    'official_lakh is the SEBI bulletin / cdslindia.com value in data/extracted/cdsl_market_series.json'}


def m2_active_accounts():
    return {SOURCE_NEEDED: 'source_needed',
            'note': '[SOURCE NEEDED: AB\'s reasons for rejecting active accounts as the Method 2 base (build plan section 3c, '
                    'CDSL_AIC_Tracker_Build_Plan.md). That file is not in this repository; the text is shown here as soon as '
                    'it is supplied. The spec (section 5, Tab 1) asks for the note; no figure is shown for it.]'}


# ---------------------------------------------------------------- Transaction: back-test misses and revenue per trade
def txn_backtest(inputs):
    cash = _load('cdsl_cash_trades_quarterly.json')
    trades = {x['quarter']: x for x in cash['quarters']}
    rate = inputs['txn']['rs_per_debit']
    key = lambda q: '%s FY 20%s' % (q[:2], q[-2:])
    charges = {q: v['value'] for q, v in inputs['pl_actual'][24].items() if key(q) in trades}
    qs = [q for q in ('Q3FY25', 'Q4FY25', 'Q1FY26', 'Q2FY26', 'Q3FY26', 'Q4FY26', 'Q1FY27', 'Q2FY27') if q in charges]
    ratio, rows = {}, []
    for q in qs:
        t = trades[key(q)]['trades_mn']
        debits = charges[q] * 10 / rate
        ratio[q] = t / debits
        rows.append({'quarter': q, 'charges_cr': charges[q], 'cash_trades_mn': t, 'sessions': trades[key(q)]['sessions'],
                     'debits_mn': debits, 'trades_per_debit': ratio[q], 'revenue_per_trade_rs': charges[q] * 10 / t})
    for i, r in enumerate(rows):
        if i >= 2:
            avg = (ratio[qs[i - 1]] + ratio[qs[i - 2]]) / 2
            r['predicted_cr'] = r['cash_trades_mn'] / avg * rate / 10
            r['miss'] = r['predicted_cr'] / r['charges_cr'] - 1
            r['ratio_used'] = avg
        else:
            r['predicted_cr'] = r['miss'] = r['ratio_used'] = None
    return {'rows': rows, 'rs_per_debit': rate,
            'rule': 'predicted charges = quarter cash trades / average trades-per-debit of the last 2 reported quarters x Rs per debit '
                    '(src/engine/cdsl.py); miss = predicted / reported - 1',
            'spec_quoted': [{'quarter': 'Q1FY27', 'miss': 0.011}, {'quarter': 'Q2FY27', 'miss': 0.0}],
            'note': 'The spec (section 5, Tab 2) quotes +1.1% for Q1 FY27 and 0.0% for Q2 FY27 from AB\'s 24 Nov engine run; the '
                    'rows above are recomputed from the workbook trade sums and reported charges (Rs crore, whole crore in the '
                    'deck), so they can differ by rounding. [SOURCE NEEDED: the 24 Nov run\'s trade counts, if the last 0.1 '
                    'point must be reconciled.] Quarters before Q1 FY26 have no two prior quarters at the Rs 3.50 tariff; Q1 and '
                    'Q2 FY26 sit on the Oct-2024 tariff change and are shown for completeness only.',
            'cash_trades_source': cash['source_ref']}


# ---------------------------------------------------------------- IPO evidence
def ipo_counts_monthly():
    s = _load('cdsl_market_series.json')['series']

    def by(name):
        return {x['period_key']: x for x in s[name]}
    mb, mr, sc, sr = by('ipo_mainboard_count'), by('ipo_mainboard_raised_cr'), by('ipo_sme_count'), by('ipo_sme_raised_cr')
    rows = [{'month': k, 'mainboard_ipos': mb[k]['value'], 'mainboard_raised_cr': mr[k]['value'], 'sme_ipos': sc[k]['value'],
             'sme_raised_cr': sr[k]['value'], 'source_ref': mb[k]['source_ref']} for k in sorted(mb)]
    return {'rows': rows, 'note': 'SEBI Monthly Bulletin, A. IPOs (Main Board) and B. IPO (SME); sector split summed. SME is shown but '
                                  'excluded from the model (spec section 3.3).'}


def ipo_counts_annual(fx):
    cmp_ = {c['period']: c for c in _load('cdsl_market_series.json')['comparisons'] if c['series'] == 'ipo_annual_count'}
    rows = []
    for r in range(96, 110):
        fy = _cell(fx, '10_IPO_CA', 'A%d' % r)
        c = cmp_.get(fy)
        ok = bool(c and c['verdict'] == 'MATCH')
        rows.append({'fy': fy, 'mainboard_ipos': _cell(fx, '10_IPO_CA', 'B%d' % r),
                     'mainboard_raised_cr': _cell(fx, '10_IPO_CA', 'C%d' % r), 'sme_ipos': _cell(fx, '10_IPO_CA', 'D%d' % r),
                     'cell': '10_IPO_CA!B%d' % r, 'verified_against_sebi_bulletin': ok,
                     'check': ('SEBI Bulletin MATCH' + (' (%s)' % c['note'] if c['note'] else '')) if ok else
                              '[SOURCE NEEDED: SEBI Handbook of Statistics Table 1 is not downloadable; typed in the workbook]'})
    return {'rows': rows, 'cagr_reference': {'five_year_fy21_fy26': _cell(fx, '10_IPO_CA', 'C110'),
                                              'ten_year_fy16_fy26': _cell(fx, '10_IPO_CA', 'C111')},
            'note': 'FY14-FY23 are as typed in the workbook from the SEBI Handbook of Statistics 2025-26 Table 1 (listing-date '
                    'basis); FY24-FY26 and FY27 to date are verified against the SEBI Monthly Bulletin.'}


def ipo_tariff(fx):
    return {'rows': [
        {'item': 'Per application check (issuer / RTA)', 'rs': 2, 'unit': 'Rs per application', 'cell': '10_IPO_CA!A2'},
        {'item': 'Per record credited (allottee, corporate action)', 'rs': 10, 'unit': 'Rs per record (minimum Rs 1,000)',
         'cell': '10_IPO_CA!D17'},
        {'item': 'Per issue', 'rs': 20000, 'unit': 'Rs per issue', 'cell': '10_IPO_CA!A2'}],
        'workbook_text': {'A2': _cell(fx, '10_IPO_CA', 'A2'), 'D17': _cell(fx, '10_IPO_CA', 'D17'),
                          'A173': _cell(fx, '10_IPO_CA', 'A173')},
        'note': 'The tariff figures are those the workbook cites to CDSL\'s issuer / RTA charges page (url in A173). '
                '[SOURCE NEEDED: the page of the CDSL issuer / RTA tariff document; the cached copy of that page is not in '
                'data/raw.]'}


def ipo_appetite_misses(ic, fx):
    rows = [{'quarter': r['quarter'], 'actual': r['revenue_ex_demerger'], 'fitted': ic['intercept'] + ic['slope'] * r['ipos_x_accounts'],
             'main_board_ipos': r['main_board_ipos']} for r in ic['rows']]
    for r in rows:
        r['miss'] = r['actual'] - r['fitted']
        r['miss_pct'] = r['miss'] / r['fitted']
    return {'rows': rows, 'steyx': ic['steyx'],
            'workbook_note': _cell(fx, '10_IPO_CA', 'A70'),
            'retail_subscription': {SOURCE_NEEDED: 'source_needed',
                                    'note': '[SOURCE NEEDED: quarterly retail subscription of main-board IPOs. The workbook cites only '
                                            'one point (March 2026: 9 main-board IPOs, median 1.7 times, SEBI Bulletin April 2026 '
                                            'Table 3); the misses are therefore shown with that note and no subscription series.]'}}


# ---------------------------------------------------------------- CAS: annual-report revenue history, per account, cost ratios
def cas_ar_history(inputs):
    ev = C2.load_evidence()
    S, src = ev['series'], ev['src']
    ck = aic_m2.calibrate_k(inputs['m2_inputs'], 'monthly')
    avg = ck['avg']
    facts = {}
    for f in _load('cdsl_cost_evidence_facts.json')['facts']:
        facts.setdefault((f['metric'], 'FY' + f['period_key'][-2:]), f)
    rows = []
    for fy in HIST_FYS:
        e, v = S['ecas_inc'].get(fy), S['evoting_inc'].get(fy)
        ec, vc = S['ecas_cost'].get(fy), S['evoting_cost'].get(fy)
        a = avg.get(fy)
        rows.append({'fy': fy, 'ecas_income_cr': e, 'evoting_income_cr': v, 'ecas_cost_cr': ec, 'evoting_cost_cr': vc,
                     'avg_cdsl_accounts_lakh': a,
                     'ecas_income_per_account_rs': e * 100 / a if e is not None and a else None,
                     'evoting_income_per_account_rs': v * 100 / a if v is not None and a else None,
                     'ecas_cost_ratio': ec / e if ec is not None and e else None,
                     'evoting_cost_ratio': vc / v if vc is not None and v else None,
                     'ecas_income_src': src['ecas_inc'].get(fy), 'evoting_income_src': src['evoting_inc'].get(fy),
                     'ecas_cost_src': src['ecas_cost'].get(fy), 'evoting_cost_src': src['evoting_cost'].get(fy)})
    return {'rows': rows,
            'per_account_note': 'Rs per average CDSL BO account = income (Rs Cr) x 100 / average accounts (lakh); average = the model\'s '
                                'monthly basis (12 monthly intervals, aic_m2.calibrate_k).  [SOURCE NEEDED: CDSL BO accounts by month '
                                'before Mar-22 (the SEBI bulletin series starts Mar-22), so FY21 and FY22 have no average]',
            'ratio_note': 'Cost ratio = the AR\'s e-CAS (or e-voting) expense line / the AR\'s e-CAS (or e-voting) income line, '
                          'consolidated. [SOURCE NEEDED: e-voting expense for FY21 (no separate line in AR FY22 note 24 prior-year '
                          'column)]'}


# ---------------------------------------------------------------- Cost drivers
_LINE_LABELS = [
    ('emp', 'Employee benefits expense (consolidated)'), ('it', 'IT: computer / technology related expenses'),
    ('sebi', 'SEBI annual fees'), ('dp', 'Incentive scheme for DPs'), ('ipf', 'Contribution to Investor Protection Fund'),
    ('kyc', 'KYC / onboarding (Aadhaar, KRA, PoS, data entry)'), ('evoting_cost', 'e-voting expenses'),
    ('ecas_cost', 'e-CAS statement expenses'), ('sms', 'SMS alert expenses'),
    ('postage', 'Postage, telephone and communication'), ('esign_cost', 'e-sign project expenses'),
    ('csr', 'CSR expenses'), ('other_exp_total', 'Other expenses, total (note 24)'), ('dep', 'Depreciation and amortisation'),
    ('impairment', 'Impairment of financial instruments (bad debt)'), ('other_income', 'Other income (consolidated)'),
    ('pbt_pre_assoc', 'Profit before associate and tax (consolidated)'), ('sa_pbt', 'Profit before tax (standalone)'),
    ('headcount', 'Employees on the rolls at 31 March (standalone)')]


def costs_ar_evidence():
    """Every AR cost fact behind the v2 drivers, FY21-FY26, with its PDF page and csv row (cdsl_cost_evidence_facts.json)."""
    facts = _load('cdsl_cost_evidence_facts.json')['facts']
    lines = {k: {'label': lab, 'unit': None, 'by_fy': {}} for k, lab in _LINE_LABELS}
    for f in facts:
        if f['period_type'] != 'FY' or not f['metric'].startswith('cdsl_cost_'):
            continue
        m = f['metric'][len('cdsl_cost_'):]
        for name, pred in C2._SPECS:
            if pred(m):
                if name in lines:
                    fy = C2._fy(f['period_key'])
                    lines[name]['unit'] = f['unit']
                    lines[name]['by_fy'].setdefault(fy, []).append(
                        {'item': f['metric'].split('_line_')[-1].replace('_', ' ') if '_line_' in f['metric'] else m.replace('_', ' '),
                         'value': f['value'], 'page': f['page'], 'source_ref': f['source_ref'], 'csv_row': f.get('csv_row')})
                break
    out = []
    for k, lab in _LINE_LABELS:
        ln = lines[k]
        out.append({'line': k, 'label': lab, 'unit': ln['unit'],
                    'by_fy': {fy: {'value': sum(p['value'] for p in parts), 'parts': parts} for fy, parts in sorted(ln['by_fy'].items())}})
    # employee cost per head (standalone employee benefits / average of opening and closing headcount) and NRC increment
    sa = {C2._fy(f['period_key']): f for f in facts if f['metric'] == 'cdsl_cost_standalone_pl_employee_benefits_expense'}
    hc = {C2._fy(f['period_key']): f for f in facts if f['metric'].startswith('cdsl_cost_headcount_standalone')}
    nrc = {C2._fy(f['period_key']): f for f in facts if f['metric'].startswith('cdsl_cost_nrc_annual_increment')}
    per_head = []
    for i, fy in enumerate(HIST_FYS):
        if i < 2:                                    # the spec shows FY23-FY26
            continue
        p = HIST_FYS[i - 1]
        per_head.append({'fy': fy, 'standalone_employee_cost_cr': sa[fy]['value'], 'headcount_open': hc[p]['value'],
                         'headcount_close': hc[fy]['value'],
                         'cost_per_head_lakh': sa[fy]['value'] * 100 / ((hc[p]['value'] + hc[fy]['value']) / 2),
                         'employee_cost_page': sa[fy]['page'], 'headcount_pages': [hc[p]['page'], hc[fy]['page']],
                         'source_ref': sa[fy]['source_ref']})
    return {'lines': out, 'cost_per_head': per_head,
            'nrc_increment': [{'fy': fy, 'increment': f['value'], 'page': f['page'], 'source_ref': f['source_ref']}
                              for fy, f in sorted(nrc.items())],
            'per_head_note': 'cost per head = standalone employee benefits expense (Rs Cr x 100) / average of opening and closing '
                             'employees on the rolls (lakh per head)',
            'ipf_unexplained': '[SOURCE NEEDED: CDSL\'s FY25 / FY26 IPF working (FY25 +Rs 3.08 cr, FY26 +Rs 0.34 cr unexplained; spec section 3.5)]'}


def costs_history():
    ev = C2.load_evidence()
    pl = _load('cdsl_pl_history.json')['facts']
    metrics = {'cdsl_pl_employee_cr': 'employee', 'cdsl_pl_it_cr': 'it', 'cdsl_pl_sebi_ipf_cr': 'sebi_ipf',
               'cdsl_pl_other_admin_cr': 'other_admin', 'cdsl_pl_total_exp_cr': 'total_expenses', 'cdsl_pl_total_income_cr': 'total_income'}
    quarterly = {n: [] for n in metrics.values()}
    # A later deck can restate a quarter (FY23: SEBI / IPF split out of other admin); keep only the latest figure, the
    # fact no other fact supersedes, so each quarter is plotted once and on one basis.
    superseded = {f['supersedes'] for f in pl if isinstance(f.get('supersedes'), int)}
    for i, f in enumerate(pl):
        n = metrics.get(f['metric'])
        if n and f['period_type'] == 'Q' and i not in superseded:
            quarterly[n].append({'quarter': f['period_key'].replace(' FY 20', 'FY'), 'value': f['value'],
                                 'source_ref': f['source_ref']})
    order = lambda q: (int(q[-2:]), int(q[1]))
    for n in quarterly:
        quarterly[n].sort(key=lambda r: order(r['quarter']))
    S = ev['series']
    annual = {'employee': S['emp'], 'it': S['it'], 'other_expenses_note24': S['other_exp_total'], 'depreciation': S['dep']}
    comp = {fy: C2.annual_components(ev, fy) for fy in HIST_FYS[1:]}
    it_to_income = [{'fy': fy, 'it_cr': S['it'][fy], 'total_income_cr': ev['deck_fy']['total_income'][fy],
                     'it_share_of_income': S['it'][fy] / ev['deck_fy']['total_income'][fy]}
                    for fy in HIST_FYS if fy in ev['deck_fy']['total_income']]
    return {'annual_ar': {n: {fy: v for fy, v in sorted(d.items())} for n, d in annual.items()}, 'quarterly_deck': quarterly,
            'annual_components': {fy: {k: v for k, v in c.items()} for fy, c in comp.items()},
            'it_share_of_total_income': it_to_income,
            'note': 'Annual lines are the AR (Rs Cr, consolidated); quarterly lines are the investor-deck cost lines (whole crore, '
                    'consolidated) from cdsl_pl_history.json, each with its deck page in source_ref.'}


# ---------------------------------------------------------------- Consolidated P&L history: the years before the run
# The run's model lines start at FY25 / Q1 FY25. The P&L tab's growth columns (3- and 5-year CAGR) and the valuation's
# history need the years before: FY23-FY24 and Q1 FY23-Q4 FY24 from CDSL's filings (cdsl_pl_history.json), FY19-FY22
# totals from the StockScans connector (cdsl_pl_history_stockscans.json; AB, 6 Dec 2026). Keyed by the model's line ids.
PL_FILED = {'cdsl_pl_aic_cr': 'r23', 'cdsl_pl_txn_cr': 'r24', 'cdsl_pl_ipo_ca_cr': 'r25', 'cdsl_pl_online_cr': 'r26',
            'cdsl_pl_other_income_cr': 'r27', 'cdsl_pl_total_income_cr': 'r30', 'cdsl_pl_employee_cr': 'r36',
            'cdsl_pl_it_cr': 'r37', 'cdsl_pl_sebi_ipf_cr': 'r38', 'cdsl_pl_other_admin_cr': 'r39',
            'cdsl_pl_total_exp_cr': 'r40', 'cdsl_pl_pbt_cr': 'r45', 'cdsl_pl_tax_cr': 'r46', 'cdsl_pl_pat_cr': 'r47',
            'cdsl_pl_eps_rs': 'r50'}
PL_VENDOR = {'cdsl_ss_employee_cr': 'r36', 'cdsl_ss_pbt_cr': 'r45',
             'cdsl_ss_tax_cr': 'r46', 'cdsl_ss_pat_cr': 'r47', 'cdsl_ss_eps_rs': 'r50'}
PL_RUN_START_FY, PL_RUN_START_Q = 2025, (2025, 1)
_RANK = {'results_filing': 0, 'annual_report': 1, 'deck': 2}


def _fy_num(period_key):
    return int(period_key[-4:])


def _filed_facts():
    """{(metric, period_type, period_key): fact}: restated facts dropped (a later fact supersedes them); where a filing
    and a deck give the same figure, the filing."""
    facts = _load('cdsl_pl_history.json')['facts']
    superseded = {f['supersedes'] for f in facts if isinstance(f.get('supersedes'), int)}
    out = {}
    for i, f in enumerate(facts):
        if i in superseded:
            continue
        k = (f['metric'], f['period_type'], f['period_key'])
        if k not in out or _RANK.get(f['source_type'], 9) < _RANK.get(out[k]['source_type'], 9):
            out[k] = f
    return out


def _pl_cell(f, line):
    v, src, how = f['value'], f['source_ref'], f['source_type']
    if line == 'r50' and 'pre' in (f.get('note') or '') and 'bonus' in (f.get('note') or '') and 'restated' not in f.get('note', ''):
        v, how = v / 2, 'derived'
        src = 'reported EPS %.2f (before the 1:1 bonus, 10.45 cr shares) / 2 = %.2f on 20.9 cr shares | %s' % (f['value'], v, src)
    return {'v': v, 'src': src, 'type': how}


def pl_history():
    filed, vendor = _filed_facts(), _load('cdsl_pl_history_stockscans.json')
    annual, quarterly = {}, {}
    for (metric, pt, pk), f in filed.items():
        line = PL_FILED.get(metric)
        if not line:
            continue
        if pt == 'FY' and _fy_num(pk) < PL_RUN_START_FY:
            annual.setdefault(line, {})['FY%02d' % (_fy_num(pk) % 100)] = _pl_cell(f, line)
        elif pt == 'Q' and (_fy_num(pk), int(pk[1])) < PL_RUN_START_Q:
            quarterly.setdefault(line, {})['Q%s FY%02d' % (pk[1], _fy_num(pk) % 100)] = _pl_cell(f, line)
    pre_run = [f for f in vendor['facts'] if _fy_num(f['period_key']) < PL_RUN_START_FY]
    for f in pre_run:
        line, fy = PL_VENDOR.get(f['metric']), 'FY%02d' % (_fy_num(f['period_key']) % 100)
        if line and fy not in annual.get(line, {}):          # filings win where both exist
            annual.setdefault(line, {})[fy] = {'v': f['value'], 'src': f['source_ref'], 'type': 'data_vendor'}
    # AIC (r23) before FY23, from the annual reports' revenue note (AB, 8 Dec 2026: the AIC line of the holder chart);
    # years without a report on file stay out (SOURCE NEEDED in the extract)
    for fy, f in _load('cdsl_aic_history_ar.json')['facts'].items():
        if f['v'] is not None and fy not in annual.get('r23', {}):
            annual.setdefault('r23', {})[fy] = {'v': f['v'], 'src': f['src'], 'type': f['type']}
    # Total income for the vendor years: revenue from operations + other income (the vendor gives no total line;
    # FY23-FY26 the sum is within 0.4% of the filed total income)
    ss = {(f['metric'], f['period_key']): f for f in pre_run}
    for fy_key in sorted({f['period_key'] for f in pre_run}):
        fy = 'FY%02d' % (_fy_num(fy_key) % 100)
        if fy in annual.get('r30', {}):
            continue
        rev, oth = ss[('cdsl_ss_revenue_ops_cr', fy_key)]['value'], ss[('cdsl_ss_other_income_cr', fy_key)]['value']
        annual.setdefault('r30', {})[fy] = {'v': rev + oth, 'type': 'data_vendor',
                                            'src': 'revenue from operations %s + other income %s | %s' % (rev, oth, vendor['source'])}
    # Operating revenue (r31) where all four filed revenue lines exist
    parts = ('r23', 'r24', 'r25', 'r26')
    for rows in (annual, quarterly):
        for p in set.intersection(*[set(rows.get(r, {})) for r in parts]):
            rows.setdefault('r31', {})[p] = {'v': sum(rows[r][p]['v'] for r in parts), 'type': 'derived',
                                             'src': 'AIC + transaction + IPO / CA + online data, as filed (rows above)'}
    # r27 is the model's residual: total income less the four revenue lines (it holds investment income AND the operating
    # income outside the four lines: CAS, e-voting, KYC, ...). The annual report's "Other income" is investment income
    # only, a narrower line, so the filed annual r27 is rebuilt on the model's basis; years without the split get none.
    # (The quarterly r27 comes from the decks, which already use the model's basis.)
    annual.pop('r27', None)
    for p in set(annual.get('r30', {})) & set(annual.get('r31', {})):
        annual.setdefault('r27', {})[p] = {
            'v': annual['r30'][p]['v'] - annual['r31'][p]['v'], 'type': 'derived',
            'src': 'total income %.2f less operating revenue %.2f (the model\'s basis for this line) | %s'
                   % (annual['r30'][p]['v'], annual['r31'][p]['v'], annual['r30'][p]['src'])}
    srt = lambda d: {k: d[k] for k in sorted(d, key=lambda p: (int(p[-2:]), int(p[1]) if p.startswith('Q') else 0))}
    return {'annual': {l: srt(d) for l, d in sorted(annual.items())}, 'quarterly': {l: srt(d) for l, d in sorted(quarterly.items())},
            'run_starts': {'annual': 'FY25', 'quarterly': 'Q1 FY25'},
            'note': 'Actuals before the run, by model line. FY23-FY24 and Q1 FY23-Q4 FY24: CDSL filings (annual reports, Reg 33 '
                    'results, investor decks; page in each source). FY19-FY22: StockScans connector, consolidated (AB, 6 Dec '
                    '2026); no line split for those years, only totals, except AIC FY20-FY22 from the annual reports. Other income (r27) is on the model\'s basis: total '
                    'income less the four revenue lines. EPS before the 1:1 bonus (Aug 2024) is halved, '
                    'marked derived.'}


_MAP_TEXT = [
    {'deck_line': 'Employee', 'ar_lines': 'Employee benefits expense', 'basis': 'equal'},
    {'deck_line': 'IT', 'ar_lines': 'Computer / technology related expenses', 'basis': 'equal'},
    {'deck_line': 'SEBI / IPF', 'ar_lines': 'Annual SEBI fees + contribution to IPF + incentive scheme for DPs',
     'basis': 'includes the DP incentive from FY23 (spec section 9 correction): AR sums equal the deck for FY23-FY26'},
    {'deck_line': 'Other admin', 'ar_lines': 'Other expenses less the three lines above + depreciation + impairment + finance cost '
                                              '- share of associate profit', 'basis': 'verified to within Rs 1 Cr for FY25 and FY26'}]


def costs_deck_ar_map():
    ev = C2.load_evidence()
    names = {36: ('Employee', 'employee'), 37: ('IT', 'it'), 38: ('SEBI / IPF', 'sebi_ipf'), 39: ('Other admin', 'other_admin')}
    rows, growth = [], []
    for fy in ('FY23', 'FY24', 'FY25', 'FY26'):
        c = C2.annual_components(ev, fy)
        d = C2.deck_rows_from_components(c)
        for k, (name, n) in names.items():
            deck = ev['deck_fy'][n][fy]
            row = {'fy': fy, 'deck_line': name, 'deck_cr': deck, 'deck_src': ev['deck_src'].get('%s|%s' % (n, fy))}
            if k == 39:    # the AR lines the facts itemise; the remainder (finance cost, associate share, rounding) is not itemised
                named = sum(c[x] for x in ('fixed', 'kyc', 'evoting_cost', 'ecas_cost', 'sms', 'esign', 'csr', 'depreciation',
                                           'impairment'))
                row.update(ar_mapped_cr=named, diff_cr=deck - named, itemised=False)
            else:
                row.update(ar_mapped_cr=d[k], diff_cr=d[k] - deck, itemised=True)
            rows.append(row)
    sl = {fy: ev['series']['sebi'][fy] + ev['series']['ipf'][fy] for fy in HIST_FYS}
    with_dp = lambda y: sl[y] + ev['series']['dp'][y]
    for fy in ('FY24', 'FY25', 'FY26'):
        p = HIST_FYS[HIST_FYS.index(fy) - 1]
        growth.append({'fy': fy, 'deck_sebi_ipf_yoy': ev['deck_fy']['sebi_ipf'][fy] / ev['deck_fy']['sebi_ipf'][p] - 1
                       if p in ev['deck_fy']['sebi_ipf'] else None,
                       'ar_sebi_ipf_dp_yoy': with_dp(fy) / with_dp(p) - 1, 'ar_sebi_ipf_ex_dp_yoy': sl[fy] / sl[p] - 1})
    return {'mapping': _MAP_TEXT, 'rows': rows, 'sebi_ipf_growth': growth,
            'other_admin_note': 'Other admin: ar_mapped_cr is the sum of the AR lines the facts itemise (fixed, KYC, e-voting, e-CAS, SMS '
                                '+ postage, e-sign, CSR, depreciation, impairment); diff_cr is the remainder to the deck, i.e. finance '
                                'cost less the share of associate profit plus rounding. [SOURCE NEEDED: AR finance-cost and '
                                'share-of-associate lines per FY to itemise the remainder; the spec\'s "within Rs 1 cr" check '
                                'needs them]',
            'reclassification_note': 'The DP incentive is inside the deck\'s SEBI / IPF line from FY23 (AR sums match the deck for '
                                     'FY23-FY26, spec section 9). The like-for-like growth FY24 to FY25 is the deck_sebi_ipf_yoy '
                                     'column; ar_sebi_ipf_ex_dp_yoy is the same two lines without the DP incentive.'}


def costs_commentary():
    d = _load('cdsl_cost_commentary.json')
    ev = C2.load_evidence()
    S = ev['series']
    claim = [{'fy': fy, 'it_cr': S['it'][fy], 'total_income_cr': ev['deck_fy']['total_income'][fy],
              'it_share': S['it'][fy] / ev['deck_fy']['total_income'][fy]} for fy in ('FY24', 'FY25', 'FY26')]
    return {'items': d['items'], 'documents': d['documents'], 'method': d['method'],
            'claim_vs_data': {'claim': 'FY25-Q4 call (p.5): technology cost kept at a steady percentage of revenue',
                              'claim_source': [i['source_ref'] for i in d['items'] if i['kind'] == 'claim_steady_pct'][0],
                              'data': claim,
                              'note': 'IT cost (AR note 24, consolidated) / total income (AR P&L history), FY24 to FY26'}}


# ---------------------------------------------------------------- the lot
def extra_panels(inputs, model, fx):
    """[(panel, chart_key, payload, refs)] in the order they are published."""
    ic = ipo_ca.calibration(inputs, model['levers']['share'], model['levers']['ipo_fee_per_record'])
    cash_ref = 'data/extracted/cdsl_cash_trades_quarterly.json (sheet \'backtesting cash\' of AB\'s 9 Nov 2026 workbook)'
    ms = 'data/extracted/cdsl_market_series.json'
    cef = 'data/extracted/cdsl_cost_evidence_facts.json (AR FY21-FY26, page in every fact)'
    plh = 'data/extracted/cdsl_pl_history.json (investor deck pages in every fact)'
    return [
        ('aic', 'm1_up_down', m1_up_down(fx), ('8a_Mkt_Data rows 8-50 (M, O) from shareholder_db_master.xlsx', '8b_Mkt_Results rows 27-28 (cached check)')),
        ('aic', 'm1_index_choice', m1_index_choice(fx), ('8a_Mkt_Data rows 32-50 (L, S, T, O, U) from shareholder_db_master.xlsx and niftyindices.com closes', '8c_Mkt_FY B19:B20 (cached)')),
        ('aic', 'm1_organic_vs_new', m1_organic_vs_new(fx), ('8a_Mkt_Data rows 8-50 (G:N) from shareholder_db_master.xlsx, cleaned (3a_Spikes, 3b_Fills)', '8b_Mkt_Results C40:C41')),
        ('aic', 'm1_implied_folios_monthly', m1_implied_folios_monthly(inputs), ('1_Inputs C6:C9 (billed folios)', '7_FY28_Estimate B5:B8', ms + ' (cdsl_bo_lakh)')),
        ('aic', 'm2_bo_monthly', m2_bo_monthly(inputs), (ms + ' (cdsl_bo_lakh, SEBI bulletin and cdslindia.com)',)),
        ('aic', 'm2_active_accounts', m2_active_accounts(), ('docs/CDSL_DASHBOARD_SPEC.md section 5 Tab 1 (build plan section 3c)',)),
        ('txn', 'txn_backtest', txn_backtest(inputs), (cash_ref, '9_PL_Model row 24 (reported charges)', 'src/engine/cdsl.py (trailing 2-quarter ratio)')),
        ('ipo', 'ipo_counts_monthly', ipo_counts_monthly(), (ms + ' (ipo_mainboard_count, ipo_sme_count; SEBI Monthly Bulletin)',)),
        ('ipo', 'ipo_counts_annual', ipo_counts_annual(fx), ('10_IPO_CA rows 94-111', ms + ' (comparisons: ipo_annual_count)')),
        ('ipo', 'ipo_tariff', ipo_tariff(fx), ('10_IPO_CA!A2, D17, A173',)),
        ('ipo', 'ipo_appetite_misses', ipo_appetite_misses(ic, fx), ('10_IPO_CA rows 48-61 and A70',)),
        ('cas', 'cas_ar_history', cas_ar_history(inputs), (cef + ': consolidated revenue note 19, other-expense note 24', ms + ' (cdsl_bo_lakh, monthly average)')),
        ('costs', 'costs_ar_evidence', costs_ar_evidence(), (cef,)),
        ('costs', 'costs_history', costs_history(), (cef, plh)),
        ('costs', 'costs_deck_ar_map', costs_deck_ar_map(), (cef, plh, 'docs/CDSL_DASHBOARD_SPEC.md section 3.5 and section 9')),
        ('pl', 'pl_history', pl_history(), (plh.replace('investor deck pages', 'filing or deck page'),
                                            'data/extracted/cdsl_pl_history_stockscans.json (StockScans connector, FY19-FY22)')),
        ('costs', 'costs_commentary', costs_commentary(),('data/extracted/cdsl_cost_commentary.json (concall PDF pages, read 5 Dec 2026)', cef, plh)),
    ]
