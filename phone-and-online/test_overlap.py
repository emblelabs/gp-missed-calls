"""Check the comparison math and published aggregates. No downloads."""
import csv
import unittest
from fractions import Fraction

from overlap import ROOT, as_totals, compare, method_check, outside_pairing, peaks


def read(name):
    with (ROOT / (name + '.csv')).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))


class Peaks(unittest.TestCase):
    def test_weekday_divisors(self):
        # Monday 420/4 > Friday 480/5. Equal daily averages should tie.
        v = [420] + [0]*19 + [480] + [0]*4
        self.assertEqual(peaks(v),{20})
        self.assertEqual(peaks(v,True),{0})
        v[20] = 525
        self.assertEqual(peaks(v,True),{0,20})
        self.assertEqual(as_totals([105*20] + [0]*19 + [105*20] + [0]*4),v)
        with self.assertRaises(ValueError):
            as_totals([1])

    def test_zero_does_not_match(self):
        self.assertFalse(peaks([0]*25,True))
        self.assertEqual(peaks([0,3,3]),{1,2})

    def test_pairs_need_not_agree(self):
        stats = compare([({1,2},{2,3},{1,3})])
        for name in ('calls_online','online_missed','calls_missed','shared_peak_missed_elsewhere'):
            self.assertEqual(stats[name],1)
        self.assertEqual(stats['triple'],0)

    def test_comparison_excludes_self_and_counts_ties_once(self):
        rows = [(frozenset(a),frozenset(b),{0}) for a,b in
                [({0,1},{0}),({0},{0,1}),({1},{2})]]
        # One other match for each row out of two possible alternatives.
        self.assertEqual(outside_pairing(rows),Fraction(3,2))
        with self.assertRaises(ValueError):
            outside_pairing(rows[:1])

    def test_methods(self):
        a,b,c = ({0},{0},{1}),({1},{0},{1}),({0},{1},{0})
        stats = method_check([(a,b),(a,a),(c,a),(b,c)],'example')
        for key in ('both','means_only','totals_only','neither'):
            self.assertEqual(stats[key],1)

    def test_supplier_variation(self):
        rows = read('exercise')
        self.assertEqual(len(rows),25)
        for j, r in enumerate(rows):
            self.assertEqual(int(r['occurrences']),4 if j < 15 else 5)
        inbound = [int(r['inbound_total']) for r in rows]
        self.assertEqual(peaks(inbound),{20})
        self.assertEqual(peaks(inbound,True),{0})
        self.assertEqual(peaks([int(r['online_total']) for r in rows],True),{0})
        self.assertEqual(peaks([int(r['missed_total']) for r in rows],True),{6,13})
        inbound[20] = 525
        self.assertEqual(peaks(inbound,True),{0,20})

    def test_area_totals(self):
        total,*areas = read('areas')
        self.assertEqual(len({r['code'] for r in areas}),36)
        for key in list(total)[2:]:
            self.assertAlmostEqual(sum(float(r[key]) for r in areas),float(total[key]),places=3)
        for r in areas+[total]+read('sensitivity'):
            self.assertEqual(int(r['calls_online']),int(r['triple'])+int(r['shared_peak_missed_elsewhere']))
            self.assertLessEqual(int(r['monday_calls_online']),int(r['calls_online']))

    def test_published_counts(self):
        main = read('sensitivity')[0]
        self.assertEqual(tuple(map(int,list(main.values())[1:])),(4907,2749,1949,1205,1039,2695,1710))
        methods = read('methods')
        for m in methods:
            self.assertEqual(sum(map(int,list(m.values())[2:6])),int(m['practices']))
        self.assertEqual(int(methods[0]['both'])+int(methods[0]['means_only']),int(main['calls_online']))
        self.assertEqual(int(methods[0]['means_only'])+int(methods[0]['totals_only']),429)
        slots = read('slots')
        self.assertEqual(len({(r['weekday'],r['hours']) for r in slots}),25)
        self.assertEqual(slots[0]['calls_online_peak'],main['monday_calls_online'])
        for r in slots:
            self.assertLessEqual(int(r['triple_peak']),min(int(r['calls_online_peak']),int(r['missed_peak'])))
            self.assertLessEqual(int(r['calls_online_peak']),min(int(r['inbound_peak']),int(r['online_peak'])))


if __name__ == '__main__':
    unittest.main()
