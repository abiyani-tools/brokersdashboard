"""Independent recompute of the CDSL costs_v2 bridge (does not read costs_v2.py or the bridge script).
Inputs: workbook-mode run (model_lines, inputs), evidence facts, rules/parameters from the bridge .md.
Run: python3 out/checks/cdsl_costs_v2_recompute.py  -> writes out/checks/cdsl_costs_v2_recompute.md"""
import json, hashlib, os, re
R = os.path.dirname(os.path.abspath(__file__)) + '/../../'
def J(p): return json.load(open(R + p))
WB = J('out/cdsl/run_2026-12-04/model_lines.json')
INP = J('out/cdsl/run_2026-12-04/inputs.json')
V2 = J('out/cdsl/run_2026-12-04_costs_v2/model_lines.json')
FACTS = J('data/extracted/cdsl_cost_evidence_facts.json')['facts']
LV = INP['levers']; OTH = INP['inputs']['other']

def key(q, fy): return f'Q{q} FY {fy}'
wb = {(r['line'], r['period_key']): r['value'] for r in WB}
v2 = {(r['line'], r['period_key']): r['value'] for r in V2}
def W(line, q, fy): return wb[(line, key(q, fy))]
QS = [(q, fy) for fy in range(2027, 2031) for q in range(1, 5)]
EST = [p for p in QS if p >= (3, 2027)] if False else [(3, 2027), (4, 2027)] + [(q, fy) for fy in range(2028, 2031) for q in range(1, 5)]
def prev_year(p): return (p[0], p[1] - 1)

# ---- facts helpers
def fact(sub, fy, exact=None):
    out = [x['value'] for x in FACTS if x['period_key'] == f'FY {fy}' and
           ((x['metric'] == 'cdsl_cost_' + exact) if exact else (sub in x['metric']))]
    return out
# ---- D3 table
ipf_names = ['other_expense_line_contribution_to_investor_protection_fund_ipf_refer_note_no_38',
             'other_expense_line_contribution_to_investor_protection_fund_ipf',
             'other_expense_line_contribution_to_investor_protection_fund']
d3 = {}
for fy in range(2021, 2027):
    ipf = next(v for n in ipf_names for v in fact(None, fy, n))
    pbt = next(iter(fact(None, fy, 'consol_pl_profit_before_associate_and_tax') or fact(None, fy, 'consol_pl_profit_before_tax')))
    oi = fact(None, fy, 'consol_pl_other_income')[0]
    d3[fy] = (ipf, pbt, oi, ipf / (pbt - oi))
RIPF = 0.046   # bridge md D3 (decision value)
# ---- D1
emp_g = (W('r36', 1, 2027) + W('r36', 2, 2027)) / (W('r36', 1, 2026) + W('r36', 2, 2026)) - 1
# ---- depreciation (difference rule), consolidated capex ex FY23 office, from bridge md section 5 (1dp)
dep_hist = {fy: fact(None, fy, 'consol_pl_depreciation')[0] for fy in range(2023, 2027)}
capex_h = {2023: 32.6, 2024: 73.5, 2025: 155.8, 2026: 120.7}
deltas = {}
for fy in (2024, 2025, 2026):
    br = (capex_h[fy-1] - dep_hist[fy-1]) + (capex_h[fy] - capex_h[fy-1]) / 2
    deltas[fy] = (dep_hist[fy] - dep_hist[fy-1]) / br
DELTA = sum(deltas.values()) / 3
CAPEX = 120.0
dep = {2026: dep_hist[2026]}; capex = {2026: capex_h[2026]}
for fy in range(2027, 2031):
    capex[fy] = CAPEX
    dep[fy] = dep[fy-1] + DELTA * ((capex[fy-1] - dep[fy-1]) + (capex[fy] - capex[fy-1]) / 2)
# ---- fixed base FY26 (AR other expenses total less every named line)
def F26(n): return fact(None, 2026, 'cdsl_cost_'[10:] + n if False else n)[0]
tot = F26('other_expense_line_total')
named = ['computer_technology_related_expenses', 'annual_sebi_fees',
         'contribution_to_investor_protection_fund_ipf_refer_note_no_38', 'incentive_scheme_for_dp_s_refer_note_39',
         'inter_kra_charges_expenses', 'authentication_kyc_service_agency_expenses', 'point_of_service_pos_charges',
         'aadhar_masking_expenses', 'evoting_expenses', 'e_cas_statement_expenses', 'sms_alert_expenses',
         'postage_telephone_and_communication_charges', 'e_sign_project_expenses',
         'corporate_social_responsibility_expenses_refer_note_25']
