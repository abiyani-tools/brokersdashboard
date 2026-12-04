"""Costs, driver model v2 (the switch `costs_mode='v2'`, named `costs_v2`; the PUBLISHED mode since AB approved it, 4 Dec 2026;
the engine default stays OFF = workbook parity, the publisher turns it on via PUBLISHED_SWITCHES).

Replaces 9_PL_Model rows 36-39 for the ESTIMATE quarters only (actual quarters stay the typed deck figures).
Every input is an AR figure from data/extracted/cdsl_cost_evidence_facts.json (consolidated, Rs crore, with the PDF page),
a deck figure from data/extracted/cdsl_pl_history.json, a workbook cell (via `inputs`), or a named assumption (AB's
decisions D1-D4 or a Tusk default of spec section 3.5).  Nothing here is estimated without a name.

Components of an estimate quarter q (all Rs crore)
  employee   = employee[q-4] x (1 + g)     g = YoY of the last two REPORTED quarters combined, constant, no taper (D1)
  it         = workbook mode (same quarter last year x (1 + lever), 5-point taper)
  sebi_fee   = 2.0% x AIC[q]               dp_incentive = 5.2% x AIC[q]
  ipf        = r x (PBT_after_IPF - investment income); closed form IPF = r x Y / (1 + r), Y = PBT_before_IPF - inv. income (D3)
  fixed      = FY fixed base x (1 + lever)^n, phased by the deck "other admin" quarterly pattern of FY26 (D2)
  kyc        = 17.5% x online data income (row 26, deck basis; AB 4 Dec 2026, was 21% = AR online line basis)
                evoting_cost = 22% x e-voting income    ecas_cost = 16% x e-CAS income
  sms        = Rs 0.68 per average BO account a year / 4 (average of the quarter's opening and closing accounts)
  esign      = Rs 14.5 cr a year / 4       csr = 2% x average PBT of the 3 preceding FYs / 4 (s.135)
  impairment = 1.5% x operating revenue (row 31)
  depreciation = dep[t-1] + delta x ((capex[t-1] - dep[t-1]) + (capex[t] - capex[t-1]) / 2)   (D4, net-block form, see below)
  residual   = FY26 (AR other admin less the components above, i.e. finance cost etc.) / 4; associate share = 0
Mapping to the deck's four rows (as the deck): 36 employee; 37 IT; 38 SEBI fee + IPF + DP incentive (the deck includes the
DP incentive from FY23, checked); 39 everything else (fixed, KYC, e-voting, e-CAS, SMS, e-sign, CSR, depreciation, impairment,
residual) less share of associate profit.

Depreciation rule.  The evidence file carries no net block.  If dep = delta x (opening net block + half the year's capex),
and the net block rolls as NB[t+1] = NB[t] + capex[t] - dep[t], the unknown level drops out of the year-on-year change:
    dep[t] - dep[t-1] = delta x ((capex[t-1] - dep[t-1]) + (capex[t] - capex[t-1]) / 2).
delta is fitted on FY24-FY26 consolidated data with the FY23 office premises (Rs 172.98 cr, AR FY23 p.187/249) taken out of
capex; FY23 itself is not fitted because the building sits in its own capex.  Steady state: dep -> capex.

Treasury under v2: end = start + PAT + depreciation - cash capex - dividend (workbook mode keeps -54.79 a year, net).
"""
from __future__ import annotations

import json
import os

from .periods import QUARTERS, N_ACTUAL, fy_of, quarters_of_fy

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')
FACTS = os.path.join(ROOT, 'data', 'extracted', 'cdsl_cost_evidence_facts.json')
PLHIST = os.path.join(ROOT, 'data', 'extracted', 'cdsl_pl_history.json')

HIST_FYS = ['FY21', 'FY22', 'FY23', 'FY24', 'FY25', 'FY26']

