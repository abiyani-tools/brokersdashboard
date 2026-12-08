"""PAT predictor recompute kit: the reference the dashboard page ports line for line (contract of 10 Nov 2026).

The page reads the published sb_pat_lines rows of a broker, lets the reader edit four inputs (QoQ ADR growth g, the
P/E per scenario, the FY28 → FY27 discount and the FY27 → today discount) and recomputes every g-dependent line from
the kit rows (period 'inputs', lines k_* / in_*; per quarter k_step, k_sofar_*, k_rem_days). At the published
defaults recompute() reproduces every published P&L, top-block, build-up and valuation line of pat.build() / rows().

    kit = kit_from_rows(rows)                    # rows as /api/brokers?view=pat returns them
    out = recompute(kit, g, pe, disc, today, gm, g29, gm29)  # {(period_key, line, scenario): value}

g is the QoQ growth of broking (and cash) ADR, gm that of MTF ADR (AB, 13 Nov 2026: two inputs instead of one; gm
None = the published in_mtf_qoq_growth, or g for a run published before that row).

Lines that do not depend on g (Angel: distribution, treasury, other and the cost lines other than finance and fees &
commission; Groww: lending, other operating, other, employee, depreciation; FY 2026; trading days; shares; close) are
the published values. FY 2029 (AB, 8 Dec 2026), when the run publishes k_fy29_days, follows FY 2028 by the same rules
and is valued the same way, discounted two years to FY 2027 (÷ (1 + disc)²) then to today. No I/O here.
"""
from __future__ import annotations

SCENARIOS = ('bear', 'base', 'bull')
FY27_Q = ('Q1 FY 2027', 'Q2 FY 2027', 'Q3 FY 2027', 'Q4 FY 2027')
REVENUE_LINES = {
    'ANGELONE': ('broking', 'depository', 'distribution', 'mtf', 'treasury', 'other'),
    'GROWW': ('broking', 'mtf', 'float', 'lending', 'other_operating', 'other'),
}
COST_LINES = {
    'ANGELONE': ('finance', 'fees_commission', 'employee', 'depreciation', 'other_expenses', 'impairment'),
    'GROWW': ('finance', 'employee', 'depreciation', 'other_expenses'),
}
G_INDEPENDENT = {   # projected-quarter lines taken as published
    'ANGELONE': ('distribution', 'treasury', 'other', 'employee', 'depreciation', 'other_expenses', 'impairment'),
    'GROWW': ('lending', 'other_operating', 'other', 'employee', 'depreciation'),
}
TREASURY = {'ANGELONE': 'treasury', 'GROWW': 'float'}
TOTALS = ('total_income', 'total_costs', 'pbt', 'tax', 'pat')


def qkey(q):
    return int(q[-4:]) * 4 + int(q[1])


def new_borrowing(book, prev_book, retained):
    growth = book - prev_book
    return growth if growth <= 0 else max(growth - retained, 0.0)


def kit_from_rows(rows):
    """The published rows → the kit: every value by (period_key, line, scenario), the inputs, the projected FY27
    quarters (those with k_rem_days), the build-up quarters (those with adr_consol) and the default inputs."""
    V = {(r['period_key'], r['line'], r.get('scenario') or ''): float(r['value']) for r in rows}
    inp = {line: v for (pk, line, s), v in V.items() if pk == 'inputs' and s == ''}
    broker = 'ANGELONE' if 'k_fee_ratio' in inp else 'GROWW'
    proj = sorted({pk for (pk, line, _) in V if line == 'k_rem_days'}, key=qkey)
    buildup = sorted({pk for (pk, line, _) in V if line == 'adr_consol' and pk.startswith('Q')}, key=qkey)
    step = {pk: v for (pk, line, _), v in V.items() if line == 'k_step'}
    pe = [V[('inputs', 'in_pe', s)] for s in SCENARIOS]
    return dict(broker=broker, values=V, inputs=inp, proj=proj, buildup=buildup, step=step,
                defaults=dict(g=inp['in_qoq_growth'], gm=inp.get('in_mtf_qoq_growth', inp['in_qoq_growth']), pe=pe,
                              g29=inp.get('in_qoq_growth_fy29'), gm29=inp.get('in_mtf_qoq_growth_fy29'),
                              disc=inp['in_discount_fwd'], today=inp['in_discount_today']))