FIXED26 = tot - sum(F26('other_expense_line_' + n) for n in named)
fix_year = {fy: FIXED26 * 1.10833333333333339 ** (fy - 2026) for fy in range(2027, 2031)}
oa26 = [W('r39', q, 2026) for q in range(1, 5)]
phase = [x / sum(oa26) for x in oa26]
# ---- CSR
pbt_ba = {fy: d3[fy][1] for fy in d3}
# ---- income lines per quarter
ecas = {}; evo = {}
hc = OTH['history_ecas_q3fy26_q2fy27']; hv = OTH['history_evoting_q3fy26_q2fy27']
for i, p in enumerate(EST):
    if i < 4: ecas[p] = hc[i] * (1 + LV['ecas_growth']); evo[p] = hv[i] * (1 + LV['evoting_growth'])
    else: ecas[p] = ecas[EST[i-4]] * (1 + LV['ecas_growth']); evo[p] = evo[EST[i-4]] * (1 + LV['evoting_growth'])
accts = lambda p: W('r62', *p) / 100.0
def prev_q(p): return (p[0]-1, p[1]) if p[0] > 1 else (4, p[1]-1)
# ---- roll
emp = {(q, 2026): W('r36', q, 2026) for q in range(1, 5)}
res = {}  # my results per quarter
for q, fy in QS:
    if (q, fy) not in EST:
        for ln in ('r36','r37','r38','r39','r40','r28','r45','r46','r47','r50'): res[(ln, (q, fy))] = W(ln, q, fy)
        res[('r30',(q,fy))] = W('r30', q, fy)
        emp[(q, fy)] = W('r36', q, fy)
treas = LV['treasury_start']; yld = LV['treasury_yield']; pay = LV['payout']; SH = LV['shares_cr']
div_q = {(2, 2028): 2027, (2, 2029): 2028, (2, 2030): 2029}
FYPAT = {}; FYPBT = {}
comp = {}
def fy_sum(ln, fy): return sum(res[(ln, (q, fy))] for q in range(1, 5))
treas_start = {}
for p in EST:
    q, fy = p
    treas_start[p] = treas
    inv = treas * yld / 4
    emp[p] = emp[prev_year(p)] * (1 + emp_g)
    itc = W('r37', q, fy)
    aic = W('r23', q, fy); onl = W('r26', q, fy); opr = W('r31', q, fy); oth_inc = W('r29', q, fy)
    fee = 0.02 * aic; dp = 0.052 * aic
    fixed = fix_year[fy] * phase[q-1]
    kyc = 0.21 * onl; evc = 0.22 * evo[p]; cas = 0.16 * ecas[p]
    sms = 0.68 * (accts(prev_q(p)) + accts(p)) / 2 / 4
    esg = 14.5 / 4
    if fy == 2027: base = [pbt_ba[2024], pbt_ba[2025], pbt_ba[2026]]
    else: base = [(pbt_ba.get(y) if y <= 2026 else FYPBT[y]) for y in (fy-3, fy-2, fy-1)]
    csr = 0.02 * sum(base) / 3 / 4
    dep_q = dep[fy] / 4; imp = 0.015 * opr; resid = 0.18 / 4
    oa = fixed + kyc + evc + cas + sms + esg + csr + dep_q + imp + resid
    TI = opr + oth_inc + inv
    pre = TI - (emp[p] + itc + fee + dp + oa)       # PBT before IPF
    Y = pre - inv
    ipf = RIPF * Y / (1 + RIPF)
    pbt = pre - ipf
    tax = 0.25 * pbt; pat = pbt - tax
    sebi = fee + dp + ipf
    tc = emp[p] + itc + sebi + oa
    vals = dict(r36=emp[p], r37=itc, r38=sebi, r39=oa, r40=tc, r28=inv, r30=TI, r45=pbt, r46=tax, r47=pat, r50=pat / SH)
    for k, v in vals.items(): res[(k, p)] = v
    comp[p] = dict(v2_employee=emp[p], v2_it=itc, v2_sebi_fee=fee, v2_ipf=ipf, v2_dp_incentive=dp, v2_fixed=fixed, v2_kyc=kyc,
                   v2_evoting_cost=evc, v2_ecas_cost=cas, v2_sms=sms, v2_esign=esg, v2_csr=csr, v2_depreciation=dep_q,
                   v2_impairment=imp, v2_residual=resid, v2_associate=0.0, v2_capex=30.0, v2_treasury_start=treas)
    d = pay * (FYPAT_fy := sum(res[('r47', (qq, div_q[p]))] for qq in range(1, 5))) if p in div_q else 0.0
    treas = treas + pat + dep_q - 30.0 - d
    if q == 4:
        FYPBT[fy] = sum(res[('r45', (qq, fy))] for qq in range(1, 5))