# Cash capex = purchase of PPE (incl. capital WIP / advances) + intangibles (incl. under development), Rs lakh as printed
# in the cash-flow statements (out/checks/cdsl_cost_evidence_audit.md section 1c; the audit re-read every page).
CAPEX_LAKH = {
    'standalone': {'FY21': (834.16, 765.24), 'FY22': (1242.51, 1065.51), 'FY23': (18599.32, 693.60),
                   'FY24': (4756.39, 1796.17), 'FY25': (4995.07, 2460.91), 'FY26': (7775.40, 1356.97)},
    'consolidated': {'FY21': (919.11, 888.74), 'FY22': (1384.54, 1139.36), 'FY23': (19431.45, 1127.47),
                     'FY24': (5384.59, 1960.95), 'FY25': (12440.64, 3134.69), 'FY26': (9969.85, 2100.07)}}
CAPEX_PAGES = {
    'standalone': {'FY21': 'AR FY21 p.111', 'FY22': 'AR FY22 p.126', 'FY23': 'AR FY23 p.173', 'FY24': 'AR FY24 p.190',
                   'FY25': 'AR FY25 p.190, AR FY26 p.228 PY', 'FY26': 'AR FY26 p.228'},
    'consolidated': {'FY21': 'AR FY21 p.165', 'FY22': 'AR FY22 p.194', 'FY23': 'AR FY24 p.243 PY col (restated)',
                     'FY24': 'AR FY24 p.243', 'FY25': 'AR FY25 p.251', 'FY26': 'AR FY26 p.291'}}
OFFICE_PREMISES_FY23_LAKH = 17297.82      # AR FY23 p.187 (standalone) / p.249 (consolidated): one-off building
BUILDING_FY = 'FY23'


def capex_cr(basis='consolidated', ex_building=False):
    out = {fy: (a + b) / 100.0 for fy, (a, b) in CAPEX_LAKH[basis].items()}
    if ex_building:
        out[BUILDING_FY] -= OFFICE_PREMISES_FY23_LAKH / 100.0
    return out


# ------------------------------------------------------------------------------------------------ evidence
def _fy(period_key):
    return 'FY' + period_key[-2:]


_SPECS = [   # (series, predicate on the metric after the 'cdsl_cost_' prefix, consolidated)
    ('sebi', lambda m: m.endswith('annual_sebi_fees')),
    ('ipf', lambda m: m.startswith('other_expense_line_contribution_to_investor_protection_fund')),
    ('dp', lambda m: m.startswith('other_expense_line_incentive_scheme_for_dp')),
    ('it', lambda m: m.endswith('computer_technology_related_expenses')),
    ('kyc', lambda m: m.startswith('other_expense_line_') and any(s in m for s in (
        'aadhar', 'authentication_kyc', 'inter_kra', 'point_of_service', 'data_entry'))),
    ('evoting_cost', lambda m: m.startswith('other_expense_line_evoting_expenses')),
    ('ecas_cost', lambda m: m.startswith('other_expense_line_e_cas_') and 'expenses' in m),
    ('sms', lambda m: m.endswith('sms_alert_expenses')),
    ('postage', lambda m: m.endswith('postage_telephone_and_communication_charges')),
    ('esign_cost', lambda m: m.endswith('e_sign_project_expenses')),
    ('csr', lambda m: m.startswith('other_expense_line_corporate_social_responsibility')),
    ('other_exp_total', lambda m: m == 'other_expense_line_total'),
    ('dep', lambda m: m == 'consol_pl_depreciation'),
    ('impairment', lambda m: m == 'consol_pl_impairment'),
    ('emp', lambda m: m == 'consol_pl_employee_benefits_expense'),
    ('other_income', lambda m: m == 'consol_pl_other_income'),
    ('pbt_pre_assoc', lambda m: m in ('consol_pl_profit_before_associate_and_tax', 'consol_pl_profit_before_tax')),
    ('assoc_fact', lambda m: m == 'consol_pl_share_of_associate'),
    ('aic_ar', lambda m: m == 'consol_revenue_line_annual_issuer_charges'),
    ('online_ar', lambda m: m == 'consol_revenue_line_on_line_data_charges'),
    ('ecas_inc', lambda m: m == 'consol_revenue_line_e_cas_statement_charges'),
    ('evoting_inc', lambda m: m == 'consol_revenue_line_e_voting_charges'),
    ('esign_inc', lambda m: m == 'consol_revenue_line_e_sign_charges'),
    ('sa_pbt', lambda m: m == 'standalone_pl_profit_before_tax'),
    ('sa_other_income', lambda m: m == 'standalone_pl_other_income'),
    ('headcount', lambda m: m.startswith('headcount_standalone')),
]
_DECK = {'employee': 'cdsl_pl_employee_cr', 'it': 'cdsl_pl_it_cr', 'sebi_ipf': 'cdsl_pl_sebi_ipf_cr',
         'other_admin': 'cdsl_pl_other_admin_cr', 'pbt': 'cdsl_pl_pbt_cr', 'total_income': 'cdsl_pl_total_income_cr'}


