"""Groww switch g-k (AB, 30 Nov 2026): MTF book gaps between two IR captures follow the industry book.
Run: python -m pytest tests/test_groww_gap_fill.py -q"""
import json
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from src.engine import groww, groww_bridge as B, groww_ir as IR, groww_switches as GS
from src.engine.inputs import q_of

_cache = {}


def run(sw):
    if sw not in _cache:
        _cache[sw] = B.run_switches(tuple(sw))
    return _cache[sw]


def ir_rows():
    return json.load(open(GS.IR_FIXTURE))['rows']


def with_capture(day, value_cr):
    """The fixture plus one earlier QTD capture of the MTF book (Rs Cr), keyed to `day`."""
    extra = [dict(r, snapshot_date=day, covers_through=day, value=value_cr * 10.0, fetched_at=f'{day}T14:00:00+00:00')
             for r in ir_rows() if r['metric'] == IR.M_MTF and r['is_qtd']]
    return IR.IR(ir_rows() + extra)


# ── wiring ──
def test_k_is_optional_needs_i_and_is_signed_off():
    assert 'k' in GS.EXTRA and 'k' not in GS.ORDER and GS.REQUIRES['k'] == 'i'
    with pytest.raises(GS.SwitchError, match='g-k needs g-i'):
        GS.check(set('abcdefgk'))
    from src.live import cli
    assert cli.parse(['--groww-extra', 'ki'])['groww_extra'] == 'ik'
    assert cli.SIGNED_OFF_EXTRA == 'ik'                       # AB, 30 Nov 2026: g-k signed off (November gaps only)


# ── the rule, recomputed by hand ──
def test_gap_fill_arithmetic():
    anchors = [('2026-11-16', 4026.13), ('2026-11-27', 4030.61)]
    industry = {'2026-11-16': 146722.87, '2026-11-20': 146607.39, '2026-11-27': 147500.0}
    v, how = IR.gap_fill(anchors, industry, '2026-11-20')
    sa, sb = 4026.13 / 146722.87, 4030.61 / 147500.0
    assert how == 'gap_industry'
    assert v == pytest.approx((sa + (sb - sa) * 4 / 11) * 146607.39, rel=1e-12)
    assert IR.gap_fill(anchors, industry, '2026-11-16') is None            # an anchor is not a gap
    assert IR.gap_fill(anchors, industry, '2026-11-30') is None            # after the last capture: not bracketed


def test_gap_fill_uses_the_last_industry_day_at_a_non_trading_anchor_and_falls_back_to_linear():
    anchors = [('2026-11-16', 4000.0), ('2026-11-28', 4100.0)]                # 28 Nov is a Saturday capture
    industry = {'2026-11-16': 100000.0, '2026-11-26': 101000.0, '2026-11-27': 102000.0}
    v, how = IR.gap_fill(anchors, industry, '2026-11-26')
    sa, sb = 4000.0 / 100000.0, 4100.0 / 102000.0                           # 28 Nov reads 27 Nov's industry book
    assert how == 'gap_industry' and v == pytest.approx((sa + (sb - sa) * 10 / 12) * 101000.0)
    v, how = IR.gap_fill(anchors, industry, '2026-11-25')                    # no industry book that day
    assert how == 'gap_linear' and v == pytest.approx(4000.0 + 100.0 * 9 / 12)


def test_path_without_industry_is_g_i_unchanged():
    ir = with_capture('2026-10-15', 4200.0)
    days = ['2026-10-14', '2026-10-15', '2026-10-20', '2026-10-30', '2026-08-14']
    assert IR.own_book_path(ir, days) == IR.own_book_path(ir, days, industry=None)
    assert IR.own_book_path(ir, days)['2026-10-20'] == (pytest.approx(4084.8931), 'latest')