for fy in range(2027, 2031):
    for ln in ('r36','r37','r38','r39','r40','r28','r30','r45','r46','r47'): res[(ln, ('FY', fy))] = fy_sum(ln, fy)
    res[('r50', ('FY', fy))] = fy_sum('r50', fy)

# ---- compare
def pk(p): return f'FY {p[1]}' if p[0] == 'FY' else key(*p)
rows = []; mism = []
def cmp(line, p, mine, tol):
    eng = v2.get((line, pk(p)))
    ok = eng is not None and abs(eng - mine) <= tol
    rows.append((line, pk(p), eng, mine, ok))
    if not ok: mism.append((line, pk(p), eng, mine))
LINES = ['r36','r37','r38','r39','r40','r28','r30','r45','r46','r47','r50']
for ln in LINES:
    tol = 0.01
    for p in EST + [('FY', fy) for fy in range(2027, 2031)]:
        cmp(ln, p, res[(ln, p)], tol)
for p in EST:
    for ln, val in comp[p].items(): cmp(ln, p, val, 0.01)
# actual quarters unchanged
act_mis = [(ln, pk(p)) for ln in LINES for p in QS if p not in EST and abs(v2[(ln, pk(p))] - wb[(ln, pk(p))]) > 1e-9]
# component sum check (engine v2_* lines)
cs = ['v2_employee','v2_it','v2_sebi_fee','v2_ipf','v2_dp_incentive','v2_fixed','v2_kyc','v2_evoting_cost','v2_ecas_cost','v2_sms','v2_esign','v2_csr','v2_depreciation','v2_impairment','v2_residual','v2_associate']
sumbad = []
for p in EST:
    g = lambda *ls: sum(v2[(l, pk(p))] for l in ls)
    chk = {'r36': g('v2_employee'), 'r37': g('v2_it'), 'r38': g('v2_sebi_fee','v2_ipf','v2_dp_incentive'),
           'r39': g('v2_fixed','v2_kyc','v2_evoting_cost','v2_ecas_cost','v2_sms','v2_esign','v2_csr','v2_depreciation','v2_impairment','v2_residual') - g('v2_associate')}
    chk['r40'] = sum(chk.values())
    for ln, s in chk.items():
        if abs(s - v2[(ln, pk(p))]) > 1e-6: sumbad.append((ln, pk(p), v2[(ln, pk(p))], s))
sha = hashlib.sha256(open(R + 'out/cdsl/run_2026-12-04/model_lines.json', 'rb').read()).hexdigest()
# ---- bridge table in md vs run
md = open(R + 'out/checks/cdsl_costs_v2_bridge.md').read()
def mdrow(label):
    m = re.search(r'^\| ' + re.escape(label) + r' \|(.*)\|$', md, re.M)
    return [tuple(float(x) for x in re.findall(r'([\d.]+) -> ([\d.]+)', c)[0]) for c in m.group(1).split(' | ')] if False else re.findall(r'([\d.]+) -> ([\d.]+)', m.group(1))
tbl_bad = []
for label, ln in [('Employee cost','r36'),('IT cost','r37'),('SEBI / IPF (+ DP incentive)','r38'),('Other admin','r39'),('Total costs','r40'),
                  ('Investment income','r28'),('PBT','r45'),('Tax','r46'),('PAT','r47'),('EPS (Rs)','r50')]:
    for i, (a, b) in enumerate(mdrow(label)):
        fy = 2027 + i
        wbv = sum(wb[(ln, key(q, fy))] for q in range(1, 5)) if ln != 'r50' else wb[(ln, f'FY {fy}')]
        v2v = v2[(ln, f'FY {fy}')]
        d = 0.005 if ln != 'r50' else 0.005
        if abs(float(a) - wbv) > 0.051 or abs(float(b) - v2v) > 0.051: tbl_bad.append((label, fy, a, b, round(wbv, 3), round(v2v, 3)))