def load_evidence(facts_path=FACTS, plhist_path=PLHIST):
    """Plain dict: series[name][FY] (AR, Rs crore), src[name][FY] (source_ref + csv rows), deck_q[name][qkey] (deck, whole
    crore), deck_fy[name][FY] (annual from the AR via the P&L history file)."""
    with open(facts_path) as fh:
        facts = json.load(fh)['facts']
    series, src = {n: {} for n, _ in _SPECS}, {n: {} for n, _ in _SPECS}
    for f in facts:
        if f['period_type'] != 'FY' or not f['metric'].startswith('cdsl_cost_'):
            continue
        m, fy = f['metric'][len('cdsl_cost_'):], _fy(f['period_key'])
        for name, pred in _SPECS:
            if pred(m):
                series[name][fy] = series[name].get(fy, 0.0) + f['value']
                tag = '%s [csv row %s]' % (f['source_ref'], f.get('csv_row'))
                src[name][fy] = (src[name][fy] + ' + ' + tag) if fy in src[name] else tag
                break
    with open(plhist_path) as fh:
        pl = json.load(fh)['facts']
    deck_q = {n: {} for n in _DECK}
    deck_fy = {n: {} for n in _DECK}
    deck_src = {}
    inv = {v: k for k, v in _DECK.items()}
    for f in pl:
        if f['metric'] not in inv:
            continue
        n = inv[f['metric']]
        if f['period_type'] == 'Q':
            q = f['period_key'].replace(' FY 20', 'FY')          # 'Q3 FY 2026' -> 'Q3FY26'
            deck_q[n][q] = f['value']
        else:
            deck_fy[n][_fy(f['period_key'])] = f['value']
            deck_src['%s|%s' % (n, _fy(f['period_key']))] = f['source_ref'][:160]
    return {'series': series, 'src': src, 'deck_q': deck_q, 'deck_fy': deck_fy, 'deck_src': deck_src}


def _s(ev, name, fy):
    return ev['series'][name][fy]


def associate_share(ev, fy):
    """Share of associate profit (+ profit / - loss) = PBT after associate (P&L history) - PBT before associate (AR)."""
    if fy in ev['series']['assoc_fact']:
        return ev['series']['assoc_fact'][fy]
    return ev['deck_fy']['pbt'][fy] - _s(ev, 'pbt_pre_assoc', fy)


def annual_components(ev, fy):
    """AR split of consolidated costs for one FY (FY22..FY26), Rs crore; fixed and residual are derived, and shown."""
    g = lambda n: _s(ev, n, fy)
    sms = g('sms') + g('postage')
    named = g('kyc') + g('evoting_cost') + g('ecas_cost') + sms + g('esign_cost') + g('csr')
    fixed = g('other_exp_total') - g('sebi') - g('ipf') - g('dp') - g('it') - named
    out = {'employee': g('emp'), 'it': g('it'), 'sebi_fee': g('sebi'), 'ipf': g('ipf'), 'dp_incentive': g('dp'),
           'fixed': fixed, 'kyc': g('kyc'), 'evoting_cost': g('evoting_cost'), 'ecas_cost': g('ecas_cost'), 'sms': sms,
           'esign': g('esign_cost'), 'csr': g('csr'), 'depreciation': g('dep'), 'impairment': g('impairment')}
    if fy in ev['deck_fy']['other_admin']:       # AR total expenses less employee, IT, SEBI/IPF/DP (P&L history, annual)
        out['residual'] = ev['deck_fy']['other_admin'][fy] - (fixed + g('kyc') + g('evoting_cost') + g('ecas_cost') + sms
                                                               + g('esign_cost') + g('csr') + g('dep') + g('impairment'))
    if fy in ev['series']['assoc_fact'] or fy in ev['deck_fy']['pbt']:
        out['associate'] = associate_share(ev, fy)
    return out


