"""PAT model for Angel One and Groww (PLAN 5.7): quarterly P&L build → FY27E, FY28E, FY29E → EPS → valuation.

Built on the workbook's `PAT predictor Q2FY27` (quarterly cost and revenue rules) and the `Angel One - ADR
model (A+B)` / `Groww - ADR Model` sheets (FY28 ADR growth, P/E bands, discounting), with the fixes AB
approved on 5 Nov 2026 (docs/PAT_Model.md):
  - reported quarters are the filed figures; the rest of FY27 is projected, so FY27E = reported + projected
  - broking, MTF and cash revenue come from the engine's published daily ADR: the start (step 0) is the current
    quarter's ADR so far (QTD), or the previous quarter's full-quarter ADR when the current quarter has fewer than
    5 engine days (AB, 10 Nov 2026; replaces the 20- / 45-day window, pat_adr_window_fy27 is no longer read)
  - finance cost follows the MTF book implied by that MTF revenue: previous period + funding rate ×
    (book growth − retained share of the previous period's PAT), the same rule in FY27 and FY28; Groww's never
    falls below its latest filed quarter (× 4 in FY28), since that cost is not MTF debt (AB, 14 Nov 2026)
  - fees & commission expense (Angel) = its ratio to broking revenue (last 4 reported quarters) × projected
    broking revenue, in every forecast period; Groww's other expenses scale with broking the same way
  - Groww's other income is its own filed figure
  - broking and MTF ADR grow at their own QoQ rates (AB, 13 Nov 2026): pat_adr_qoq_growth for broking (and cash),
    pat_mtf_qoq_growth for MTF; without a pat_mtf_qoq_growth row MTF grows at the broking rate
  - FY29 (AB, 8 Dec 2026) continues the ADR growth path four more quarters and takes every other line from FY28
    by FY28's own rule and growth rates (Groww's finance: FY28's cost plus new borrowing, not below 4 × the floor);
    it is a P&L column only: the predictor and the valuation stay on FY28. FY29's quarters compound from Q4 FY28's ADR
    at their own QoQ rates, pat_adr_qoq_growth_fy29 / pat_mtf_qoq_growth_fy29 (FY28's rates when absent)
Every number is in Rs Cr (per-share figures in Rs). Each output line carries its rule in words.

Inputs (all plain data, no I/O here):
  facts:   sb_disclosure_facts rows (pl_* lines, revmix_*, avg_funding_book, total_income, shares_outstanding_cr)
  daily:   sb_daily_revenue rows of the broker's ADR run (trade_date, segment, revenue_cr, regime)
  assume:  {key: row} for the broker, '*' rows included (seed/pat_assumptions.json or sb_assumptions)
  close:   latest share price (Rs) and its date
"""
from __future__ import annotations

import datetime as dt
from collections import defaultdict

FY27_Q = ('Q1 FY 2027', 'Q2 FY 2027', 'Q3 FY 2027', 'Q4 FY 2027')
SCENARIOS = ('bear', 'base', 'bull')
BROKING_SEGS = ('fo', 'cash', 'comm')
REVENUE_LINES = {
    'ANGELONE': ('broking', 'depository', 'distribution', 'mtf', 'treasury', 'other'),
    'GROWW': ('broking', 'mtf', 'float', 'lending', 'other_operating', 'other'),
}
COST_LINES = {
    'ANGELONE': ('finance', 'fees_commission', 'employee', 'depreciation', 'other_expenses', 'impairment'),
    'GROWW': ('finance', 'employee', 'depreciation', 'other_expenses'),
}
LABELS = {
    'broking': 'Broking revenue', 'depository': 'Depository income', 'distribution': 'Distribution income',
    'mtf': 'MTF income', 'treasury': 'Other interest income (treasury)', 'other': 'Other income',
    'float': 'Float income', 'lending': 'PL + LAS (lending)', 'other_operating': 'Other operating income',
    'total_income': 'Total income', 'finance': 'Finance cost', 'fees_commission': 'Fees & commission expense',
    'employee': 'Employee cost (incl. ESOP)', 'depreciation': 'Depreciation', 'other_expenses': 'Other expenses',
    'impairment': 'Impairment', 'total_costs': 'Total costs', 'pbt': 'PBT', 'tax': 'Tax', 'pat': 'PAT',
    'pat_margin': 'PAT margin', 'mtf_book': 'MTF book (average)', 'trading_days': 'Trading days',
    'adr_broking': 'Broking ADR', 'adr_mtf': 'MTF ADR', 'eps': 'EPS', 'pe': 'P/E', 'price_fwd': 'Price (P/E × EPS)',
    'price_disc': 'Discounted', 'target_today': 'Target price today', 'upside': 'Upside vs close',
    'shares': 'Shares outstanding', 'close': 'Share price (close)',
    # top block of the PAT predictor (sums to total income) and the ADR build-up (broking + MTF gross)
    'op_revenue': 'Operating revenue', 'treasury_rev': 'Treasury revenue', 'other_inc': 'Other income (top block)',
    'adr_consol': 'Consolidated ADR (broking + MTF)', 'adr_45dma': 'Consolidated ADR, 45-day average (reference)',
    # the page's inputs (defaults) and the recompute kit (src/engine/pat_kit.py)
    'in_qoq_growth': 'QoQ broking ADR growth', 'in_mtf_qoq_growth': 'QoQ MTF ADR growth',
    'in_qoq_growth_fy29': 'FY29 QoQ broking ADR growth', 'in_mtf_qoq_growth_fy29': 'FY29 QoQ MTF ADR growth', 'in_pe': 'P/E', 'in_discount_fwd': 'Discount FY28 → FY27',
    'in_discount_today': 'Discount FY27 → today',
    'k_step': 'Quarters after the current one', 'k_tax': 'Tax rate', 'k_retention': 'Retained share of PAT',
    'k_funding_rate': 'Funding rate', 'k_mtf_yield': 'MTF yield', 'k_fy28_days': 'FY28 trading days', 'k_fy29_days': 'FY29 trading days',
    'k_dist_growth_fy28': 'FY28 distribution / lending growth', 'k_treasury_growth_fy28': 'FY28 treasury / float growth',
    'k_adr_broking0': 'Start broking ADR', 'k_adr_mtf0': 'Start MTF ADR', 'k_adr_cash0': 'Start cash broking ADR',
    'k_dep_share_of_cash': 'Depository share of cash broking', 'k_fee_ratio': 'Fees & commission ÷ broking',
    'k_oexp_ratio': 'Other expenses ÷ broking', 'k_finance_base': 'Finance cost floor (latest filed quarter)',
    'k_prev_finance': 'Previous quarter: finance cost', 'k_prev_mtf_book': 'Previous quarter: MTF book',
    'k_prev_pat': 'Previous quarter: PAT', 'k_prev_broking': 'Previous quarter: broking revenue',
    'k_prev_float': 'Previous quarter: float income',
    'k_sofar_broking': 'Engine broking revenue so far', 'k_sofar_mtf': 'Engine MTF revenue so far',
    'k_sofar_cash': 'Engine cash broking revenue so far', 'k_rem_days': 'Remaining trading days',
}
TREASURY = {'ANGELONE': 'treasury', 'GROWW': 'float'}     # the top block's treasury revenue line
MIN_QTD_DAYS = 5                                           # start rule: fewer engine days → previous full quarter


