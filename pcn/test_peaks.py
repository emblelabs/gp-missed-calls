"""Offline checks on invented counts and the published aggregates."""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import unittest

from peaks import COLUMNS, INBOUND, MISSED, Practice, checks, compare, networks, peaks, read


def practice(inbound, missed, icb='A'):
    p = Practice(('R', icb, 'S', 'U12345'))
    p.inbound[:len(inbound)] = inbound
    p.missed[:len(missed)] = missed
    return p


def saved(name):
    with Path(__file__).with_name(name).open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


class PeaksTest(unittest.TestCase):
    def test_extra_thursday_does_not_win_on_volume_alone(self):
        p = Practice(())
        p.add('2026-10-05', INBOUND, '08:00-09:59', 9)    # Monday, 9 / 4
        p.add('2026-10-01', INBOUND, '08:00-09:59', 10)   # Thursday, 10 / 5
        p.add('2026-10-03', INBOUND, '08:00-09:59', 999)  # Saturday
        p.add('2026-10-01', INBOUND, '18:00-19:59', 999)
        self.assertEqual(peaks(p.inbound), {0})
        p.add('2026-10-02', INBOUND, '08:00-09:59', 10)
        p.add('2026-10-12', INBOUND, '08:00-09:59', 0)
        self.assertEqual(p.observed[0].bit_count(), 2)
        with self.assertRaises(ValueError):
            p.add('2026-10-12', INBOUND, '08:00-09:59', 1)
        p.add('2026-10-12', MISSED, '08:00-09:59', 1)
        self.assertEqual(p.observed[25].bit_count(), 1)

    def test_peak_of_sum_can_miss_every_local_peak(self):
        a = practice([10, 9, 8], [6, 7, 0])
        b = practice([10, 8, 9], [6, 0, 7])
        result = compare('U12345', [a, b])
        self.assertEqual(result['network_missed_peak'], 'Mon 08:00')
        self.assertEqual(result['local_inbound_match'], 2)
        self.assertEqual(result['covered_by_either'], 0)
        self.assertEqual(result['not_covered'], 2)

    def test_ties_count_a_practice_once(self):
        a = practice([8, 8], [3, 3])
        b = practice([6, 6], [1, 1])
        r = compare('U12345', [a, b])
        self.assertEqual(r['network_missed_peak'], 'Mon 08:00|Mon 10:00')
        self.assertEqual(r['local_missed_ties'], 2)
        self.assertEqual(r['covered_by_either'], 2)
        self.assertEqual(r['covered'], 2)

    def test_rebuild_after_filter_and_separate_geographies(self):
        a = practice([8, 7], [1, 2])
        b = practice([4, 9], [2, 3], icb='B')
        c = practice([100, 0], [0, 0])
        groups = {'U12345': [a,b,c], 'U12346': [a,c]}
        rows = list(networks(groups))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['network_inbound_peak'], 'Mon 10:00')
        self.assertEqual(rows[0]['practices'], 2)
        self.assertEqual(rows[0]['covered'], 2)
        result = {r['sample']: r for r in checks(groups)}
        self.assertEqual(result['one_icb_per_network']['networks'], 0)
        self.assertEqual(result['both_measures_each_window']['networks'], 0)
        self.assertFalse(peaks([0]*25))
        with self.assertRaises(ValueError):
            compare('U12345', [a,c])

    def test_changed_input_stops(self):
        with TemporaryDirectory() as folder:
            empty = Path(folder) / 'empty.zip'
            empty.touch()
            with self.assertRaises(ValueError):
                read(empty)

    def test_public_rows(self):
        rows = saved('networks.csv')
        summary = saved('checks.csv')
        main = summary[0]
        self.assertEqual(main['sample'], 'main')
        self.assertEqual(tuple(rows[0]), COLUMNS)
        self.assertEqual(len(rows), len({r['pcn_code'] for r in rows}))
        self.assertEqual(len(rows), 1092)
        self.assertEqual(int(main['networks']), len(rows))
        for r in rows:
            self.assertRegex(r['pcn_code'], r'^U[0-9]{5}$')
            for key in ('network_inbound_peak', 'network_missed_peak'):
                for stamp in r[key].split('|'):
                    self.assertRegex(stamp, r'^(Mon|Tue|Wed|Thu|Fri) (08|10|12|14|16):00$')
            self.assertEqual(int(r['covered']) + int(r['not_covered']), int(r['practices']))
            self.assertGreaterEqual(int(r['practices']), 2)
            self.assertLessEqual(int(r['covered_by_either']), int(r['practices']))
            self.assertLessEqual(int(r['covered_by_either']), int(r['covered']) + int(r['covered_by_missed']))
            self.assertGreaterEqual(int(r['covered_by_either']), max(int(r['covered']), int(r['covered_by_missed'])))
        for k in ('practices', *COLUMNS[4:]):
            self.assertEqual(int(main[k]), sum(int(r[k]) for r in rows))
        self.assertEqual([int(main[k]) for k in ('practices', 'local_inbound_match', 'covered',
                                                 'covered_by_missed', 'covered_by_either')],
                         [4838, 3636, 1572, 1908, 2282])
        for key, column, target in [('no_local_match','covered',238), ('all_local_match','not_covered',32)]:
            self.assertEqual(int(main[key]), target)
            self.assertEqual(sum(int(r[column]) == 0 for r in rows), target)
        for r in summary:
            self.assertEqual(int(r['practices']), int(r['covered']) + int(r['not_covered']))
            self.assertGreaterEqual(int(r['practices']), 2 * int(r['networks']))


if __name__ == '__main__':
    unittest.main()