def test_path_with_industry_fills_only_bracketed_open_quarter_days():
    ir = with_capture('2026-10-15', 4200.0)
    ind = {d: 100000.0 + i * 100 for i, d in enumerate(['2026-09-30', '2026-10-01', '2026-10-14', '2026-10-15',
                                                         '2026-10-20', '2026-10-30'])}
    path = IR.own_book_path(ir, ['2026-10-01', '2026-10-15', '2026-10-20', '2026-10-30', '2026-08-14'], industry=ind)
    assert path['2026-10-15'] == (pytest.approx(4200.0), 'archived')
    assert path['2026-10-30'] == (pytest.approx(4084.8931), 'archived')
    assert path['2026-10-20'][1] == 'gap_industry'
    assert path['2026-10-01'] == (pytest.approx(4084.8931), 'latest')     # before the first capture: no quarter-end anchor
    assert path['2026-08-14'][1] == 'interpolated'                          # closed quarters: as g-i
    sa, sb = 4200.0 / ind['2026-10-15'], 4084.8931 / ind['2026-10-30']
    assert path['2026-10-20'][0] == pytest.approx((sa + (sb - sa) * 5 / 15) * ind['2026-10-20'])


# ── the engine ──
def test_k_changes_only_mtf_on_gap_days_and_keeps_reported_quarters():
    from src.engine import parity_groww as PG
    ir = with_capture('2026-10-15', 4200.0)                                 # captures on 15 Oct and 30 Oct
    snap = json.load(open(PG.GROWW_SNAPSHOT))
    G = lambda sw: groww.GrowwInputs(snap, tuple(sw), GS.load_reviewed(), ir, IR.Turnover.from_fixture(GS.EXCHANGE_FIXTURE))
    I = B.run_switches(tuple('abcdefgh'))[0]                              # fresh inputs, not the shared cache
    r_i, r_k = groww.run(I, G('abcdefgi')), groww.run(I, G('abcdefgik'))
    for seg in ('fo', 'cash', 'comm'):
        assert r_i['daily'][seg] == r_k['daily'][seg]
    a, b = r_i['daily']['mtf'], r_k['daily']['mtf']
    assert set(a) == set(b)
    moved = {d for d in a if a[d] != b[d]}
    assert moved and all('2026-10-15' < d < '2026-10-30' for d in moved)   # only between the two captures
    industry = I.series('mtf_industry', 'book_cr')
    assert all(b[d]['book_basis'] == ('gap_industry' if d in industry else 'gap_linear') for d in moved)
    assert all(a[d]['book_basis'] == 'latest' for d in moved)
    assert b['2026-10-01']['book_basis'] == 'latest'                        # October before the first capture: unchanged


def test_k_on_the_fixture_alone_changes_nothing():
    """The fixture has one capture (30 Oct): no day is between two captures, so g-k is a no-op there."""
    assert run('abcdefgi')[2]['daily'] == run('abcdefgik')[2]['daily']


def test_live_bridge_report_lists_the_moved_days_and_cells():
    from src.live.groww_live_bridge import bridge_md
    from src.engine import parity_groww as PG
    ir = with_capture('2026-10-15', 4200.0)
    snap = json.load(open(PG.GROWW_SNAPSHOT))
    I = B.run_switches(tuple('abcdefgh'))[0]                              # fresh inputs, not the shared cache
    out = []
    for sw in ('abcdefgi', 'abcdefgik'):
        G = groww.GrowwInputs(snap, tuple(sw), GS.load_reviewed(), ir, IR.Turnover.from_fixture(GS.EXCHANGE_FIXTURE))
        r = groww.run(I, G)
        out.append(dict(daily=r['daily'], rows=B.live_period_rows(I, G, r)))
    md = bridge_md('2026-10-30', '2026-10-31', out[0], out[1], 'i', 'ik')
    gap_days = re.findall(r'^\| (2026-10-\d\d) \| latest \| gap_', md, re.M)
    assert gap_days and all('2026-10-15' < d < '2026-10-30' for d in gap_days) and 'Q3 FY 2027' in md
    assert 'F&O, cash and commodity daily rows unchanged: yes' in md
