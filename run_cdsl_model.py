"""Run the CDSL P&L model and write its rows (Phase 4).

    python3 run_cdsl_model.py --json [OUTDIR]         dry run of the PUBLISHED run (costs_v2 on, AB approved 4 Dec 2026):
                                                       model_lines.json, evidence.json, valuation.json (daily P/E from
                                                       --prices), run.json (default out/cdsl/run_<as_of>/); touches no database
    python3 run_cdsl_model.py --json --parity         the pure workbook run, no switches (out/cdsl/run_<as_of>_parity/);
                                                       must give parity PASS on every cached cell
    python3 run_cdsl_model.py --db --publish          daily job (daily.yml, off unless vars.CDSL_MODEL_PUBLISH == 'true'); needs
                                                       SUPABASE_URL and SUPABASE_SERVICE_KEY in the environment:
                                                       - closes are read from sb_cdsl_series (not the csv; --json keeps the csv)
                                                       - a NEW model run (sb_runs 'running' -> sb_cdsl_* -> 'success') only when
                                                         its content hash differs from the latest successful CDSL run's;
                                                         otherwise "unchanged", nothing written for the model
                                                       - valuation.json -> one sb_cdsl_valuation row for its as-of date, every
                                                         day, keeping the latest 30

Inputs are the 4 Dec 2026 workbook fixture. Gate: the parity build (no switches) must match every cached 9_PL_Model cell
and the published run must match every cached cell of its actual periods (its estimates differ by design); otherwise
parity_pass is false and --db --publish refuses to run.
"""
from __future__ import annotations

import argparse
import os
import sys
import uuid

from src.live import cdsl_model_publish as P

ROOT = os.path.dirname(os.path.abspath(__file__))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--json', nargs='?', const='', default=None, metavar='OUTDIR')
    ap.add_argument('--prices', default=P.DEFAULT_PRICES, metavar='CSV',
                    help='NSE closes csv for valuation.json (default out/prices/cdsl_nse_closes.csv; skipped if missing)')
    ap.add_argument('--parity', action='store_true',
                    help='build the pure workbook run (no switches) into out/cdsl/run_<as_of>_parity/ unless OUTDIR is given')
    ap.add_argument('--db', action='store_true')
    ap.add_argument('--publish', action='store_true')
    a = ap.parse_args(argv)
    if a.json is None and not (a.db and a.publish):
        ap.error('give --json [OUTDIR] and/or --db --publish')
    if a.db != a.publish:
        ap.error('--db and --publish go together')

    if a.parity and a.db:
        ap.error('--parity is local JSON only (--db --publish publishes the published v2 run)')
    parity_built = P.build_run()                                    # no switches: the workbook, every cached cell
    built = parity_built if a.parity else P.build_run(named_switches=P.PUBLISHED_SWITCHES)
    run = built['run']
    gate = parity_built['run']['parity_pass'] and run['parity_pass']
    print('parity build (no switches): %s (%d cells, %d mismatches)' % (
        'PASS' if parity_built['run']['parity_pass'] else 'FAIL', parity_built['run']['parity_cells'],
        parity_built['run']['parity_mismatches']))
    if not a.parity:
        print('published run (%s), actual periods: %s (%d cells, %d mismatches)' % (
            ', '.join(P.PUBLISHED_SWITCHES), 'PASS' if run['parity_pass'] else 'FAIL', run['parity_cells'],
            run['parity_mismatches']))
    for m in built['parity']['mismatches'][:20]:
        print('  mismatch', m)
    if a.json is not None:
        outdir = a.json or os.path.join(ROOT, 'out', 'cdsl', 'run_%s%s' % (run['as_of'], '_parity' if a.parity else ''))
        val = P.valuation_doc(a.prices, built['model_lines']) if os.path.exists(a.prices) else None
        P.write_json(built, outdir, val)
        if val is None:
            print('valuation.json left empty: no prices file at %s' % a.prices)
        print('wrote %s: %s' % (outdir, ', '.join('%s=%d' % kv for kv in run['counts'].items())))
        print('note: ' + run['valuation_note'])
    if a.db and a.publish:
        if not gate:
            print('refused: parity failed, nothing written', file=sys.stderr)
            return 1
        from src.live.db import SupabaseReader, SupabaseWriter
        reader, writer = SupabaseReader(), SupabaseWriter()   # both read SUPABASE_URL / SUPABASE_SERVICE_KEY from the environment only
        val = P.valuation_doc_db(reader, built['model_lines'])
        res = P.publish_daily(built, val, writer, reader, str(uuid.uuid4()))
        print('model %s (run %s); valuation %s' % (res['model'], res['run_id'], res['valuation_as_of'] or 'not published'))
    return 0 if gate else 1


if __name__ == '__main__':
    sys.exit(main())