class PatInputMissing(RuntimeError):
    pass


# ── periods ──────────────────────────────────────────────────────────────────
def q_of(iso):
    d = dt.date.fromisoformat(iso)
    fy = d.year + 1 if d.month >= 4 else d.year
    return f'Q{(d.month - 4) % 12 // 3 + 1} FY {fy}'


def q_prev(q, n=1):
    k, fy = int(q[1]), int(q[-4:])
    i = fy * 4 + k - 1 - n
    return f'Q{i % 4 + 1} FY {i // 4}'


def q_end(q):
    k, fy = int(q[1]), int(q[-4:])
    m = {1: (fy - 1, 6, 30), 2: (fy - 1, 9, 30), 3: (fy - 1, 12, 31), 4: (fy, 3, 31)}[k]
    return dt.date(*m)


def weekdays(a, b):
    """Weekdays in (a, b] (dates)."""
    n, d = 0, a + dt.timedelta(days=1)
    while d <= b:
        n += d.weekday() < 5
        d += dt.timedelta(days=1)
    return n


class Calendar:
    """NSE trading days from seed/nse_holidays.json (AB, 25 Nov 2026): weekdays less weekday holidays, declared by NSE
    or estimated (calendar 2026's occasions at their later dates). Special sessions (Budget day, Muhurat) are not
    projected."""
    def __init__(self, cal):
        self.covers_to = dt.date.fromisoformat(cal['covers_to'])
        self.hol = {h['date']: h for h in cal['holidays']}

    def days(self, a, b):
        """(trading days in (a, b], weekday holidays in it) for dates a < b."""
        if b > self.covers_to:
            raise PatInputMissing(f'NSE holiday calendar ends {self.covers_to}, before {b}')
        n, off, d = 0, [], a + dt.timedelta(days=1)
        while d <= b:
            if d.weekday() < 5:
                if d.isoformat() in self.hol:
                    off.append(self.hol[d.isoformat()])
                else:
                    n += 1
            d += dt.timedelta(days=1)
        return n, off

    @staticmethod
    def why(off):
        if not off:
            return 'no weekday holiday'
        est = sum(h['status'] == 'estimated' for h in off)
        names = ', '.join(f"{h['name']} {dt.date.fromisoformat(h['date']).strftime('%d %b')}" for h in off)
        return f'less {names}' + (f' ({est} estimated)' if est else '')


# ── assumptions ──────────────────────────────────────────────────────────────
class Assume:
    def __init__(self, rows, broker):
        self.rows = {}
        for r in rows:
            if r['broker_id'] in ('*', broker):
                if r['key'] not in self.rows or r['broker_id'] == broker:
                    self.rows[r['key']] = r

    def __call__(self, key, default=None):
        r = self.rows.get(key)
        if r is None:
            if default is None:
                raise PatInputMissing(f'assumption {key} not set')
            return default
        return r['value'] if r.get('value') is not None else r.get('value_text')

    def ref(self, key):
        r = self.rows.get(key)
        return r and r.get('source_ref')

    def pe(self):
        return [float(x) for x in str(self('pat_pe')).split(',')]


# ── reported quarters from facts ─────────────────────────────────────────────
def _cr(f):
    return f['value'] / 10 if f['unit'] == 'Rs Mn' else f['value']


def fact_table(facts, broker):
    """{(period_key, metric): value} in Rs Cr (fractions stay fractions); the latest reviewed / staged row wins.
    A row with no segment (or 'consolidated') beats one tagged with another segment, whatever the order: Groww's
    October 2026 letter restated the product mix, and the July letter's figures stay in the DB tagged
    'cls_pre_q2fy27'. They are used only for quarters the restated mix does not cover (AB, 13 Nov 2026)."""
    t, rank = {}, {}
    for f in facts:
        if f.get('broker_id', broker) != broker or f.get('period_key') is None:
            continue
        v = f['value'] if f['unit'] in ('fraction', 'days', 'crore shares', 'count') else _cr(f)
        key, r = (f['period_key'], f['metric']), int((f.get('segment') or '') in ('', 'consolidated'))
        if r >= rank.get(key, 0):
            t[key], rank[key] = v, r
    return t


def reported_quarter(t, broker, q, yield_):
    """The filed P&L of quarter q split into the model's lines, or None if q is not reported."""
    g = lambda m: t.get((q, m))
    ti = g('pl_total_income')
    if ti is None:
        return None
    mix = lambda m: t.get((q, m))
    # commodity broking counts as 0 before a broker reported it (Groww: from Q2 FY26)
    broking_share = mix('revmix_broking') or (
        mix('revmix_fo') + mix('revmix_cash') + (mix('revmix_comm') or 0.0)
        if mix('revmix_fo') is not None and mix('revmix_cash') is not None else None)
    if broking_share is None:
        raise PatInputMissing(f'{broker} {q}: no broking revenue mix')
    L = {'broking': broking_share * ti, 'total_income': ti}
    if broker == 'ANGELONE':
        book = g('avg_funding_book')                                  # Rs Cr (filed in Rs Mn)
        if book is None:
            raise PatInputMissing(f'{broker} {q}: no average client funding book')
        L['mtf'] = book * yield_ / 4
        L['treasury'] = g('pl_interest_income') - L['mtf']
        for line, m in (('depository', 'revmix_dep'), ('distribution', 'revmix_dist')):
            L[line] = (mix(m) or 0.0) * ti
        L['other'] = ti - L['broking'] - L['depository'] - L['distribution'] - g('pl_interest_income')
        L['fees_commission'] = g('pl_fee_commission_expense')
        L['impairment'] = g('pl_impairment')
        L['employee'] = g('pl_employee') + (g('pl_esop') or 0.0)
    else:
        for line, m in (('mtf', 'revmix_mtf'), ('float', 'revmix_float'), ('lending', 'revmix_plas')):
            if mix(m) is None:
                raise PatInputMissing(f'{broker} {q}: no {m}')
            L[line] = mix(m) * ti
        L['other'] = g('pl_other_income')
        L['other_operating'] = 0.0          # the residual, set below
        L['employee'] = g('pl_employee')
    L.update(finance=g('pl_finance_cost'), depreciation=g('pl_depreciation'), other_expenses=g('pl_other_expenses'),
             total_costs=g('pl_total_expenses'), pbt=g('pl_pbt'), tax=g('pl_tax'), pat=g('pl_pat'))
    L['mtf_book'] = L['mtf'] / (yield_ / 4)
    if broker == 'GROWW':   # Groww's mix is of total income: keep the lines adding up to it
        L['other_operating'] += ti - sum(L[k] for k in REVENUE_LINES['GROWW'])
    return L