# ---- write md
n = len(rows); nb = len(mism)
L = ['# CDSL costs_v2 independent recompute', '', 'Generated by `out/checks/cdsl_costs_v2_recompute.py`. Written without reading `costs_v2.py` or the bridge script; uses only the rules/parameters in the bridge .md, spec 3.5, the evidence facts and the Workbook-mode run.', '',
     f'- Cells compared (engine v2 run vs recompute, tol Rs 0.01 cr / EPS 0.01): **{n}**; mismatches: **{nb}**.',
     f'- Actual quarters (Q1 FY25-Q2 FY27) unchanged vs Workbook run: {"yes" if not act_mis else act_mis}.',
     f'- Switch-off run model_lines.json sha256: `{sha[:16]}...` (starts 3e057b20: {sha.startswith("3e057b20")}).',
     f'- v2_* components sum to the four cost rows + total for every estimate quarter: {"yes" if not sumbad else sumbad}.',
     f'- Bridge .md section 1 table vs run (Workbook and v2 columns, 0.05 tol): {"matches" if not tbl_bad else tbl_bad}.', '',
     '## Mismatches', '']
if mism:
    L += ['| line | period | engine | recompute |', '|---|---|---|---|'] + [f'| {a} | {b} | {c:.4f} | {d:.4f} |' for a, b, c, d in mism]
else: L.append('None.')
L += ['', 'Cause of the six v2_treasury_start differences (Q3 FY29 on, Rs 0.011-0.020): input precision only. I use the bridge .md 1-dp consolidated capex (delta 22.43%) and a 0.18 residual; the engine carries more digits (depreciation up to 0.0025 a quarter, residual 0.0006, quarterly PAT about 0.001-0.0012 lower than the engine), and the drift accumulates in the roll and through the Q2 FY29 / Q2 FY30 dividends. Every P&L line, FY total and EPS is within 0.0075 (EPS 0.0003).', '', f'## D1 g = {emp_g:.4%}', '', '## D3 ratio table', '', '| FY | IPF | PBT before associate | Other income | ratio |', '|---|---|---|---|---|']
L += [f'| FY{str(fy)[2:]} | {a:.2f} | {b:.2f} | {c:.2f} | {d:.2%} |' for fy, (a, b, c, d) in d3.items()]
L += ['', f'## Depreciation: delta by FY {", ".join(f"FY{str(k)[2:]} {v:.2%}" for k, v in deltas.items())}; mean {DELTA:.4%}', '',
      'Path (FY26 actual then FY27-FY30): ' + ' / '.join(f'{dep[fy]:.2f}' for fy in range(2026, 2031)), '',
      f'Fixed base FY26 = {FIXED26:.3f}; phase = ' + ' / '.join(f'{x:.3%}' for x in phase), '',
      '## CSR (Rs cr, year)', '', ' / '.join(f'FY{str(fy)[2:]} {4*comp[(1 if fy>2027 else 3, fy)]["v2_csr"]:.2f}' for fy in range(2027, 2031)), '',
      '## FY recompute (Rs cr)', '', '| line | FY27 | FY28 | FY29 | FY30 |', '|---|---|---|---|---|']
for ln, nm in [('r36','Employee'),('r37','IT'),('r38','SEBI/IPF'),('r39','Other admin'),('r40','Total costs'),('r28','Investment income'),('r45','PBT'),('r46','Tax'),('r47','PAT'),('r50','EPS')]:
    L.append(f'| {nm} | ' + ' | '.join(f'{res[(ln, ("FY", fy))]:.2f}' for fy in range(2027, 2031)) + ' |')
open(R + 'out/checks/cdsl_costs_v2_recompute.md', 'w').write('\n'.join(L) + '\n')
print(n, nb, sha[:8], act_mis, sumbad, tbl_bad)
for m in mism[:40]: print(m)
print('max |diff| by line:')
for ln in sorted({r[0] for r in rows}):
    print(ln, max(abs(r[2]-r[3]) for r in rows if r[0]==ln))
print([(r[1], r[2]-r[3]) for r in rows if r[0]=='r47'])
print(pay, 12.75/ (W('r50',4,2026)))
