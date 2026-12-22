"""PAT predictor recompute kit (src/engine/pat_kit.py): from the published rows alone it reproduces build() / rows()
at the defaults and at other QoQ growth rates, the top block adds up to total income, and the start rule takes the
current quarter's QTD ADR (the previous full quarter under 5 engine days). Inputs as tests/test_pat.py, with a
daily series that moves from day to day so the quarter-to-date and the 45-day figures differ."""
import datetime as dt
import json
import math
import unittest
from pathlib import Path

from src.engine import pat as P
from src.engine import pat_kit as K

ROOT = Path(__file__).resolve().parents[1]
HAVE_EXTRACTS = (ROOT / 'out/pat/facts_angel_pl.json').exists() and (ROOT / 'out/pat/facts_groww_pl.json').exists()
TOL = 1e-6


def moving_daily(start='2026-04-01', end='2026-11-03'):
    rows, d, i = [], dt.date.fromisoformat(start), 0
    while d <= dt.date.fromisoformat(end):
        if d.weekday() < 5:
            iso, w = d.isoformat(), 1 + 0.15 * math.sin(i / 7) + 0.002 * i
            rows += [dict(trade_date=iso, segment='fo', revenue_cr=12.0 * w, regime='actual'),
                     dict(trade_date=iso, segment='cash', revenue_cr=2.0 * w ** 0.5, regime='actual'),
                     dict(trade_date=iso, segment='comm', revenue_cr=1.0, regime='actual'),
                     dict(trade_date=iso, segment='mtf_gross', revenue_cr=4.7 + 0.01 * i, regime='actual')]
            i += 1
        d += dt.timedelta(days=1)
    return rows


def key(r):
    return (r['period_key'], r['line'], r['scenario'])


def model_lines(rows):
    """The published lines the page recomputes or shows (not the inputs / kit rows)."""
    return {key(r): r['value'] for r in rows if r['period_key'] != 'inputs' and not r['line'].startswith(('k_', 'in_'))}