# ── ADR from the engine's daily rows ─────────────────────────────────────────
class Adr:
    def __init__(self, daily, mtf_segment='mtf_gross'):
        by = defaultdict(dict)
        for r in daily:
            if r.get('revenue_cr') is not None:
                by[r['segment']][r['trade_date']] = r['revenue_cr']
        need = list(BROKING_SEGS) + [mtf_segment]
        missing = [s for s in need if not by[s]]
        if missing:
            raise PatInputMissing(f'daily ADR rows missing for {missing}')
        self.days = sorted(set(by['fo']) & set(by['cash']) & set(by[mtf_segment]))
        self.seg = {'broking': {d: sum(by[s].get(d, 0.0) for s in BROKING_SEGS) for d in self.days},
                    'cash': {d: by['cash'][d] for d in self.days},
                    'mtf': {d: by[mtf_segment][d] for d in self.days}}
        self.as_of = self.days[-1]

    def window(self, what, n):
        ds = self.days[-n:]
        return sum(self.seg[what][d] for d in ds) / len(ds)

    def in_quarter(self, what, q):
        ds = [d for d in self.days if q_of(d) == q]
        return sum(self.seg[what][d] for d in ds), len(ds)


def new_borrowing(book, prev_book, retained):
    """Borrowing needed for the MTF book: growth not covered by retained PAT (a surplus pays no interest back,
    so it stops at 0); a shrinking book repays borrowing one for one."""
    growth = book - prev_book
    return growth if growth <= 0 else max(growth - retained, 0.0)


