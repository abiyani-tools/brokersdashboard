"""Run the CDSL P&L model and write its rows (Phase 4).

    python3 run_cdsl_model.py --json [OUTDIR]         dry run: model_lines.json, evidence.json, valuation.json (daily P/E from
                                                       --prices), run.json
                                                       (default out/cdsl/run_<as_of>/); touches no database
    python3 run_cdsl_model.py --json --switch costs_v2   the same with the costs_v2 driver model on (out/cdsl/run_<as_of>_costs_v2/);
                                                       parity is checked on actual periods only
    python3 run_cdsl_model.py --db --publish          sb_runs 'running' -> sb_cdsl_* -> 'success' (daily.yml, off unless
                                                       vars.CDSL_MODEL_PUBLISH == 'true'); needs SUPABASE_URL and
                                                       SUPABASE_SERVICE_KEY in the environment

Parity mode: inputs are the 4 Dec 2026 workbook fixture. Before anything is written every cached 9_PL_Model cell is
compared with the engine; a miss sets parity_pass false and --db --publish refuses to run.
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
    ap.add_argument('--switch', action='append', default=[], choices=sorted(P.SWITCHES), metavar='NAME',
                    help='named switch(es) to turn on (costs_v2); the run goes to out/cdsl/run_<as_of>_<switch>/ unless OUTDIR is given')
    ap.add_argument('--db', action='store_true')
    ap.add_argument('--publish', action='store_true')
    a = ap.parse_args(argv)
    if a.json is None and not (a.db and a.publish):
        ap.error('give --json [OUTDIR] and/or --db --publish')
    if a.db != a.publish:
        ap.error('--db and --publish go together')

    if a.switch and a.db:
        ap.error('--switch runs are local JSON only (--db --publish publishes the parity run)')
    built = P.build_run(named_switches=tuple(a.switch))
    run = built['run']
    print('parity: %s (%d cells, %d mismatches)' % ('PASS' if run['parity_pass'] else 'FAIL', run['parity_cells'],
                                                     run['parity_mismatches']))
    for m in built['parity']['mismatches'][:20]:
        print('  mismatch', m)
    if a.json is not None:
        outdir = a.json or os.path.join(ROOT, 'out', 'cdsl', '_'.join(['run_%s' % run['as_of']] + a.switch))
        val = P.valuation_doc(a.prices, built['model_lines']) if os.path.exists(a.prices) else None
        P.write_json(built, outdir, val)
        if val is None:
            print('valuation.json left empty: no prices file at %s' % a.prices)
        print('wrote %s: %s' % (outdir, ', '.join('%s=%d' % kv for kv in run['counts'].items())))
        print('note: ' + run['valuation_note'])
    if a.db and a.publish:
        if not run['parity_pass']:
            print('refused: parity failed, nothing written', file=sys.stderr)
            return 1
        from src.live.db import SupabaseWriter
        writer = SupabaseWriter()          # reads SUPABASE_URL / SUPABASE_SERVICE_KEY from the environment only
        run_id = str(uuid.uuid4())
        counts = P.publish(built, writer, run_id)
        print('published run %s: %s' % (run_id, counts))
    return 0 if run['parity_pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