def deck_rows_from_components(c):
    """The four deck rows from AR components: other admin ex-associate (the AR's) and incl. associate (the deck's)."""
    other = (c['fixed'] + c['kyc'] + c['evoting_cost'] + c['ecas_cost'] + c['sms'] + c['esign'] + c['csr']
             + c['depreciation'] + c['impairment'] + c.get('residual', 0.0))
    return {36: c['employee'], 37: c['it'], 38: c['sebi_fee'] + c['ipf'] + c['dp_incentive'],
            39: other - c.get('associate', 0.0)}


# ------------------------------------------------------------------------------------------------ D3 / D4 / CSR / dep tables
def ipf_table(ev):
    """Consolidated IPF / (PBT before associate - other income), FY21-FY26, plus the standalone check (5% statutory)."""
    rows = []
    for fy in HIST_FYS:
        ipf, pbt, oi = _s(ev, 'ipf', fy), _s(ev, 'pbt_pre_assoc', fy), _s(ev, 'other_income', fy)
        row = {'fy': fy, 'ipf': ipf, 'pbt': pbt, 'other_income': oi, 'ratio': ipf / (pbt - oi)}
        if fy in ev['series']['sa_pbt']:
            row['standalone_ratio'] = ipf / (_s(ev, 'sa_pbt', fy) - _s(ev, 'sa_other_income', fy))
        rows.append(row)
    return rows


def ipf_closed_form(pbt_before_ipf, other_income, r):
    """IPF solving IPF = r x (PBT_before_IPF - IPF - other_income): IPF = r x Y / (1 + r)."""
    return r * (pbt_before_ipf - other_income) / (1.0 + r)


def dep_fit(ev):
    """Implied delta per year (FY24..FY26) of the net-block difference rule, and the one-step backcast of dep."""
    cap = capex_cr('consolidated', ex_building=True)
    dep = {fy: _s(ev, 'dep', fy) for fy in HIST_FYS}
    rows = []
    for i in range(3, 6):
        t, p = HIST_FYS[i], HIST_FYS[i - 1]
        bracket = (cap[p] - dep[p]) + (cap[t] - cap[p]) / 2.0
        rows.append({'fy': t, 'dep': dep[t], 'dep_prev': dep[p], 'capex_prev_ex_bldg': cap[p], 'capex_ex_bldg': cap[t],
                     'bracket': bracket, 'delta': (dep[t] - dep[p]) / bracket})
    d = sum(r['delta'] for r in rows) / len(rows)
    for r in rows:
        r['dep_pred'] = r['dep_prev'] + d * r['bracket']
        r['diff'] = r['dep_pred'] - r['dep']
    return {'rows': rows, 'delta': d}


def csr_basis_table(ev):
    """Candidate net-profit bases for 2% x average of the 3 preceding FYs vs CSR required (FY25, FY26) and spent (FY24-FY26)."""
    required = {'FY25': 8.6042, 'FY26': 10.2614}      # AR FY26 p.324 note 25(b): 860.42 / 1,026.14 lakh (audit md)
    bases = {'consolidated PBT before associate': lambda fy: _s(ev, 'pbt_pre_assoc', fy),
             'consolidated PAT (P&L history)': None,
             'standalone PBT': lambda fy: _s(ev, 'sa_pbt', fy)}
    out = []
    for name, fn in bases.items():
        if fn is None:
            continue
        for fy, req in (('FY24', None), ('FY25', required['FY25']), ('FY26', required['FY26'])):
            i = HIST_FYS.index(fy)
            if i < 3:
                continue
            prev = HIST_FYS[i - 3:i]
            if any(p not in ev['series']['pbt_pre_assoc'] for p in prev):
                continue
            avg = sum(fn(p) for p in prev) / 3.0
            out.append({'basis': name, 'fy': fy, 'preceding': prev, 'avg': avg, 'csr_2pct': 0.02 * avg,
                        'spent': _s(ev, 'csr', fy), 'required': req})
    return out


