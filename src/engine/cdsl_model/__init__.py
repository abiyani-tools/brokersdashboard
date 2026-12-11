"""CDSL model engine: Python port of the CDSL_AIC_Method2_Workings.xlsx P&L chain (plain functions, stdlib only).

Entry points
  load_workbook_inputs(fixture_path)       inputs.py   -> plain dict of INPUTS (typed workbook cells, with source refs)
  default_levers(inputs)                   levers computed from inputs exactly as the workbook does
  run_model(inputs, levers=None, switches=None) -> {'rows': {row: {period: value}}, 'tag': {period: 'actual'|'estimate'},
                                                  'levers': ..., 'switches': ..., 'aux': ...}

Period keys: 'Q1FY25'..'Q4FY30' (24 quarters, workbook columns D..AA) and 'FY25'..'FY30' (AC..AH).
Row numbers are the 9_PL_Model rows (10..62).  Switches (all default to workbook parity):
  aic_source   'm1' | 'm2' | 'avg'        (m1 = holders method, m2 = BO-accounts method)
  m2_k_choice  'last' | 'mean4' | 'trend' (folios per account used by m2 for FY28+ bills)
  costs_mode   'workbook' | 'v2'          ('v2' = the switch costs_v2, see costs_v2.py; levers 'v2_<name>' override its inputs)
  share_mode   'flat' | 'decay'           ('decay' = the switch share_decay: CDSL share for the AIC bills rises 2.15 pp a year,
                                          decaying 5% a year; see aic_m1.py)
  residual_mode 'flat' | 'grow'           ('grow' = the switch residual_growth: AIC residual +10% a year from FY28; aic_m1.py)
  ipo_mode     'workbook' | 'runrate'     ('runrate' = the switch ipo_runrate: Q3FY27 from known listings, see ipo_ca.py)
  txn_nowcast_source 'typed'              (live nowcast from src/engine/cdsl.py is a later switch)
"""
from __future__ import annotations

from .periods import QUARTERS, FYS, QCOLS, FYCOLS, PERIOD_COLS, N_ACTUAL
from .inputs import load_workbook_inputs, inputs_from_json
from .levers import compute_levers
from .pl import run as _run, DEFAULT_SWITCHES


def default_levers(inputs):
    """Levers computed from inputs exactly as the workbook does (no overrides)."""
    return compute_levers(inputs)


def run_model(inputs, levers=None, switches=None, v2_evidence=None):
    """Run the P&L model. `levers` = overrides by lever name (see levers.py); `switches` = see module docstring.
    `v2_evidence` = costs_v2.load_evidence() output (costs_mode 'v2' only; loaded from data/extracted when omitted)."""
    return _run(inputs, levers, switches, v2_evidence)


PERIODS = QUARTERS + FYS
