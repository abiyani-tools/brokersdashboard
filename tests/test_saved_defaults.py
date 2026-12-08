"""Inputs saved as the default on the dashboard (sb_input_defaults, migration 20261208; AB, 8 Dec 2026): run_pat.py
reads each over the sb_assumptions row of the same key, and the published rule names the Save."""
import unittest

import run_pat as R
from src.engine import pat as P


class Reader:
    def __init__(self, rows=None, fail=False):
        self.rows, self.fail = rows or [], fail

    def table(self, name, **eq):
        if self.fail:
            raise RuntimeError('GET sb_input_defaults failed: HTTP 404')
        assert name == 'sb_input_defaults'
        return [r for r in self.rows if all(r[k] == v for k, v in eq.items())]


SA = [dict(broker_id='*', key='pat_discount_fwd', value=0.12, value_text=None, source_ref='workbook D5'),
      dict(broker_id='GROWW', key='pat_adr_qoq_growth', value=0.03, value_text=None, source_ref='workbook C4'),
      dict(broker_id='GROWW', key='pat_pe', value=None, value_text='30,35,40', source_ref='workbook C9'),
      dict(broker_id='*', key='val_weights', value=None, value_text='0.2,0.3,0.5', source_ref='workbook')]


class TestOverlay(unittest.TestCase):
    def test_saved_rows_win_over_star_and_broker_rows(self):
        saved = R.saved_defaults(Reader([
            dict(broker_id='GROWW', key='pat_discount_fwd', value=0.1, value_text=None, saved_at='2026-12-08T09:00:00+00:00'),
            dict(broker_id='GROWW', key='pat_adr_qoq_growth', value=0.05, value_text=None, saved_at='2026-12-08T09:00:00+00:00'),
            dict(broker_id='ANGELONE', key='pat_pe', value=None, value_text='1,2,3', saved_at='2026-12-08T09:00:00+00:00')]), 'GROWW')
        A = P.Assume(R.overlay(SA, saved), 'GROWW')
        self.assertEqual(A('pat_discount_fwd'), 0.1)          # over the '*' row
        self.assertEqual(A('pat_adr_qoq_growth'), 0.05)       # over the broker's own row
        self.assertEqual(A.pe(), [30.0, 35.0, 40.0])          # another broker's Save is not read
        self.assertEqual(A('val_weights'), '0.2,0.3,0.5')     # not saved: sb_assumptions
        self.assertEqual(A.ref('pat_discount_fwd'), 'saved on the dashboard 2026-12-08')
        self.assertEqual(A.ref('pat_pe'), 'workbook C9')

    def test_no_table_means_sb_assumptions_alone(self):
        self.assertEqual(R.saved_defaults(Reader(fail=True), 'GROWW'), [])
        self.assertEqual(R.overlay(SA, []), SA)


if __name__ == '__main__':
    unittest.main()