# ------------------------------------------------------------------------------------------------ levers
def employee_growth(rows36, n_actual=N_ACTUAL):
    """D1: YoY growth of the last two reported quarters combined (the same quarters a year earlier as base)."""
    last2 = QUARTERS[n_actual - 2:n_actual]
    base = QUARTERS[n_actual - 6:n_actual - 4]
    return sum(rows36[q] for q in last2) / sum(rows36[q] for q in base) - 1.0, last2, base


# kyc_pct_online 0.175: AB 4 Dec 2026. KYC components FY26 (Rs 31.4366 cr, AR) / row-26 online data income FY26 (Rs 180 cr, deck basis)
# = 0.174648 -> 17.5%. The earlier 21% was KYC / the AR 'on line data charges' line (Rs 149.5 cr), a smaller base than row 26.
DEFAULTS = {'sebi_pct_aic': 0.02, 'dp_pct_aic': 0.052, 'ipf_ratio': 0.046, 'kyc_pct_online': 0.175,
            'evoting_cost_pct': 0.22, 'ecas_cost_pct': 0.16, 'sms_rs_per_account': 0.68, 'esign_cr_year': 14.5,
            'csr_pct': 0.02, 'impairment_pct_oprev': 0.015, 'capex_cr_year': 120.0, 'associate_profit_year': 0.0}


def levers(L, ev, actual_rows, overrides=None):
    """v2 levers. L = workbook levers (for the IT and admin growth), actual_rows = typed actual rows (36 used)."""
    ov = dict(overrides or {})
    V = dict(DEFAULTS)
    g, last2, base = employee_growth(actual_rows[36])
    V['g_employee'] = g
    V['g_employee_basis'] = {'last_two_quarters': last2, 'same_quarters_year_before': base}
    V['it_growth'] = dict(L['it_growth'])
    V['admin_growth'] = dict(L['admin_growth'])
    fc = annual_components(ev, 'FY26')
    V['fixed_fy26'] = fc['fixed']
    V['residual_year'] = fc['residual']
    V['dep_fy26'] = fc['depreciation']
    V['capex_fy26'] = capex_cr('consolidated')['FY26']
    V['dep_delta'] = dep_fit(ev)['delta']
    oa = [ev['deck_q']['other_admin']['Q%dFY26' % i] for i in (1, 2, 3, 4)]
    V['fixed_phasing_by_quarter_no'] = {str(i + 1): oa[i] / sum(oa) for i in range(4)}
    V['pbt_hist'] = {fy: _s(ev, 'pbt_pre_assoc', fy) for fy in HIST_FYS}
    for k, v in ov.items():
        if k not in V:
            raise KeyError('unknown costs_v2 lever: v2_' + k)
        V[k] = v
    return V


# ------------------------------------------------------------------------------------------------ estimate quarters
COMPONENTS = ('employee', 'it', 'sebi_fee', 'ipf', 'dp_incentive', 'fixed', 'kyc', 'evoting_cost', 'ecas_cost', 'sms',
              'esign', 'csr', 'depreciation', 'impairment', 'residual', 'associate')
LABELS = {'employee': 'Employee cost', 'it': 'IT cost', 'sebi_fee': 'SEBI annual fee', 'ipf': 'IPF contribution',
          'dp_incentive': 'DP incentive', 'fixed': 'Fixed / other admin', 'kyc': 'KYC / onboarding',
          'evoting_cost': 'e-voting cost', 'ecas_cost': 'e-CAS cost', 'sms': 'SMS and communication',
          'esign': 'e-sign cost', 'csr': 'CSR', 'depreciation': 'Depreciation', 'impairment': 'Bad-debt impairment',
          'residual': 'Finance cost and other (unallocated)', 'associate': 'Share of associate profit',
          'capex': 'Cash capex', 'treasury_start': 'Treasury, start of quarter'}