def recompute(kit, g, pe, disc, today, gm=None, g29=None, gm29=None):
    """Every published line (not the inputs) at broking growth g, MTF growth gm, P/E [bear, base, bull] and the two
    discount rates. g29 / gm29: FY29's own QoQ rates from Q4 FY28 on (AB, 8 Dec 2026); None = g / gm."""
    b, V, k = kit['broker'], kit['values'], kit['inputs']
    if gm is None:
        gm = k.get('in_mtf_qoq_growth', g)
    g29 = g if g29 is None else g29
    gm29 = gm if gm29 is None else gm29
    s4 = kit['step'].get('Q4 FY 2028', 0)

    def gf(q, rate, rate29):   # (1 + rate)^steps to Q4 FY28 × (1 + rate29)^steps after it
        n = kit['step'][q]
        return (1 + rate) ** min(n, s4) * (1 + rate29) ** max(n - s4, 0)
    pub = lambda pk, line: V[(pk, line, '')]
    out = {key: v for key, v in V.items() if key[0] != 'inputs' and not key[1].startswith(('k_', 'in_'))}
    b0, m0, c0 = k['k_adr_broking0'], k['k_adr_mtf0'], k['k_adr_cash0']
    tax, ret, rate, y = k['k_tax'], k['k_retention'], k['k_funding_rate'], k['k_mtf_yield']
    base = k.get('k_finance_base')       # Groww's finance floor (14 Nov 2026); absent: the cost may fall to 0

    # projected FY27 quarters, in order
    prev = dict(finance=k.get('k_prev_finance'), mtf_book=k.get('k_prev_mtf_book'), pat=k.get('k_prev_pat'),
                broking=k.get('k_prev_broking'), float=k.get('k_prev_float'))
    for q in kit['proj']:
        f, fm = gf(q, g, g29), gf(q, gm, gm29)
        rem = pub(q, 'k_rem_days')
        L = {}
        L['broking'] = pub(q, 'k_sofar_broking') + rem * b0 * f
        L['mtf'] = pub(q, 'k_sofar_mtf') + rem * m0 * fm
        cash = pub(q, 'k_sofar_cash') + rem * c0 * f
        if b == 'ANGELONE':
            L['depository'] = k['k_dep_share_of_cash'] * cash
        else:
            L['float'] = prev['float'] * L['broking'] / prev['broking']
        for line in G_INDEPENDENT[b]:
            L[line] = pub(q, line)
        L['total_income'] = sum(L[x] for x in REVENUE_LINES[b])
        L['mtf_book'] = L['mtf'] / (y / 4)
        L['finance'] = max(prev['finance'] + rate / 4 * new_borrowing(L['mtf_book'], prev['mtf_book'], ret * prev['pat']),
                           base if base is not None else 0.0)
        if b == 'ANGELONE':
            L['fees_commission'] = k['k_fee_ratio'] * L['broking']
        else:
            L['other_expenses'] = k['k_oexp_ratio'] * L['broking']
        L['total_costs'] = sum(L[x] for x in COST_LINES[b])
        L['pbt'] = L['total_income'] - L['total_costs']
        L['tax'] = tax * L['pbt']
        L['pat'] = L['pbt'] - L['tax']
        for line, v in L.items():
            out[(q, line, '')] = v
        prev = L

    # FY27 = the four quarters (filed ones as published)
    Y27 = {line: sum(out[(q, line, '')] for q in FY27_Q) for line in REVENUE_LINES[b] + COST_LINES[b] + TOTALS}
    Y27['mtf_book'] = sum(out[(q, 'mtf_book', '')] for q in FY27_Q) / 4

    # FY28 from FY27; FY29 (AB, 8 Dec 2026; runs that publish k_fy29_days) from FY28 by the same rules
    gd, gt = k['k_dist_growth_fy28'], k['k_treasury_growth_fy28']

    def year(fy, P_, days, fin_run):
        pk, qs = f'FY {fy}', [f'Q{n} FY {fy}' for n in (1, 2, 3, 4)]
        path = sum(gf(q, g, g29) for q in qs) / 4
        path_m = sum(gf(q, gm, gm29) for q in qs) / 4
        bY, mY = b0 * path, m0 * path_m
        F = dict(adr_broking=bY, adr_mtf=mY, broking=bY * days, mtf=mY * days)
        if b == 'ANGELONE':
            F['depository'] = P_['depository'] * F['broking'] / P_['broking']
            F['distribution'] = P_['distribution'] * (1 + gd)
            F['treasury'] = P_['treasury'] * (1 + gt)
        else:
            F['lending'] = P_['lending'] * (1 + gd)
            F['other_operating'] = P_['other_operating'] * (1 + gd)
            F['float'] = P_['float'] * (1 + gt)
        F['other'] = P_['other']
        F['total_income'] = sum(F[x] for x in REVENUE_LINES[b])
        F['mtf_book'] = F['mtf'] / y
        nb = new_borrowing(F['mtf_book'], P_['mtf_book'], ret * P_['pat'])
        F['finance'] = max(fin_run + rate * nb, 4 * base if base is not None else 0.0)
        if b == 'ANGELONE':
            F['fees_commission'] = k['k_fee_ratio'] * F['broking']
            for line in ('employee', 'depreciation', 'other_expenses', 'impairment'):
                F[line] = pub(pk, line)
        else:
            F['other_expenses'] = k['k_oexp_ratio'] * F['broking']
            for line in ('employee', 'depreciation'):
                F[line] = pub(pk, line)
        F['total_costs'] = sum(F[x] for x in COST_LINES[b])
        F['pbt'] = F['total_income'] - F['total_costs']
        F['tax'] = tax * F['pbt']
        F['pat'] = F['pbt'] - F['tax']
        F['adr_consol'] = bY + mY
        return F

    # Groww: the Q4 FY27 run-rate × 4 (not below 4 × the floor); Angel One: FY27's cost
    F = year(2028, Y27, k['k_fy28_days'], 4 * out[(FY27_Q[-1], 'finance', '')] if base is not None else Y27['finance'])
    years = [('FY 2027', Y27), ('FY 2028', F)]
    if 'k_fy29_days' in k:
        years.append(('FY 2029', year(2029, F, k['k_fy29_days'], F['finance'])))

    # build-up, top block, margins, valuation
    for q in kit['buildup']:
        out[(q, 'adr_consol', '')] = b0 * gf(q, g, g29) + m0 * gf(q, gm, gm29)
    shares, close = pub('FY 2028', 'shares'), pub('FY 2028', 'close')
    for pk, L in years:
        L['pat_margin'] = L['pat'] / L['total_income']
        L['op_revenue'] = L['broking'] + L['mtf']
        L['treasury_rev'] = L[TREASURY[b]]
        L['other_inc'] = L['total_income'] - L['op_revenue'] - L['treasury_rev']
        for line, v in L.items():
            out[(pk, line, '')] = v
        eps = L['pat'] / shares
        for s, x in zip(SCENARIOS, pe):
            price = x * eps
            disc1 = price / (1 + disc) ** (2 if pk == 'FY 2029' else 1)   # FY 2029: two years to FY 2027 (as build())
            target = disc1 / (1 + today) if pk != 'FY 2027' else disc1     # FY 2027: one discount step
            for line, v in (('eps', eps), ('pe', x), ('price_fwd', price), ('price_disc', disc1),
                            ('target_today', target), ('upside', target / close - 1)):
                out[(pk, line, s)] = v
    return out