# ── the model ────────────────────────────────────────────────────────────────
def build(broker, facts, daily, assumptions, close, shares=None, holidays=None):
    """holidays: seed/nse_holidays.json. With it, each projected quarter's days are its NSE trading days after the
    ADR date and FY28's are the sum of its quarters'; without it (old runs, vectors) the 247-day split applies."""
    A = Assume(assumptions, broker)
    y = A('pat_mtf_yield')
    t = fact_table(facts, broker)
    adr = Adr(daily)
    rules = {}                                     # (period, line) → rule text
    Q = {}                                         # period → lines
    hist = {}
    skipped = {}
    for back in range(8, 0, -1):                   # reported quarters before FY27 (for averages and same-quarter-LY)
        q = q_prev('Q1 FY 2027', back)
        try:
            r = reported_quarter(t, broker, q, y)
        except PatInputMissing as e:               # an older quarter without a full split: not used
            skipped[q] = str(e)
            continue
        if r:
            hist[q] = r
    for q in FY27_Q:
        r = reported_quarter(t, broker, q, y)
        if r:
            hist[q] = r
            Q[q] = dict(r, regime='actual')
            for k in r:
                rules[(q, k)] = 'filed'
    reported = [q for q in sorted(hist, key=lambda q: (q[-4:], q[1]))]
    last4 = reported[-4:]
    # Groww's finance cost (AB, 14 Nov 2026): its filed finance cost is not MTF debt (a Rs 4,000 Cr book borrowed at 8%
    # would cost ~Rs 80 Cr a quarter; it files ~Rs 5 Cr), so the latest filed quarter is a floor that a shrinking MTF
    # book never repays; interest on new borrowing (book growth beyond retained PAT) still adds to it
    fin_base_q = reported[-1] if broker == 'GROWW' else None
    fin_base = hist[fin_base_q]['finance'] if fin_base_q else None
    if len(last4) < 4:
        raise PatInputMissing(f'{broker}: fewer than 4 reported quarters')
    ratio = lambda num: sum(hist[q][num] for q in last4) / sum(hist[q]['broking'] for q in last4)
    fee_ratio = ratio('fees_commission') if broker == 'ANGELONE' else None
    oexp_ratio = ratio('other_expenses') if broker == 'GROWW' else None
    prev_fy = [q_prev('Q1 FY 2027', k) for k in (4, 3, 2, 1)]          # Q1..Q4 FY26
    if not all(q in hist for q in prev_fy):
        raise PatInputMissing(f'{broker}: FY26 quarters incomplete: {[q for q in prev_fy if q not in hist]}')
    other_avg = sum(hist[q]['other'] for q in last4) / 4

    asof = dt.date.fromisoformat(adr.as_of)
    proj_q = [q for q in FY27_Q if q not in Q]
    cal = Calendar(holidays) if holidays else None
    rem_q = {}                                     # projected quarter → (days after the ADR date, rule)
    if cal:   # each quarter's NSE trading days after the ADR date (AB, 25 Nov 2026)
        for q in proj_q:
            a = max(asof, q_end(q_prev(q)))
            n, off = cal.days(a, q_end(q))
            rem_q[q] = (n, f'{n} NSE trading days {(a + dt.timedelta(days=1)):%d %b %Y} – {q_end(q):%d %b %Y}: '
                           f'{weekdays(a, q_end(q))} weekdays {Calendar.why(off)}')
    else:     # FY27 trading days left (workbook 247 basis), split by weekdays
        fy_days = A('pat_fy27_trading_days')
        traded = sum(1 for d in adr.days if d >= '2026-04-01')
        left = max(fy_days - traded, 0)
        wd = {q: weekdays(max(asof, q_end(q_prev(q))), q_end(q)) for q in proj_q}
        tot_wd = sum(wd.values()) or 1
        for q in proj_q:
            rem_q[q] = (left * wd[q] / tot_wd,
                        f'{left} FY27 days left ({fy_days} − {traded} traded) × {wd[q]} of {tot_wd} weekdays')
    # start rule (AB, 10 Nov 2026): the current quarter's ADR so far; under 5 engine days, the previous full quarter
    cur = q_of(adr.as_of)
    start_q = cur if adr.in_quarter('broking', cur)[1] >= MIN_QTD_DAYS else q_prev(cur)
    n0 = adr.in_quarter('broking', start_q)[1]
    if not n0:
        raise PatInputMissing(f'{broker}: no engine days in {start_q} for the start ADR')
    adr_b, adr_m, adr_c = (adr.in_quarter(k, start_q)[0] / n0 for k in ('broking', 'mtf', 'cash'))
    if start_q == cur:
        start = f'{cur} QTD ADR'
        start_rule = f'{cur} QTD ADR: engine daily revenue ÷ {n0} days to {adr.as_of}'
    else:
        start = f'{start_q} ADR'
        start_rule = (f'{start_q} full-quarter ADR ({n0} days): {cur} has fewer than {MIN_QTD_DAYS} engine days '
                      f'to {adr.as_of}')
    # quarterly ADR growth path: the current quarter's remaining days at the start ADR, then × (1 + g) a quarter;
    # broking (and cash) at g_q, MTF at its own g_m (the broking rate when the broker has no pat_mtf_qoq_growth row)
    g_q = A('pat_adr_qoq_growth')
    g_m = A('pat_mtf_qoq_growth') if 'pat_mtf_qoq_growth' in A.rows else g_q
    # FY29's own QoQ rates (AB, 8 Dec 2026): from Q4 FY28's ADR on; without a row FY29 grows at FY28's rate
    g_q29 = A('pat_adr_qoq_growth_fy29') if 'pat_adr_qoq_growth_fy29' in A.rows else g_q
    g_m29 = A('pat_mtf_qoq_growth_fy29') if 'pat_mtf_qoq_growth_fy29' in A.rows else g_m
    first_proj = q_of(adr.as_of) if q_of(adr.as_of) in FY27_Q else None
    step = lambda q: 0 if first_proj is None else (int(q[-4:]) * 4 + int(q[1])) - (int(first_proj[-4:]) * 4 + int(first_proj[1]))
    s4 = step('Q4 FY 2028')                        # the last quarter at the FY28 rates; FY29's quarters compound on it
    # growth factor of quarter q: (1 + g)^steps to Q4 FY28 × (1 + g29)^steps after it
    gf = lambda q, g, g29: (1 + g) ** min(step(q), s4) * (1 + g29) ** max(step(q) - s4, 0)
    def gtxt(s, g, g29):                            # the factor in words, for the rules
        if not s:
            return ''
        if s <= s4:
            return f' × (1 + {g:.1%})^{s}'
        return f' × (1 + {g:.1%})^{s4} × (1 + {g29:.1%})^{s - s4}'

    tax, ret, rate = A('pat_tax_rate'), A('pat_retention'), A('pat_funding_rate')
    kit_q = {}                                     # per projected quarter: what the page's recompute needs
    # Groww employee & depreciation (AB, 13 Nov 2026): FY26 quarterly average × (1 + the average uplift of the filed
    # FY27 quarters over that average); before any FY27 quarter is filed, the assumption pat_*_growth is the uplift
    groww_cost = {}
    if broker == 'GROWW':
        filed27 = [q for q in FY27_Q if q in Q]
        for k, key in (('employee', 'pat_employee_growth'), ('depreciation', 'pat_depreciation_growth')):
            avg26 = sum(hist[x][k] for x in prev_fy) / 4
            if filed27:
                ups = [hist[q][k] / avg26 - 1 for q in filed27]
                g = sum(ups) / len(ups)
                why = (f'average uplift of {", ".join(q.replace(" FY 20", " FY") for q in filed27)} filed over it '
                       f'({", ".join(f"{u:+.1%}" for u in ups)})')
            else:
                g, why = A(key), key
            groww_cost[k] = (avg26 * (1 + g), f'FY26 quarterly average {avg26:.2f} × (1 + {g:.1%}): {why}')
    prev0 =(Q.get(q_prev(proj_q[0])) or hist[q_prev(proj_q[0])]) if proj_q else None
    for q in proj_q:
        p = Q.get(q_prev(q)) or hist[q_prev(q)]
        rem, rem_rule = rem_q[q]
        so_far = {k: adr.in_quarter(k, q) for k in ('broking', 'mtf', 'cash')}
        L = {'trading_days': so_far['broking'][1] + rem}
        f, fm = (1 + g_q) ** step(q), (1 + g_m) ** step(q)
        L['broking'] = so_far['broking'][0] + rem * adr_b * f
        L['mtf'] = so_far['mtf'][0] + rem * adr_m * fm
        cash = so_far['cash'][0] + rem * adr_c * f
        grow = f' × (1 + {g_q:.1%})^{step(q)}' if step(q) else ''
        grow_m = f' × (1 + {g_m:.1%})^{step(q)}' if step(q) else ''
        done = f'engine daily {{}} to {adr.as_of} ({so_far["broking"][1]} days) + ' if so_far['broking'][1] else ''
        rules[(q, 'broking')] = done.format('broking') + f'{rem:.1f} days × {start} {adr_b:.3f}{grow}'
        rules[(q, 'mtf')] = done.format('MTF') + f'{rem:.1f} days × {start} {adr_m:.3f}{grow_m}'
        kit_q[q] = dict(sofar_broking=so_far['broking'][0], sofar_mtf=so_far['mtf'][0], sofar_cash=so_far['cash'][0],
                        rem_days=rem, step=step(q),
                        rem_rule=rem_rule)
        if broker == 'ANGELONE':
            L['depository'] = A('pat_dep_share_of_cash') * cash
            rules[(q, 'depository')] = f'{A("pat_dep_share_of_cash"):.0%} × cash broking {cash:.1f}'
            L['distribution'] = p['distribution'] * (1 + A('pat_dist_cqgr'))
            rules[(q, 'distribution')] = f'previous quarter × (1 + {A("pat_dist_cqgr"):.0%})'
            L['treasury'] = p['treasury'] * (1 + A('pat_treasury_cqgr'))
            rules[(q, 'treasury')] = f'previous quarter × (1 + {A("pat_treasury_cqgr"):.0%})'
        else:
            for k in ('lending', 'other_operating'):
                L[k] = p[k] * (1 + A('pat_dist_cqgr'))
                rules[(q, k)] = f'previous quarter × (1 + {A("pat_dist_cqgr"):.0%})'
            L['float'] = p['float'] * L['broking'] / p['broking']
            rules[(q, 'float')] = 'previous quarter × broking growth'
        L['other'] = other_avg
        rules[(q, 'other')] = 'average of the last 4 reported quarters'
        L['total_income'] = sum(L[k] for k in REVENUE_LINES[broker])
        # costs
        L['mtf_book'] = L['mtf'] / (y / 4)
        extra = new_borrowing(L['mtf_book'], p['mtf_book'], ret * p['pat'])
        L['finance'] = max(p['finance'] + rate / 4 * extra, fin_base if fin_base is not None else 0.0)
        rules[(q, 'finance')] = (f'previous {p["finance"]:.1f} + {rate:.1%}/4 × new borrowing {extra:,.0f} (book {L["mtf_book"]:,.0f} '
                                 f'− {p["mtf_book"]:,.0f}, less {ret:.0%} of previous PAT {p["pat"]:.1f}, '
                                 + (f'not below {fin_base_q.replace(" FY 20", " FY")} filed {fin_base:.2f})' if fin_base is not None
                                    else 'not below 0)'))
        if broker == 'ANGELONE':
            L['fees_commission'] = fee_ratio * L['broking']
            rules[(q, 'fees_commission')] = f'{fee_ratio:.2%} of broking (last 4 reported quarters)'
            # employee, depreciation and other expenses (AB, 25 Nov 2026: depreciation and other expenses follow the
            # employee rule, replacing same quarter last year × growth): FY26 quarterly average × (1 + growth)
            for k, key in (('employee', 'pat_employee_growth'), ('depreciation', 'pat_depreciation_growth'),
                           ('other_expenses', 'pat_other_exp_growth')):
                avg26 = sum(hist[x][k] for x in prev_fy) / 4
                L[k] = avg26 * (1 + A(key))
                rules[(q, k)] = f'FY26 quarterly average {avg26:.2f} × (1 + {A(key):.0%})'
            L['impairment'] = sum(hist[x]['impairment'] for x in prev_fy) / 4 * (1 + A('pat_impairment_growth'))
            rules[(q, 'impairment')] = f'FY26 quarterly average × (1 + {A("pat_impairment_growth"):.0%})'
        else:
            for k in ('employee', 'depreciation'):
                L[k], rules[(q, k)] = groww_cost[k]
            L['other_expenses'] = oexp_ratio * L['broking']
            rules[(q, 'other_expenses')] = f'{oexp_ratio:.2%} of broking (last 4 reported quarters)'
        L['total_costs'] = sum(L[k] for k in COST_LINES[broker])
        L['pbt'] = L['total_income'] - L['total_costs']
        L['tax'] = tax * L['pbt']
        L['pat'] = L['pbt'] - L['tax']
        L['regime'] = 'projected'
        Q[q] = L

    # FY27 = the four quarters
    fy27 = {k: sum(Q[q][k] for q in FY27_Q) for k in REVENUE_LINES[broker] + COST_LINES[broker] +
            ('total_income', 'total_costs', 'pbt', 'tax', 'pat')}
    fy27['mtf_book'] = sum(Q[q]['mtf_book'] for q in FY27_Q) / 4
    fy27['regime'] = 'projected' if proj_q else 'actual'

    # FY28 and FY29 (AB, 8 Dec 2026: FY29 on FY28's rules): the four quarters continue the quarterly ADR growth path
    # (days split equally); each line follows the year before by the same rule and growth rates as FY28 from FY27
    def year_days(fy, fallback_key):
        """(trading days, rule) of a projected year: the sum of its quarters' NSE trading days (the year's ADR stays
        the equal-weighted average); without the calendar, the assumption."""
        if cal:
            qs = [(q, cal.days(q_end(q_prev(q)), q_end(q))) for q in (f'Q{k} FY {fy}' for k in (1, 2, 3, 4))]
            n = sum(x for _, (x, _) in qs)
            return n, ('NSE trading days ' + ' + '.join(f'{q[:2]} {x}' for q, (x, _) in qs) + f' = {n}; '
                       + '; '.join(f'{q[:2]} {Calendar.why(off)}' for q, (_, off) in qs if off))
        n = A(fallback_key)
        return n, f'{n} ({fallback_key})'

    gd, gt = A('pat_dist_growth_fy28'), A('pat_treasury_growth_fy28')

    def next_year(fy, P_, days, fin_run, fin_txt):
        """FY `fy` from the full year before it (P_): ADR on the growth path × days; the other lines as FY28 from FY27.
        fin_run / fin_txt: the previous year's finance cost run-rate the new borrowing adds to, and its words."""
        pk, ps = f'FY {fy}', f'FY{(fy - 1) % 100}'
        d, d_rule = days
        qs = [f'Q{k} FY {fy}' for k in (1, 2, 3, 4)]
        ks = [step(q) if first_proj else 0 for q in qs]
        path = sum(gf(q, g_q, g_q29) for q in qs) / 4                 # average growth factor over the year (broking)
        path_m = sum(gf(q, g_m, g_m29) for q in qs) / 4               # the same for MTF
        bY, mY = adr_b * path, adr_m * path_m
        F = {'trading_days': d, 'adr_broking': bY, 'adr_mtf': mY, 'broking': bY * d, 'mtf': mY * d}
        if ks[0] > s4:   # FY29: FY28's rate to Q4 FY28, then FY29's own
            ex = f'(1 + {g_q:.1%})^{s4} × (1 + {g_q29:.1%})^{ks[0] - s4}..^{ks[-1] - s4}'
            ex_m = f'(1 + {g_m:.1%})^{s4} × (1 + {g_m29:.1%})^{ks[0] - s4}..^{ks[-1] - s4}'
        else:
            ex = f'(1 + {g_q:.1%})^{ks[0]}..^{ks[-1]}'
            ex_m = f'(1 + {g_m:.1%})^{ks[0]}..^{ks[-1]}'
        rules[(pk, 'broking')] = f'{start} broking {adr_b:.3f} × average of {ex} = {bY:.3f} a day × {d} days'
        rules[(pk, 'mtf')] = f'{start} MTF {adr_m:.3f} × average of {ex_m} = {mY:.3f} a day × {d} days'
        rules[(pk, 'adr_broking')] = rules[(pk, 'broking')]
        rules[(pk, 'adr_mtf')] = rules[(pk, 'mtf')]
        rules[(pk, 'trading_days')] = d_rule
        if broker == 'ANGELONE':
            F['depository'] = P_['depository'] * F['broking'] / P_['broking']
            rules[(pk, 'depository')] = f'{ps} × broking growth'
            F['distribution'] = P_['distribution'] * (1 + gd)
            rules[(pk, 'distribution')] = f'{ps} × (1 + {gd:.0%})'
            F['treasury'] = P_['treasury'] * (1 + gt)
            rules[(pk, 'treasury')] = f'{ps} × (1 + {gt:.0%})'
        else:
            for k in ('lending', 'other_operating'):
                F[k] = P_[k] * (1 + gd)
                rules[(pk, k)] = f'{ps} × (1 + {gd:.0%})'
            F['float'] = P_['float'] * (1 + gt)
            rules[(pk, 'float')] = f'{ps} × (1 + {gt:.0%})'
        F['other'] = P_['other']
        rules[(pk, 'other')] = ps
        F['total_income'] = sum(F[k] for k in REVENUE_LINES[broker])
        F['mtf_book'] = F['mtf'] / y
        extra = new_borrowing(F['mtf_book'], P_['mtf_book'], ret * P_['pat'])
        why = (f'{fin_txt} + {rate:.1%} × new borrowing {extra:,.0f} (book {F["mtf_book"]:,.0f} − {P_["mtf_book"]:,.0f}, '
               f'less {ret:.0%} of {ps} PAT {P_["pat"]:.1f}')
        if fin_base is not None:   # Groww: the previous year's run-rate plus new borrowing, not below 4 × the filed floor
            F['finance'] = max(fin_run + rate * extra, 4 * fin_base)
            rules[(pk, 'finance')] = why + f'), not below 4 × {fin_base_q.replace(" FY 20", " FY")} filed {fin_base:.2f}'
        else:
            F['finance'] = max(fin_run + rate * extra, 0.0)
            rules[(pk, 'finance')] = why + ', not below 0)'
        if broker == 'ANGELONE':
            F['fees_commission'] = fee_ratio * F['broking']
            rules[(pk, 'fees_commission')] = f'{fee_ratio:.2%} of broking'
            for k, g in (('employee', 'pat_employee_growth_fy28'), ('depreciation', 'pat_depreciation_growth_fy28'),
                         ('other_expenses', 'pat_other_exp_growth_fy28'), ('impairment', 'pat_impairment_growth')):
                F[k] = P_[k] * (1 + A(g))
                rules[(pk, k)] = f'{ps} × (1 + {A(g):.0%})'
        else:
            for k, g in (('employee', 'pat_employee_growth_fy28'), ('depreciation', 'pat_depreciation_growth_fy28')):
                F[k] = P_[k] * (1 + A(g))
                rules[(pk, k)] = f'{ps} × (1 + {A(g):.0%})'
            F['other_expenses'] = oexp_ratio * F['broking']
            rules[(pk, 'other_expenses')] = f'{oexp_ratio:.2%} of broking'
        F['total_costs'] = sum(F[k] for k in COST_LINES[broker])
        F['pbt'] = F['total_income'] - F['total_costs']
        F['tax'] = tax * F['pbt']
        F['pat'] = F['pbt'] - F['tax']
        F['regime'] = 'projected'
        F['adr_consol'] = bY + mY
        rules[(pk, 'adr_consol')] = (f'FY{fy % 100} broking {bY:.3f} ({ex}) + '
                                     f'MTF {mY:.3f} ({ex_m}) = {F["adr_consol"]:.3f} a day')
        return F

    d28, d28_rule = year_days(2028, 'pat_fy28_trading_days')
    if fin_base is not None:   # Groww FY28: the Q4 FY27 run-rate × 4
        q4f = Q[FY27_Q[-1]]['finance']
        F = next_year(2028, fy27, (d28, d28_rule), 4 * q4f, f'4 × Q4 FY27 {q4f:.2f}')
    else:
        F = next_year(2028, fy27, (d28, d28_rule), fy27['finance'], f'FY27 {fy27["finance"]:.1f}')
    # FY29 days: the calendar's; without it (old vectors) FY28's assumption
    d29 = year_days(2029, 'pat_fy28_trading_days')
    F29 = next_year(2029, F, d29, F['finance'], f'FY28 {F["finance"]:.2f}' if fin_base is not None
                    else f'FY28 {F["finance"]:.1f}')
    fy27.update(adr_broking=adr_b, adr_mtf=adr_m)
    rules[('FY 2027', 'adr_broking')] = f'start: {start_rule} (broking)'
    rules[('FY 2027', 'adr_mtf')] = f'start: {start_rule} (MTF gross)'

    # FY26 = the four filed quarters (the 3-year P&L's first column)
    fy26 = {k: sum(hist[q][k] for q in prev_fy) for k in REVENUE_LINES[broker] + COST_LINES[broker] +
            ('total_income', 'total_costs', 'pbt', 'tax', 'pat')}
    fy26['mtf_book'] = sum(hist[q]['mtf_book'] for q in prev_fy) / 4
    fy26['pat_margin'] = fy26['pat'] / fy26['total_income']
    for k in fy26:
        rules[('FY 2026', k)] = 'filed: Q1–Q4 FY 2026' + (' (average)' if k == 'mtf_book' else '')
    rules[('FY 2026', 'pat_margin')] = 'filed: Q1–Q4 FY 2026, PAT ÷ total income'
    fy26['regime'] = 'actual'

    # top block of the PAT predictor: operating (broking + MTF) + treasury + the rest = total income
    tr = TREASURY[broker]
    rest = ('depository + distribution + other' if broker == 'ANGELONE'
            else 'PL + LAS + other operating + other income')
    for pk, L in (('FY 2026', fy26), ('FY 2027', fy27), ('FY 2028', F), ('FY 2029', F29)):
        L['op_revenue'] = L['broking'] + L['mtf']
        L['treasury_rev'] = L[tr]
        L['other_inc'] = L['total_income'] - L['op_revenue'] - L['treasury_rev']
        rules[(pk, 'op_revenue')] = 'broking + MTF' + (
            f' = consolidated ADR {L["adr_consol"]:.3f} × {L["trading_days"]} days' if pk in ('FY 2028', 'FY 2029') else '')
        rules[(pk, 'treasury_rev')] = LABELS[tr]
        rules[(pk, 'other_inc')] = f'total income − operating − treasury ({rest})'

    # ADR build-up: consolidated ADR (broking + MTF gross) from the current quarter through Q4 FY29
    b_q = [cur]
    while b_q[-1] != 'Q4 FY 2029' and int(b_q[-1][-4:]) <= 2029:
        b_q.append(q_prev(b_q[-1], -1))
    buildup = {q: dict(step=step(q), adr_consol=adr_b * gf(q, g_q, g_q29) + adr_m * gf(q, g_m, g_m29))
               for q in b_q if int(q[-4:]) <= 2029}
    for q, v in buildup.items():
        s = v['step']
        rules[(q, 'adr_consol')] = (f'{start} broking {adr_b:.3f}' + gtxt(s, g_q, g_q29)
                                    + f' + MTF {adr_m:.3f}' + gtxt(s, g_m, g_m29)
                                    + f' = {v["adr_consol"]:.3f}')
    a45 = adr.window('broking', 45) + adr.window('mtf', 45)

    # inputs of the page (defaults) and the constants of the recompute kit (src/engine/pat_kit.py)
    kit = dict(start_q=start_q, start_days=n0, start_rule=start_rule, adr_45dma=a45,
               adr_45dma_rule=f'mean of the last {min(45, len(adr.days))} engine days to {adr.as_of} (broking + MTF gross)',
               g=g_q, g_mtf=g_m, g_mtf_own='pat_mtf_qoq_growth' in A.rows, g29=g_q29, g_mtf29=g_m29,
               g29_own='pat_adr_qoq_growth_fy29' in A.rows, g_mtf29_own='pat_mtf_qoq_growth_fy29' in A.rows, tax=tax, retention=ret, funding_rate=rate, mtf_yield=y, fy28_days=d28, fy28_days_rule=d28_rule, fy29_days=d29[0], fy29_days_rule=d29[1], dist_growth_fy28=gd,
               treasury_growth_fy28=gt, adr_broking0=adr_b, adr_mtf0=adr_m, adr_cash0=adr_c,
               dep_share_of_cash=A('pat_dep_share_of_cash') if broker == 'ANGELONE' else None,
               fee_ratio=fee_ratio, oexp_ratio=oexp_ratio, finance_base=fin_base, finance_base_q=fin_base_q,
               quarters=kit_q, buildup=buildup,
               prev_q=q_prev(proj_q[0]) if proj_q else None,
               prev=None if prev0 is None else dict(prev0, regime=prev0.get('regime', 'actual')))
    # valuation
    shares_cr = shares if shares is not None else t.get((None, 'shares_outstanding_cr'))
    if not shares_cr:
        raise PatInputMissing(f'{broker}: shares outstanding not set')
    pe = A.pe()
    disc, today = A('pat_discount_fwd'), A('pat_discount_today')
    val = {}
    for period, L in (('FY 2027', fy27), ('FY 2028', F)):
        L['pat_margin'] = L['pat'] / L['total_income']
        eps = L['pat'] / shares_cr
        for s, x in zip(SCENARIOS, pe):
            price = x * eps
            d1 = price / (1 + disc)
            tgt = d1 / (1 + today) if period == 'FY 2028' else d1
            val[(period, s)] = dict(eps=eps, pe=x, price_fwd=price, price_disc=d1, target_today=tgt,
                                    upside=tgt / close['price'] - 1)
    kit.update(pe=pe, discount_fwd=disc, discount_today=today)
    F29['pat_margin'] = F29['pat'] / F29['total_income']      # FY29: P&L only, no valuation (the predictor is FY28's)
    return dict(broker=broker, as_of=adr.as_of, quarters=Q, fy26=fy26, fy27=fy27, fy28=F, fy29=F29, valuation=val, rules=rules,
                shares_cr=shares_cr, close=close, ratios=dict(fees_to_broking=fee_ratio, other_exp_to_broking=oexp_ratio,
                last4=last4), skipped=skipped, assumptions={k: (A(k), A.ref(k)) for k in A.rows}, kit=kit)