def new_state(V):
    return {'dep_prev': V['dep_fy26'], 'cap_prev': V['capex_fy26'], 'dep_fy': {}, 'csr_fy': {}, 'fixed_fy': {}}


def fy_params(V, S, fy, pbt_by_fy):
    """Annual depreciation, CSR and fixed base of `fy`, computed once, in FY order (FY27, FY28, ...)."""
    if fy in S['dep_fy']:
        return
    c = V['capex_cr_year']
    d = S['dep_prev'] + V['dep_delta'] * ((S['cap_prev'] - S['dep_prev']) + (c - S['cap_prev']) / 2.0)
    S['dep_fy'][fy] = d
    S['dep_prev'], S['cap_prev'] = d, c
    y = int(fy[2:])
    prev = ['FY%d' % (y - 3 + i) for i in range(3)]
    S['csr_fy'][fy] = V['csr_pct'] * sum(pbt_by_fy[p] for p in prev) / 3.0
    blk = 'H2FY27' if fy == 'FY27' else fy
    pf = 'FY%d' % (y - 1)
    S['fixed_fy'][fy] = (S['fixed_fy'].get(pf, V['fixed_fy26'])) * (1.0 + V['admin_growth'][blk])


def quarter_costs(V, S, q, rows, cas, L, cost_rows_wb):
    """Components and the four rows for estimate quarter q. `rows` holds revenue rows, investment income (28), other income
    (27), total income (30) and the costs of earlier quarters; `cas` = {26: e-CAS income, 27: e-voting income};
    cost_rows_wb = costs_workbook.cost_rows output (IT = row 37)."""
    fy = fy_of(q)
    i = QUARTERS.index(q)
    base = QUARTERS[i - 4]
    qno = q[1]
    c = {}
    c['employee'] = rows[36][base] * (1.0 + V['g_employee'])
    c['it'] = cost_rows_wb[37]
    aic = rows[23][q]
    c['sebi_fee'] = V['sebi_pct_aic'] * aic
    c['dp_incentive'] = V['dp_pct_aic'] * aic
    c['fixed'] = S['fixed_fy'][fy] * V['fixed_phasing_by_quarter_no'][qno]
    c['kyc'] = V['kyc_pct_online'] * rows[26][q]
    c['evoting_cost'] = V['evoting_cost_pct'] * cas[27][q]
    c['ecas_cost'] = V['ecas_cost_pct'] * cas[26][q]
    acc = (rows[62][QUARTERS[i - 1]] + rows[62][q]) / 2.0           # lakh
    c['sms'] = V['sms_rs_per_account'] * (acc / 100.0) / 4.0        # Rs x crore accounts = Rs crore a year
    c['esign'] = V['esign_cr_year'] / 4.0
    c['csr'] = S['csr_fy'][fy] / 4.0
    c['depreciation'] = S['dep_fy'][fy] / 4.0
    c['impairment'] = V['impairment_pct_oprev'] * rows[31][q]
    c['residual'] = V['residual_year'] / 4.0
    c['associate'] = V['associate_profit_year'] / 4.0
    # IPF: closed form on the quarter's PBT before the IPF (no iteration)
    non_ipf = sum(c[k] for k in COMPONENTS if k not in ('ipf', 'associate')) - 0.0
    pbt_before_ipf = rows[30][q] - non_ipf + c['associate']
    c['ipf'] = ipf_closed_form(pbt_before_ipf, rows[28][q], V['ipf_ratio'])
    return c, deck_rows_from_components(c)


def treasury_step(start, pat, dep, capex, dividend):
    """v2 roll-forward: + PAT + depreciation (non-cash) - cash capex - dividend."""
    return start + pat + dep - capex - dividend