@unittest.skipUnless(HAVE_EXTRACTS, 'run python3 -m src.extract.pl_angel / pl_groww first')
class TestPatKit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        os.chdir(ROOT)
        from run_pat import local_facts
        cls.assume = json.load(open(ROOT / 'seed/pat_assumptions.json'))['assumptions']
        cls.facts = {b: local_facts(b) for b in ('ANGELONE', 'GROWW')}
        cls.m = {b: cls.build(b) for b in cls.facts}

    @classmethod
    def build(cls, b, daily=None, holidays=None, **override):
        facts = cls.facts[b]
        shares = next(f['value'] for f in facts if f['metric'] == 'shares_outstanding_cr')
        assume = cls.assume + [dict(broker_id=b, key=k, value=v, value_text='20,25,30' if k == 'pat_pe' else None)
                               for k, v in override.items()]
        return P.build(b, facts, daily or moving_daily(), assume, dict(price=300.0, date='2026-11-04'), shares,
                       holidays=holidays)

    @classmethod
    def own29(cls, b):
        """The broker's own FY29 rates (g29, gm29) in seed/pat_assumptions.json; None = FY29 at the FY28 rate."""
        A = P.Assume(cls.assume, b)
        return tuple(A(k) if k in A.rows else None for k in ('pat_adr_qoq_growth_fy29', 'pat_mtf_qoq_growth_fy29'))

    def check_same(self, got, rows, msg):
        want = model_lines(rows)
        self.assertEqual(set(got), set(want), msg)
        for k, v in want.items():
            self.assertAlmostEqual(got[k], v, delta=TOL, msg=(msg, k))

    def test_defaults_reproduce_published(self):
        for b, m in self.m.items():
            rows = P.rows(m, 'run-x')
            kit = K.kit_from_rows(rows)
            self.assertEqual(kit['broker'], b)
            d = kit['defaults']
            self.check_same(K.recompute(kit, d['g'], d['pe'], d['disc'], d['today'], d['gm'], *self.own29(b)), rows, b)

    def test_other_growth_equals_rebuild(self):
        for b, m in self.m.items():
            kit = K.kit_from_rows(P.rows(m, 'run-x'))
            d = kit['defaults']
            for dg in (-0.01, 0.01):
                g = d['g'] + dg                      # broking only: MTF stays at its published rate
                rows = P.rows(self.build(b, pat_adr_qoq_growth=g, pat_mtf_qoq_growth=d['gm']), 'run-x')
                self.check_same(K.recompute(kit, g, d['pe'], d['disc'], d['today'], d['gm'], *self.own29(b)), rows, (b, g))

    def test_separate_mtf_growth_equals_rebuild(self):
        """Broking and MTF at their own QoQ growth (AB, 13 Nov 2026): recompute(g, gm) = build() with
        pat_adr_qoq_growth = g and pat_mtf_qoq_growth = gm; MTF moves, broking does not."""
        for b, m in self.m.items():
            kit = K.kit_from_rows(P.rows(m, 'run-x'))
            d = kit['defaults']
            if b == 'ANGELONE':                      # no pat_mtf_qoq_growth row: MTF at the broking rate
                self.assertAlmostEqual(d['gm'], d['g'], delta=1e-12)
            else:                                    # Groww's own row (seed/pat_assumptions.json)
                self.assertAlmostEqual(d['gm'], 0.12, delta=1e-12)
            for gm in (0.0, 0.07):
                rebuilt = self.build(b, pat_mtf_qoq_growth=gm)
                rows = P.rows(rebuilt, 'run-x')
                got = K.recompute(kit, d['g'], d['pe'], d['disc'], d['today'], gm, *self.own29(b))
                self.check_same(got, rows, (b, gm))
                self.assertAlmostEqual(K.kit_from_rows(rows)['defaults']['gm'], gm, delta=1e-12)
                self.assertAlmostEqual(got[('FY 2028', 'broking', '')], m['fy28']['broking'], delta=TOL)
                self.assertGreater(abs(got[('FY 2028', 'mtf', '')] - m['fy28']['mtf']), 1.0)
                q4 = {key(r): r['value'] for r in rows}
                self.assertAlmostEqual(q4[('FY 2028', 'adr_mtf', '')] / m['kit']['adr_mtf0'],
                                       sum((1 + gm) ** k for k in (2, 3, 4, 5)) / 4, delta=1e-9)

    def test_other_pe_and_discounts_equal_rebuild(self):
        for b, m in self.m.items():
            kit = K.kit_from_rows(P.rows(m, 'run-x'))
            rebuilt = self.build(b, pat_discount_fwd=0.15, pat_discount_today=0.08, pat_pe=None)  # P/E 20,25,30
            self.assertEqual(rebuilt['kit']['pe'], [20.0, 25.0, 30.0])
            rows = P.rows(rebuilt, 'run-x')
            self.check_same(K.recompute(kit, kit['defaults']['g'], [20.0, 25.0, 30.0], 0.15, 0.08,
                                        kit['defaults']['gm'], *self.own29(b)), rows, b)

    def test_top_block_adds_up(self):
        for b, m in self.m.items():
            v = {key(r): r['value'] for r in P.rows(m, 'run-x')}
            for pk in ('FY 2026', 'FY 2027', 'FY 2028'):
                parts = sum(v[(pk, k, '')] for k in ('op_revenue', 'treasury_rev', 'other_inc'))
                self.assertAlmostEqual(parts, v[(pk, 'total_income', '')], delta=TOL, msg=(b, pk))
                self.assertAlmostEqual(v[(pk, 'op_revenue', '')], v[(pk, 'broking', '')] + v[(pk, 'mtf', '')], delta=TOL)
            self.assertAlmostEqual(v[('FY 2028', 'op_revenue', '')],
                                   v[('FY 2028', 'adr_consol', '')] * v[('FY 2028', 'trading_days', '')], delta=TOL, msg=b)

    def test_start_rule_qtd(self):
        """b0 + m0 = the current quarter's QTD consolidated ADR = the build-up's first quarter (step 0)."""
        daily = moving_daily()
        q3 = [r for r in daily if r['trade_date'] >= '2026-10-01']
        n = len({r['trade_date'] for r in q3})
        want = sum(r['revenue_cr'] for r in q3) / n          # (fo + cash + comm) + mtf_gross, per day
        for b, m in self.m.items():
            v = {key(r): r for r in P.rows(m, 'run-x')}
            self.assertAlmostEqual(v[('Q3 FY 2027', 'adr_consol', '')]['value'], want, delta=TOL)
            self.assertEqual(v[('Q3 FY 2027', 'k_step', '')]['value'], 0)
            self.assertEqual(v[('Q4 FY 2028', 'k_step', '')]['value'], 5)
            self.assertIn('Q3 FY 2027 QTD ADR', v[('inputs', 'k_adr_broking0', '')]['rule'])
            self.assertIn('Q3 FY 2027 QTD ADR', v[('Q3 FY 2027', 'broking', '')]['rule'])
            self.assertTrue(all(r['sort_order'] >= 1000 for r in v.values()
                                if r['line'].startswith(('k_', 'in_')) or r['line'] == 'adr_45dma'))
            self.assertEqual(len(v), len(P.rows(m, 'run-x')))     # the primary key holds

    def test_start_rule_falls_back_under_5_days(self):
        """2 engine days into Q3 FY27 (1-2 Oct 2026): the start is Q2 FY27's full-quarter ADR."""
        daily = moving_daily(end='2026-10-02')
        q2 = [r for r in daily if '2026-07-01' <= r['trade_date'] <= '2026-09-30']
        n = len({r['trade_date'] for r in q2})
        for b in self.facts:
            m = self.build(b, daily=daily)
            self.assertAlmostEqual(m['fy27']['adr_broking'],
                                   sum(r['revenue_cr'] for r in q2 if r['segment'] in ('fo', 'cash', 'comm')) / n, delta=1e-9)
            self.assertAlmostEqual(m['fy27']['adr_mtf'], sum(r['revenue_cr'] for r in q2 if r['segment'] == 'mtf_gross') / n,
                                   delta=1e-9)
            rows = P.rows(m, 'run-x')
            self.assertIn('fewer than 5 engine days', {key(r): r for r in rows}[('inputs', 'k_adr_broking0', '')]['rule'])
            kit = K.kit_from_rows(rows)
            d = kit['defaults']
            self.check_same(K.recompute(kit, d['g'], d['pe'], d['disc'], d['today'], d['gm'], *self.own29(b)), rows, (b, 'fallback'))

    def test_groww_finance_floor(self):
        """AB, 14 Nov 2026: Groww's finance cost never falls below its latest filed quarter (Q2 FY27, 4.71), and FY28
        is 4 × Q4 FY27 plus new borrowing, not below 4 × 4.71. A shrinking MTF book (a low MTF ADR) used to repay it
        towards 0; a growing one beyond retained PAT still adds 8%/4 of the new borrowing. Angel One has no floor."""
        low = [dict(r, revenue_cr=2.0) if r['segment'] == 'mtf_gross' else r for r in moving_daily()]
        m = self.build('GROWW', daily=low)
        for q in ('Q3 FY 2027', 'Q4 FY 2027'):
            self.assertAlmostEqual(m['quarters'][q]['finance'], 4.71, places=6, msg=q)
        self.assertAlmostEqual(m['fy28']['finance'], 4 * 4.71, places=6)
        rows = P.rows(m, 'run-x')
        kit = K.kit_from_rows(rows)
        self.assertAlmostEqual(kit['inputs']['k_finance_base'], 4.71)
        d = kit['defaults']
        self.check_same(K.recompute(kit, d['g'], d['pe'], d['disc'], d['today'], d['gm'], *self.own29('GROWW')), rows, 'GROWW low MTF')
        # the growth path (moving_daily's MTF is about twice Groww's): above the floor, by the borrowing rule
        hi = self.m['GROWW']
        self.assertGreater(hi['quarters']['Q3 FY 2027']['finance'], 4.71)
        self.assertNotIn('k_finance_base', K.kit_from_rows(P.rows(self.m['ANGELONE'], 'run-x'))['inputs'])


    def test_nse_calendar_reproduces_and_rebuilds(self):
        """AB, 25 Nov 2026: with the NSE holiday calendar the page's recompute (k_rem_days, k_fy28_days as published)
        still equals the engine, at the published growth and at another one."""
        cal = json.load(open(ROOT / 'seed/nse_holidays.json'))
        for b in self.facts:
            m = self.build(b, holidays=cal)
            self.assertEqual(m['fy28']['trading_days'], 254, b)
            rows = P.rows(m, 'run-x')
            kit = K.kit_from_rows(rows)
            self.assertIn('NSE trading days', {key(r): r for r in rows}[('inputs', 'k_fy28_days', '')]['rule'])
            d = kit['defaults']
            self.check_same(K.recompute(kit, d['g'], d['pe'], d['disc'], d['today'], d['gm'], *self.own29(b)), rows, (b, 'calendar'))
            g = d['g'] + 0.01
            rebuilt = P.rows(self.build(b, holidays=cal, pat_adr_qoq_growth=g, pat_mtf_qoq_growth=d['gm']), 'run-x')
            self.check_same(K.recompute(kit, g, d['pe'], d['disc'], d['today'], d['gm'], *self.own29(b)), rebuilt, (b, 'calendar', g))


    def test_fy29_follows_fy28(self):
        """AB, 8 Dec 2026: FY29 continues the ADR growth path four more quarters (days from the NSE calendar, to March
        2029) and takes every other line from FY28 by FY28's own rule and growth rates; the kit recomputes it from the
        published rows, and a run published before FY29 (no k_fy29_days) still reproduces without it."""
        cal = json.load(open(ROOT / 'seed/nse_holidays.json'))
        A = lambda b, k: P.Assume(self.assume, b)(k)
        for b in self.facts:
            m = self.build(b, holidays=cal)
            f28, f29 = m['fy28'], m['fy29']
            self.assertEqual(f29['trading_days'], 243, b)
            st = [m['kit']['buildup'][f'Q{k} FY 2029']['step'] for k in (1, 2, 3, 4)]
            self.assertEqual(st, [m['kit']['buildup']['Q4 FY 2028']['step'] + k for k in (1, 2, 3, 4)], b)
            self.assertAlmostEqual(f29['broking'], m['kit']['adr_broking0'] * sum((1 + m['kit']['g']) ** k for k in st) / 4 * 243,
                                   delta=TOL, msg=b)
            self.assertAlmostEqual(f29['adr_consol'], sum(m['kit']['buildup'][f'Q{k} FY 2029']['adr_consol'] for k in (1, 2, 3, 4)) / 4,
                                   delta=TOL, msg=b)
            self.assertAlmostEqual(f29['employee'], f28['employee'] * (1 + A(b, 'pat_employee_growth_fy28')), delta=TOL, msg=b)
            self.assertAlmostEqual(f29['other'], f28['other'], delta=TOL, msg=b)
            tr = 'treasury' if b == 'ANGELONE' else 'float'
            self.assertAlmostEqual(f29[tr], f28[tr] * (1 + A(b, 'pat_treasury_growth_fy28')), delta=TOL, msg=b)
            self.assertAlmostEqual(f29['op_revenue'], f29['adr_consol'] * 243, delta=TOL, msg=b)
            if b == 'GROWW':
                self.assertGreaterEqual(f29['finance'], 4 * 4.71 - TOL)
            rows = P.rows(m, 'run-x')
            # FY29's valuation (AB, 8 Dec 2026): FY29 PAT × the same P/E, ÷ (1 + d)² to FY27, then ÷ (1 + today)
            d_, t_ = A(b, 'pat_discount_fwd'), A(b, 'pat_discount_today')
            for s, x in zip(P.SCENARIOS, m['kit']['pe']):
                v = m['valuation'][('FY 2029', s)]
                self.assertAlmostEqual(v['eps'], f29['pat'] / m['shares_cr'], delta=TOL, msg=b)
                self.assertAlmostEqual(v['price_disc'], x * v['eps'] / (1 + d_) ** 2, delta=TOL, msg=b)
                self.assertAlmostEqual(v['target_today'], v['price_disc'] / (1 + t_), delta=TOL, msg=b)
                v28 = m['valuation'][('FY 2028', s)]
                self.assertAlmostEqual(v28['target_today'], x * v28['eps'] / (1 + d_) / (1 + t_), delta=TOL, msg=b)
            kit = K.kit_from_rows(rows)
            d = kit['defaults']
            self.check_same(K.recompute(kit, d['g'], d['pe'], d['disc'], d['today'], d['gm'], *self.own29(b)), rows, (b, 'FY29'))
            old = [r for r in rows if 'FY 2029' not in r['period_key'] and r['line'] != 'k_fy29_days']
            self.check_same(K.recompute(K.kit_from_rows(old), d['g'], d['pe'], d['disc'], d['today'], d['gm'], *self.own29(b)), old, (b, 'pre-FY29 run'))

    def test_fy29_own_growth_equals_rebuild(self):
        """AB, 8 Dec 2026: FY29 has its own broking and MTF QoQ rates, compounding from Q4 FY28's ADR. Without the rows
        (Angel One; Groww's broking) they are FY28's (published as the defaults); with them, recompute at those rates equals a rebuild, and nothing
        up to FY28 moves."""
        cal = json.load(open(ROOT / 'seed/nse_holidays.json'))
        for b in self.facts:
            m = self.build(b, holidays=cal)
            rows = P.rows(m, 'run-x')
            kit = K.kit_from_rows(rows)
            d = kit['defaults']
            self.assertEqual((d['g29'], d['gm29']), tuple(o if o is not None else x for o, x in zip(self.own29(b), (d['g'], d['gm']))), b)
            g29, gm29 = 0.02, 0.05
            rebuilt_m = self.build(b, holidays=cal, pat_adr_qoq_growth=d['g'], pat_mtf_qoq_growth=d['gm'],
                                   pat_adr_qoq_growth_fy29=g29, pat_mtf_qoq_growth_fy29=gm29)
            rebuilt = P.rows(rebuilt_m, 'run-x')
            got = K.recompute(kit, d['g'], d['pe'], d['disc'], d['today'], d['gm'], g29, gm29)
            self.check_same(got, rebuilt, (b, 'FY29 rates'))
            base = model_lines(rows)
            for k, v in model_lines(rebuilt).items():
                if 'FY 2029' not in k[0]:
                    self.assertAlmostEqual(v, base[k], delta=TOL, msg=(b, k))
            s4 = m['kit']['buildup']['Q4 FY 2028']
            q1 = rebuilt_m['kit']['buildup']['Q1 FY 2029']['adr_consol']
            self.assertAlmostEqual(q1, m['kit']['adr_broking0'] * (1 + d['g']) ** s4['step'] * (1 + g29)
                                   + m['kit']['adr_mtf0'] * (1 + d['gm']) ** s4['step'] * (1 + gm29), delta=TOL, msg=b)
            self.assertIn('pat_adr_qoq_growth_fy29 (sb_assumptions)',
                          {key(r): r for r in rebuilt}[('inputs', 'in_qoq_growth_fy29', '')]['rule'])

if __name__ == '__main__':
    unittest.main()
