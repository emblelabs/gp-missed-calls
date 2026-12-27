"""Offline checks for the published GP phone review. No source downloads required."""
import csv
from pathlib import Path
import unittest

from review_windows import shortlist, outcome


class ReviewChecks(unittest.TestCase):
    def test_equal_budget(self):
        # Fictional practice. The four loudest slots are Monday 8, Tuesday 8,
        # Monday 10 and Tuesday 10. October's peak moved to Monday 10.
        incoming, missed, observed = [[0]*25 for _ in range(3)]
        incoming[:2], incoming[5:7] = [90,70], [80,60]
        missed[:2], missed[5:7] = [8,4], [1,9]
        observed[1] = 12
        for n in (1,2):
            for selected in shortlist(incoming, missed, n).values():
                self.assertEqual(len(selected), n)
                self.assertEqual(len(set(selected)), n)
        self.assertEqual(outcome(incoming,missed,observed,1),
                         dict(monday=0,inbound=0,missed=0))
        self.assertEqual(outcome(incoming,missed,observed,2),
                         dict(monday=1,inbound=0,missed=0,inbound_then_missed=0))

    def test_ties(self):
        demand, missed, observed = [[1]*25 for _ in range(3)]
        demand[2] = demand[3] = 9
        missed[2] = 4
        observed[0] = observed[2] = 8
        self.assertEqual(shortlist(demand,missed,1)['inbound'], [2])
        self.assertEqual(shortlist(demand,missed,2)['inbound_then_missed'], [2,0])
        self.assertEqual(outcome(demand,missed,observed,1),
                         dict(monday=1,inbound=1,missed=1))
        with self.assertRaises(ValueError):
            outcome(demand,missed,[0]*25,1)

    def test_published_paired_comparisons(self):
        with Path(__file__).with_name('review_windows.csv').open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows),42)
        goals = {(r['sample'],r['slots']):int(r['peak_hit']) for r in rows if r['rule']=='monday'}
        primary = {}
        for row in rows:
            both,rule,monday,neither = (int(row[k]) for k in ('both_hit','rule_only','monday_only','neither_hit'))
            n, hit = int(row['practices']),int(row['peak_hit'])
            self.assertEqual(both+rule+monday+neither,n)
            self.assertEqual(both+rule,hit)
            self.assertEqual(both+monday,goals[row['sample'],row['slots']])
            self.assertEqual(row['pct'],f'{100*hit/n:.2f}')
            if row['sample']=='all':
                self.assertEqual(n,4991)
                primary[row['slots'],row['rule']] = hit
        self.assertEqual(primary,{('1','inbound'):1750,('1','missed'):1551,('1','monday'):1504,
                                  ('2','inbound'):2359,('2','missed'):2320,('2','monday'):2593,
                                  ('2','inbound_then_missed'):2478})


if __name__=='__main__':
    unittest.main()