def component_lines(comp_q, S, V, ev, tag, capex_q, treasury_start_q):
    """{key: {'label', 'unit', 'values': {period: value}}} for the UI split. Quarters Q3FY27.. = v2 estimates; FY28-FY30 =
    sum of four quarters; FY25 / FY26 = AR annual split (actual). FY27 is left out: its H1 split is not disclosed."""
    lines = {}
    est = QUARTERS[N_ACTUAL:]
    for k in COMPONENTS + ('capex', 'treasury_start'):
        vals = {}
        for q in est:
            vals[q] = (comp_q[q][k] if k in COMPONENTS else capex_q[q] if k == 'capex' else treasury_start_q[q])
        if k != 'treasury_start':
            for fy in ('FY28', 'FY29', 'FY30'):
                vals[fy] = sum(vals[q] for q in quarters_of_fy(fy))
        if k in COMPONENTS:
            for fy in ('FY25', 'FY26'):
                ac = annual_components(ev, fy)
                if k in ac:
                    vals[fy] = ac[k]
        lines['v2_' + k] = {'label': LABELS[k], 'unit': 'Rs crore', 'values': vals}
    return lines


# ------------------------------------------------------------------------------------------------ backcast
def backcast(inputs, ev, V, rows, fy):
    """Apply the v2 rules to the ACTUAL revenue lines of `fy` (FY25 or FY26) and return the four deck rows (annual).
    Origins as a forecaster would have had them at the start of the year: employee and IT = prior-FY AR cost x (1 + YoY of
    Q3+Q4 of the prior FY, deck, no taper); fixed = prior-FY fixed x (1 + admin lever); residual = prior FY; depreciation from the
    prior FY's reported depreciation and actual capex; CSR from the 3 preceding FYs' PBT; ratio items on the FY's own lines."""
    y = int(fy[2:])
    p, pp = 'FY%d' % (y - 1), 'FY%d' % (y - 2)
    dq = ev['deck_q']
    g = lambda n: (dq[n]['Q3%s' % p] + dq[n]['Q4%s' % p]) / (dq[n]['Q3%s' % pp] + dq[n]['Q4%s' % pp]) - 1.0
    pc = annual_components(ev, p)
    cap = capex_cr('consolidated', ex_building=True)
    bo = inputs['m2_inputs']['bo_accounts_monthly_lakh']
    acc = (bo['20%02d-03-31' % (y - 1)] + bo['20%02d-03-31' % y]) / 2.0 / 100.0
    c = {}
    c['employee'] = pc['employee'] * (1.0 + g('employee'))
    c['it'] = pc['it'] * (1.0 + g('it'))
    aic = rows[23][fy]
    c['sebi_fee'] = V['sebi_pct_aic'] * aic
    c['dp_incentive'] = V['dp_pct_aic'] * aic
    c['fixed'] = pc['fixed'] * (1.0 + V['admin_growth']['H2FY27'])
    c['kyc'] = V['kyc_pct_online'] * rows[26][fy]
    c['evoting_cost'] = V['evoting_cost_pct'] * _s(ev, 'evoting_inc', fy)
    c['ecas_cost'] = V['ecas_cost_pct'] * _s(ev, 'ecas_inc', fy)
    c['sms'] = V['sms_rs_per_account'] * acc
    c['esign'] = V['esign_cr_year']
    c['csr'] = V['csr_pct'] * sum(_s(ev, 'pbt_pre_assoc', 'FY%d' % (y - k)) for k in (1, 2, 3)) / 3.0
    dep_p = _s(ev, 'dep', p)
    c['depreciation'] = dep_p + V['dep_delta'] * ((cap[p] - dep_p) + (cap[fy] - cap[p]) / 2.0)
    c['impairment'] = V['impairment_pct_oprev'] * rows[31][fy]
    c['residual'] = pc['residual']
    c['associate'] = associate_share(ev, fy)          # actual, as the deck folds it in; not a forecast
    non_ipf = sum(c[k] for k in COMPONENTS if k not in ('ipf', 'associate'))
    pbt_before_ipf = rows[30][fy] - non_ipf + c['associate']
    c['ipf'] = ipf_closed_form(pbt_before_ipf, _s(ev, 'other_income', fy), V['ipf_ratio'])
    out = deck_rows_from_components(c)
    rep = {r: rows[r][fy] for r in (36, 37, 38, 39)}
    ar = deck_rows_from_components(annual_components(ev, fy))
    return {'components': c, 'v2': out, 'deck_reported': rep, 'ar_reported': ar,
            'growth_used': {'employee': g('employee'), 'it': g('it')}}
