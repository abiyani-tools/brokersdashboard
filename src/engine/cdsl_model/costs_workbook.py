"""Costs, workbook mode (the default until AB signs off `costs_v2`): 9_PL_Model rows 36-39 and 9a levers.

Formula in words
  Employee (36), IT (37), other admin (39) = same quarter last year x (1 + lever of that FY block).
  SEBI / IPF (38) = ratio x operating revenue (row 31; excludes other income).
  Lever columns on 9a: B = H2FY27 (Q3, Q4 FY27), C = FY28, D = FY29, E = FY30.
  Employee B41 = (L36+M36)/(H36+I36)-1 (H1FY27 vs H1FY26), then minus a typed 5 pp taper per year;
  IT B42 likewise with its own taper; other admin B43 held flat (C43 = B43, D43 = B43, E43 = D43).
  SEBI/IPF ratio B29 = sum(J38:M38)/sum(J31:M31); tax rate B30 = sum(J46:M46)/sum(J45:M45).

Workbook cells reproduced: 9a B29, B30, B41:E43; rows 36-39 for N..AA.

Parity quirks
  QUIRK_COST_FIXED_WINDOWS   B29, B30 fixed to J:M (Q3FY26..Q2FY27); B41:B43 fixed to H1FY27 vs H1FY26.
                             None of them rolls when Q3FY27 becomes an actual.
  QUIRK_COST_BLOCK_COLUMNS   the lever column is wired by FY block ($B N:O, $C P:S, $D T:W, $E X:AA); no rule for FY31.
  QUIRK_ADMIN_FLAT           other admin growth is held flat across FY28..FY30.
  QUIRK_SEBI_ON_OPREV        row 38 base is operating revenue (row 31), not total income.
"""
from __future__ import annotations

from .periods import QUARTERS, N_ACTUAL, fy_of

BLOCK_OF_FY = {'FY27': 'H2FY27', 'FY28': 'FY28', 'FY29': 'FY29', 'FY30': 'FY30'}


def levers(inputs, actual, overrides=None):
    """actual = {row: {qkey: value}} for the typed actual quarters (36, 37, 39, 31, 38, 45, 46)."""
    ov = overrides or {}

    def ssum(row, qs):
        return sum(actual[row][q] for q in qs)
    h1_27, h1_26 = ('Q1FY27', 'Q2FY27'), ('Q1FY26', 'Q2FY26')
    last4 = ('Q3FY26', 'Q4FY26', 'Q1FY27', 'Q2FY27')
    L = {}
    L['sebi_ipf_ratio'] = ov.get('sebi_ipf_ratio', sum(actual[38][q] for q in last4) / sum(actual[31][q] for q in last4))
    L['tax_rate'] = ov.get('tax_rate', sum(actual[46][q] for q in last4) / sum(actual[45][q] for q in last4))
    L['shares_cr'] = ov.get('shares_cr', inputs['shares_cr'])
    L['taper_employee_pp'] = ov.get('taper_employee_pp', inputs['taper_employee_pp'])
    L['taper_it_pp'] = ov.get('taper_it_pp', inputs['taper_it_pp'])
    e0 = ssum(36, h1_27) / ssum(36, h1_26) - 1
    i0 = ssum(37, h1_27) / ssum(37, h1_26) - 1
    a0 = ssum(39, h1_27) / ssum(39, h1_26) - 1
    emp = {'H2FY27': ov.get('employee_growth', {}).get('H2FY27', e0)}
    it = {'H2FY27': ov.get('it_growth', {}).get('H2FY27', i0)}
    adm = {'H2FY27': ov.get('admin_growth', {}).get('H2FY27', a0)}
    prev = 'H2FY27'
    for blk in ('FY28', 'FY29', 'FY30'):
        emp[blk] = ov.get('employee_growth', {}).get(blk, emp[prev] - L['taper_employee_pp'])
        it[blk] = ov.get('it_growth', {}).get(blk, it[prev] - L['taper_it_pp'])
        adm[blk] = ov.get('admin_growth', {}).get(blk, adm[prev] if blk != 'FY29' else adm['H2FY27'])
        prev = blk
    L['employee_growth'], L['it_growth'], L['admin_growth'] = emp, it, adm
    return L


def cost_rows(L, rows, qkey):
    """Rows 36, 37, 39 for an estimate quarter (base = same quarter last year, already in `rows`)."""
    i = QUARTERS.index(qkey)
    base = QUARTERS[i - 4]
    blk = BLOCK_OF_FY[fy_of(qkey)]
    return {36: rows[36][base] * (1 + L['employee_growth'][blk]),
            37: rows[37][base] * (1 + L['it_growth'][blk]),
            39: rows[39][base] * (1 + L['admin_growth'][blk])}