def _qkey(q):
    return int(q[-4:]) * 4 + int(q[1])


def kit_rows(model, run_id):
    """The ADR build-up (adr_consol, k_step) and the 'inputs' rows: the page's editable defaults (in_*), the 45-day
    reference and the constants src/engine/pat_kit.py needs to recompute the P&L from them (k_*)."""
    b, K, out = model['broker'], model['kit'], []

    def add(pk, line, value, unit, regime, rule, order, scenario=''):
        out.append(dict(run_id=run_id, broker_id=b, period_key=pk, line=line, label=LABELS[line], scenario=scenario,
                        value=float(value), unit=unit, regime=regime, rule=rule, sort_order=order))

    proj = {q for q in K['quarters']}
    for q in sorted(set(K['buildup']) | proj, key=_qkey):
        step = K['buildup'][q]['step'] if q in K['buildup'] else K['quarters'][q]['step']
        add(q, 'k_step', step, 'n', 'projected', 'quarters after the current one (the power of 1 + growth)', 1001)
        if q in K['buildup']:
            add(q, 'adr_consol', K['buildup'][q]['adr_consol'], 'Rs Cr / day', 'projected',
                model['rules'][(q, 'adr_consol')], 800)
    for pk, fy in (('FY 2028', 'fy28'), ('FY 2029', 'fy29')):
        add(pk, 'adr_consol', model[fy]['adr_consol'], 'Rs Cr / day', 'projected', model['rules'][(pk, 'adr_consol')], 800)
    def src(key):   # a value saved on the dashboard (run_pat.py overlay) names that, else its sb_assumptions row
        ref = (model['assumptions'].get(key) or (None, None))[1] or ''
        return f'{key} ({ref})' if ref.startswith('saved on the dashboard') else f'{key} (sb_assumptions)'
    add('inputs', 'adr_45dma', K['adr_45dma'], 'Rs Cr / day', 'actual', K['adr_45dma_rule'], 1000)
    add('inputs', 'in_qoq_growth', K['g'], 'fraction', 'projected', src('pat_adr_qoq_growth'), 1010)
    add('inputs', 'in_mtf_qoq_growth', K['g_mtf'], 'fraction', 'projected',
        src('pat_mtf_qoq_growth') if K['g_mtf_own'] else 'pat_adr_qoq_growth (sb_assumptions; no pat_mtf_qoq_growth row)',
        1014)
    add('inputs', 'in_qoq_growth_fy29', K['g29'], 'fraction', 'projected',
        src('pat_adr_qoq_growth_fy29') if K['g29_own'] else 'pat_adr_qoq_growth (no pat_adr_qoq_growth_fy29 row: FY29 at the FY28 rate)',
        1015)
    add('inputs', 'in_mtf_qoq_growth_fy29', K['g_mtf29'], 'fraction', 'projected',
        src('pat_mtf_qoq_growth_fy29') if K['g_mtf29_own'] else 'the FY28 MTF rate (no pat_mtf_qoq_growth_fy29 row)', 1016)
    for s, x in zip(SCENARIOS, K['pe']):
        add('inputs', 'in_pe', x, 'x', 'projected', src('pat_pe'), 1011, scenario=s)
    add('inputs', 'in_discount_fwd', K['discount_fwd'], 'fraction', 'projected', src('pat_discount_fwd'), 1012)
    add('inputs', 'in_discount_today', K['discount_today'], 'fraction', 'projected', src('pat_discount_today'), 1013)
    add('inputs', 'k_fy29_days', K['fy29_days'], 'days', 'projected', K['fy29_days_rule'], 1019)
    consts = [('k_tax', K['tax'], 'fraction', src('pat_tax_rate')),
              ('k_retention', K['retention'], 'fraction', src('pat_retention')),
              ('k_funding_rate', K['funding_rate'], 'fraction', src('pat_funding_rate')),
              ('k_mtf_yield', K['mtf_yield'], 'fraction', src('pat_mtf_yield')),
              ('k_fy28_days', K['fy28_days'], 'days', K.get('fy28_days_rule') or src('pat_fy28_trading_days')),
              ('k_dist_growth_fy28', K['dist_growth_fy28'], 'fraction', src('pat_dist_growth_fy28')),
              ('k_treasury_growth_fy28', K['treasury_growth_fy28'], 'fraction', src('pat_treasury_growth_fy28'))]
    for k, what in (('k_adr_broking0', 'broking'), ('k_adr_mtf0', 'MTF gross'), ('k_adr_cash0', 'cash broking')):
        consts.append((k, K[k[2:]], 'Rs Cr / day', f"{K['start_rule']} ({what})"))
    if b == 'ANGELONE':
        consts += [('k_dep_share_of_cash', K['dep_share_of_cash'], 'fraction', src('pat_dep_share_of_cash')),
                   ('k_fee_ratio', K['fee_ratio'], 'fraction', 'fees & commission ÷ broking, last 4 reported quarters')]
    else:
        consts.append(('k_oexp_ratio', K['oexp_ratio'], 'fraction', 'other expenses ÷ broking, last 4 reported quarters'))
        consts.append(('k_finance_base', K['finance_base'], 'Rs Cr',
                       f"{K['finance_base_q']} filed finance cost: the floor of each projected quarter (FY28: 4 ×)"))
    for i, (k, v, unit, rule) in enumerate(consts):
        add('inputs', k, v, unit, 'actual' if k.startswith(('k_adr_', 'k_fee', 'k_oexp', 'k_finance')) else 'projected', rule, 1020 + i)
    if K['prev'] is not None:
        pv = K['prev']
        prev = ['finance', 'mtf_book', 'pat', 'broking'] + (['float'] if b == 'GROWW' else [])
        for i, k in enumerate(prev):
            add('inputs', f'k_prev_{k}', pv[k], 'Rs Cr', pv['regime'], f"{K['prev_q']}: {LABELS[k]}", 1050 + i)
    for q, v in K['quarters'].items():
        for i, k in enumerate(('sofar_broking', 'sofar_mtf', 'sofar_cash')):
            add(q, f'k_{k}', v[k], 'Rs Cr', 'actual', f"engine daily revenue in {q} to {model['as_of']}", 1060 + i)
        add(q, 'k_rem_days', v['rem_days'], 'days', 'projected', v['rem_rule'], 1063)
    return out


