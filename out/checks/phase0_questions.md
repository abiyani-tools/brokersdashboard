# CDSL dashboard — Phase 0 open questions (4 Dec 2026)

Inputs read: spec (copied to `docs/CDSL_DASHBOARD_SPEC.md`), both CLAUDE.md files, `docs/PLAN.md`,
`exchangesdash-cdsl/docs/BROKERS_INTEGRATION.md`, workbook inventory (`out/checks/phase0_workbook_inventory.md`).
Baseline: `pytest tests/` 439 passed, 2 skipped (Summary 264/264), on the current worktree.
Workbook: all 29 §3 anchors match cached values; no stale (None) caches, no errors, no external links.

## A. Repos and branches (blocking)
1. **Branch base.** The 24 Nov CDSL transaction work is uncommitted in both worktrees
   (engine: `cdsl.py`, `cdsl_run.py`, `run_cdsl.py`, `seed/cdsl_facts.json`, `tests/test_cdsl.py`, hooks in
   `publish.py` / `summary_periods.py` / `live/publish.py`; front end: CDSL entry in `30-brokers.js`, `api/brokers.js`,
   a test). Engine branch is 18 commits behind `origin/main`; front end ~55 human commits behind `upstream/main`, which
   has since changed `30-brokers.js` and `brokers.js`.
   Proposal: cut `feat/cdsl-dashboard` from the latest main in each repo, bring the WIP across as its own first commit
   ("CDSL transaction tracker, 24 Nov"), resolve any conflicts, rerun the tests. Alternative: branch at the current HEAD.
2. **Agents.** The repo's `.claude/agents` are not loaded in this session (it started outside the repo). I use
   general-purpose subagents with the same briefs and models (Sonnet for numbers, Haiku only for git/files). OK, or
   restart the session inside `brokersdashboard-cdsl`?
3. **Source folder.** "Tusk Claude/CDSL" holds older files only; I use the spec §1 paths under
   `~/Documents/01 Work/Research/Capital Markets & Wealth/CDSL/`. Confirm.

## B. Parity definitions (needed for Phase 2)
4. **Tolerance for non-Rs rows.** Rs-crore lines to 0.01 cr. Proposal: EPS to Rs 0.01, ratios/growth rates to 1e-6,
   holders/accounts/folios to 0.0001 of their unit.
5. **FY27 AIC has two values:** 514.0 (row 20, H1 × 2; feeds the residual and back-test) and 515.0 (row 23 =
   128 + 129 + 129 + 129, the P&L). Engine reproduces both; dashboard headline = 515.0. Confirm.
6. **Typed nowcast inputs** (9a B19–B23; 12_Txn_Charges D17 back-solved from them): parity takes them as inputs; the
   live `cdsl.py` nowcast replaces them later as a named switch. Confirm.
7. **Fixed windows** (9a B7:B9 regression over 8a rows 8:50; B29/B30 last-4-quarter windows J:M): parity reproduces the
   fixed windows; rolling them forward is a later named switch. Confirm.
8. **Trended k (−1.8% / −0.5%)** exists only as text in 9_PL_Model!A71, no oracle cell. Engine computes it; the test
   checks against a hand calculation in `out/checks/` (−1.83% / −0.46%). OK?
9. **Method 2 (BO) back-test basis.** The CSV has a monthly SEBI-average basis (+13.5 / −4.1 / +4.8%) and a
   quarter-end basis (+14.5 / −4.9 / +3.3%). Default = monthly (the spec's numbers). Confirm.
10. **Method 2 lever variants** "4-year mean" and "trend" are described only in text. Proposal: mean = simple mean of
    FY23–FY26 folios/account; trend = OLS line on FY23–FY26 extrapolated one year. Or paste
    `CDSL_AIC_Tracker_Build_Plan.md` (§2b, §3b, §3c are also needed for the evidence panels).
11. **Dead levers** marked NOT USED (9a B25, B28, rows 38–40) are not ported. Confirm.
12. **Code naming.** To avoid the method-1/method-2 swap, code uses `aic_holders` (dashboard M1, workbook "Method 2")
    and `aic_bo` (dashboard M2, workbook "method 1"); labels map at the UI. OK?
13. **Two FY28 AIC figures:** 530.8 on 7_FY28_Estimate (to-date holders, flat k) vs 547.6 in the P&L (trended k).
    Show the first only as a labelled evidence figure. Confirm.

## C. Spec vs workbook (no action unless you say)
14. IT lever cells are 36.99 / 31.99 / 26.99 / 21.99% (formula), shown as 37 / 32 / 27 / 22. Parity uses the formula.
15. Capex 54.79 (13_Other_Income!B16) in parity. D4 (≈90) would change the treasury roll-forward, so `costs_v2` would
    also move investment income (a revenue line). Intended?
16. Payout 58.57% in the workbook (spec rounds to 58.6%). Dividends in Q2 FY28–FY30 use the prior FY's PAT.
17. No 15% account-growth taper remains (11_Online_Data!B7 = 16.67%, taper 0); the memory note in spec §8 is stale only.
18. Fixture JSON will hold workbook numbers in the private repo `abiyani-tools/brokersdashboard`. OK to commit it?
