"""Every CDSL model lever as an assumption row: out/cdsl/assumptions_load.sql (nothing is written to a database here).

    python3 seed/build_cdsl_assumptions_sql.py

NOT APPLIED; needs migrations/20261204_sb_cdsl_tables.sql first. Values are the workbook's (src.engine.cdsl_model
default_levers on the 4 Dec 2026 fixture), set_by 'workbook', effective_from and set_on 2026-12-04. The rationale names the
workbook cell and the rule that produces the value. A dict lever is one row per key ('employee_growth.FY28'), a list one row
per position ('ipo_seasonality.Q1'). Upsert on (key, effective_from).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
from cdsl_sql_util import FIXTURE, OUT, lit, load_json, write  # noqa: E402
from src.engine import cdsl_model as CM  # noqa: E402
from src.live.cdsl_model_publish import stable_float  # noqa: E402

EFFECTIVE = '2026-12-04'
# lever -> (workbook cell, unit, rule). Cells and rules are those of src/engine/cdsl_model/levers.py and the module docstrings.
META = {
    'a': ('9a_PL_Drivers!B7', 'QoQ growth', 'INTERCEPT of holder growth QoQ on the Nifty 500 return to the prior quarter-end, 19 quarters from Mar-22'),
    'b': ('9a_PL_Drivers!B8', 'x', 'SLOPE of the same regression'),
    'r2': ('9a_PL_Drivers!B9', 'ratio', 'R-squared of the same regression'),
    'n_regression_points': ('9a_PL_Drivers!B9', 'count', 'Quarters in the regression (8a rows 8-50, date gate Mar-22)'),
    'share': ('9a_PL_Drivers!B10', 'fraction', 'CDSL share of demat accounts, held at the FY27-to-date average of monthly CDSL / (CDSL + NSDL)'),
    'k': ('9a_PL_Drivers!B11', 'x', 'Multiplier k = billed folios / (market holders x CDSL share), held at the FY26 calibration'),
    'k_growth': ('9a_PL_Drivers!B12', 'fraction a year', "Applied from the FY28 bill; default = last year's growth in k, k FY26 / k FY25 - 1"),
    'tariff': ('9a_PL_Drivers!B14', 'Rs per folio', 'SEBI tariff'),
    'residual': ('9a_PL_Drivers!B15', 'Rs cr a year', 'AIC residual (unlisted issuers, slab minimums, other), held at the FY27 run-rate'),
    'billed_folios_fy27': ('9a_PL_Drivers!B16', 'cr', 'FY27 billed folios, as disclosed'),
    'nifty_view': ('9_PL_Model!N10:AA10', 'QoQ growth', 'AB view of the Nifty 500 return per projected quarter (yellow cells), applied to the Nifty 500 because the holder equation is fitted on it'),
    'online_growth_h2fy27': ('11_Online_Data!B7', 'fraction a year', 'Industry demat accounts growth Mar-26 / Mar-25 (CDSL + NSDL)'),
    'online_taper': ('11_Online_Data!B8', 'fraction', 'Typed taper of account growth per year'),
    'online_growth_fy28': ('11_Online_Data!B9', 'fraction a year', 'H2FY27 growth less one taper'),
    'online_growth_fy29': ('11_Online_Data!B10', 'fraction a year', 'FY28 growth less one taper'),
    'online_growth_fy30': ('11_Online_Data!B11', 'fraction a year', 'FY29 growth less one taper'),
    'online_base': ('11_Online_Data!B12', 'Rs cr', 'INTERCEPT of reported online income on net new industry accounts (rows 34-42)'),
    'online_slope': ('11_Online_Data!B13', 'Rs cr per lakh accounts', 'SLOPE of the same regression'),
    'txn_nowcast_avg_session': ('9a_PL_Drivers!B22', 'Rs cr per session', '(quarter-to-date model revenue - Muhurat session) / regular sessions done'),
    'txn_q3fy27_nowcast': ('9a_PL_Drivers!B24', 'Rs cr', 'Quarter to date + average per session x sessions left'),
    'txn_rs_per_debit': ('12_Txn_Charges!B7', 'Rs per debit', 'CDSL transaction tariff'),
    'txn_drift_raw': ('12_Txn_Charges!B8', 'fraction', 'Average YoY change in debits per account over the last 4 quarters of history (H30:H33)'),
    'txn_drift': ('12_Txn_Charges!B9', 'fraction', 'Raw drift divided by the typed divisor'),
    'ipo_growth_fy27': ('10_IPO_CA!C112', 'fraction', '3-year CAGR of main-board IPO counts, FY23 to FY26'),
    'ipo_growth_after': ('10_IPO_CA!C113', 'fraction', '4-year CAGR of main-board IPO counts, FY22 to FY26'),
    'ipo_base': ('10_IPO_CA!C63', 'Rs cr', 'INTERCEPT of IPO / CA revenue (ex demerger fees) on IPOs x CDSL accounts / 1000, 14 quarters'),
    'ipo_slope': ('10_IPO_CA!C64', 'Rs cr', 'SLOPE of the same regression'),
    'ipo_seasonality': ('10_IPO_CA!B12:B15', 'fraction', 'Share of FY24-FY26 main-board IPOs listed in Q1..Q4'),
    'ipo_fee_per_record': ('10_IPO_CA!B7:B18 (fee per record block)', 'Rs per record', 'Corporate-action fee per holder record, used for demerger fees'),
    'ipo_h1_actual': ('10_IPO_CA!B7:B18 (H1 count block)', 'count', 'Main-board IPOs actually listed in H1 FY27 (Q1 + Q2), from SUMIFS over the monthly list'),
    'ipo_fy26_count': ('10_IPO_CA!B7:B18 (FY26 count block)', 'count', 'FY26 main-board IPO count'),
    'ipo_appetite': ('10_IPO_CA!C25:F25', 'x', 'Appetite multiplier on IPO income per FY (1.0 = fitted level)'),
    'residual_growth': ('not a workbook cell: aic_m1.RESIDUAL_GROWTH', 'fraction a year',
                        'Growth of the AIC residual from the FY28 bill under switch residual_growth (AB, 11 Dec 2026)'),
    'share_step': ('not a workbook cell: aic_m1.SHARE_STEP', 'fraction',
                   'First-year rise in the CDSL share used for the AIC bills under switch share_decay (AB, 11 Dec 2026)'),
    'share_step_decay': ('not a workbook cell: aic_m1.SHARE_STEP_DECAY', 'x',
                         'Each later year\'s share rise = previous rise x this, under switch share_decay (AB, 11 Dec 2026)'),
    'ipo_q3fy27_count': ('not a workbook cell: data/extracted/cdsl_ipo_listings_q3fy27.json', 'count',
                         'Q3FY27 main-board IPOs listed + scheduled (StockScans, 9 Dec 2026); used only by switch ipo_runrate'),
    'ipo_runrate_growth_after': ('not a workbook cell: ipo_ca.RUNRATE_GROWTH_AFTER', 'fraction a year',
                                 'FY28-FY30 main-board IPO count growth under switch ipo_runrate (AB, 9 Dec 2026)'),
    'ecas_growth': ('13_Other_Income!B7', 'fraction a year', 'e-CAS income growth'),
    'evoting_growth': ('13_Other_Income!B8', 'fraction a year', 'e-voting income growth'),
    'other_operating': ('13_Other_Income!B9', 'Rs cr a quarter', 'AVERAGE(F50:F53): other income ex investment, e-CAS and e-voting'),
    'treasury_b12': ('13_Other_Income!B12', 'Rs cr', '(typed 35 for Q1FY26 + investment income Q2FY26..Q4FY26)'),
    'treasury_yield': ('13_Other_Income!B13', 'fraction a year', 'B12 / average(treasury Mar-25, Mar-26)'),
    'dps': ('13_Other_Income!B14', 'Rs per share', 'Dividend per share (typed)'),
    'payout': ('13_Other_Income!B15', 'fraction', 'DPS / FY26 EPS; applied to the previous FY PAT'),
    'capex': ('13_Other_Income!B16', 'Rs cr', 'Capex (typed), a quarter of it each quarter'),
    'treasury_start': ('13_Other_Income!B17', 'Rs cr', 'Mar-26 treasury + PAT Q1FY27 + PAT Q2FY27 - DPS x shares - capex / 2'),
    'sebi_ipf_ratio': ('9a_PL_Drivers!B29', 'fraction', 'SEBI / IPF as a share of operating revenue, last 4 quarters (J:M)'),
    'tax_rate': ('9a_PL_Drivers!B30', 'fraction', 'Tax / PBT, last 4 quarters (J:M)'),
    'shares_cr': ('9a_PL_Drivers!B31', 'cr', 'Equity shares, held flat'),
    'taper_employee_pp': ('9a_PL_Drivers!B32', 'fraction', 'Employee cost growth taper per year from FY28 (AB, 27 Nov and 4 Dec 2026)'),
    'taper_it_pp': ('9a_PL_Drivers!B33', 'fraction', 'IT cost growth taper per year from FY28 (AB, 27 Nov and 4 Dec 2026)'),
    'employee_growth': ('9a_PL_Drivers!B41:E41', 'fraction a year', 'H1FY27 vs H1FY26 growth, less the taper per year from FY28'),
    'it_growth': ('9a_PL_Drivers!B42:E42', 'fraction a year', 'H1FY27 vs H1FY26 growth, less the taper per year from FY28'),
    'admin_growth': ('9a_PL_Drivers!B43:E43', 'fraction a year', 'H1FY27 vs H1FY26 growth, held flat'),
}


def flatten(levers):
    for k, v in levers.items():
        if isinstance(v, dict):
            for kk, vv in v.items():
                yield '%s.%s' % (k, kk), k, vv
        elif isinstance(v, (list, tuple)):
            for i, vv in enumerate(v):
                yield '%s.Q%d' % (k, i + 1), k, vv
        else:
            yield k, k, v


def collect():
    fx = load_json(FIXTURE)
    inputs = CM.load_workbook_inputs(FIXTURE)
    levers = CM.default_levers(inputs)
    unknown = [k for k in levers if k not in META]
    assert not unknown, 'no workbook cell recorded for lever(s): %s' % unknown
    rows = []
    for key, base, val in flatten(levers):
        cell, unit, rule = META[base]
        if cell.startswith('not a workbook cell'):        # ipo_runrate / share_decay levers (AB)
            rationale, set_by = '%s. Rule: %s.' % (cell, rule), 'AB'
        else:
            rationale = '%s. Rule: %s. Workbook %s, saved %s.' % (cell, rule, fx['meta']['workbook'].rsplit('/', 1)[-1],
                                                                 fx['meta']['mtime'][:10])
            set_by = 'workbook'
        rows.append(dict(key=key, effective_from=EFFECTIVE, value=stable_float(float(val)), unit=unit,
                         rationale=rationale, set_by=set_by, set_on=EFFECTIVE))
    return rows


def build():
    rows = collect()
    h = ['-- CDSL model levers into sb_cdsl_assumptions (seed/build_cdsl_assumptions_sql.py). DRAFT. NOT YET APPLIED.',
         "-- Needs migrations/20261204_sb_cdsl_tables.sql applied first, and AB's OK (CLAUDE.md rule 7).",
         "-- %d rows: the workbook's values on 4 Dec 2026 (set_by 'workbook'; the ipo_runrate, share_decay and residual_growth levers set_by 'AB'). Upsert on (key, effective_from)." % len(rows)]
    s = '\n'.join(h) + '\n\nbegin;\n\n'
    s += 'insert into public.sb_cdsl_assumptions (key, effective_from, value, unit, rationale, set_by, set_on) values\n'
    s += ',\n'.join("  (%s, '%s'::date, %s, %s, %s, %s, '%s'::date)" % (lit(r['key']), r['effective_from'], lit(r['value']),
                                                                          lit(r['unit']), lit(r['rationale']), lit(r['set_by']),
                                                                          r['set_on']) for r in rows)
    s += ('\non conflict (key, effective_from) do update set value = excluded.value, unit = excluded.unit,\n'
          '  rationale = excluded.rationale, set_by = excluded.set_by, set_on = excluded.set_on;\n\ncommit;\n')
    return s, len(rows)


def main():
    sql, n = build()
    path = os.path.join(OUT, 'assumptions_load.sql')
    write(path, sql)
    print('%s: %d rows' % (path, n))


if __name__ == '__main__':
    main()