def rows(model, run_id):
    """sb_pat_lines rows: one per (period, line, scenario)."""
    out, order = [], 0
    b = model['broker']
    lines = (('trading_days', 'adr_broking', 'adr_mtf') + REVENUE_LINES[b] + ('total_income', 'mtf_book') +
             COST_LINES[b] + ('total_costs', 'pbt', 'tax', 'pat', 'pat_margin', 'op_revenue', 'treasury_rev', 'other_inc'))
    periods = ([('FY 2026', model['fy26'])] + [(q, model['quarters'][q]) for q in FY27_Q]
               + [('FY 2027', model['fy27']), ('FY 2028', model['fy28']), ('FY 2029', model['fy29'])])
    for line in lines:
        order += 1
        for pk, L in periods:
            if line not in L or L[line] is None:
                continue
            unit = 'fraction' if line == 'pat_margin' else 'days' if line == 'trading_days' else 'Rs Cr'
            if line.startswith('adr_'):
                unit = 'Rs Cr / day'
            out.append(dict(run_id=run_id, broker_id=b, period_key=pk, line=line, label=LABELS[line], scenario='',
                            value=float(L[line]), unit=unit, regime=L['regime'], rule=model['rules'].get((pk, line)),
                            sort_order=order))
    for (pk, s), v in model['valuation'].items():
        for k, x in v.items():
            out.append(dict(run_id=run_id, broker_id=b, period_key=pk, line=k, label=LABELS[k], scenario=s, value=float(x),
                            unit={'pe': 'x', 'upside': 'fraction'}.get(k, 'Rs'), regime='projected',
                            rule=None, sort_order=900 + list(LABELS).index(k)))
    # the divisor and the price behind the valuation lines, once per valuation period
    for pk in sorted({pk for pk, _ in model['valuation']}):
        out.append(dict(run_id=run_id, broker_id=b, period_key=pk, line='shares', label=LABELS['shares'], scenario='',
                        value=float(model['shares_cr']), unit='crore shares', regime='actual',
                        rule='shares outstanding (filings)', sort_order=990))
        out.append(dict(run_id=run_id, broker_id=b, period_key=pk, line='close', label=LABELS['close'], scenario='',
                        value=float(model['close']['price']), unit='Rs', regime='actual',
                        rule=f"close on {model['close']['date']} (sb_share_prices)", sort_order=991))
    return out + kit_rows(model, run_id)
