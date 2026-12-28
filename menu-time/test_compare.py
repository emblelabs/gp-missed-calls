import csv
from pathlib import Path
import unittest
from compare import HERE, HEADERS, TOTALS, WAITS, report, table3, totals


class Check(unittest.TestCase):
    def setUp(self):
        with WAITS.open(encoding='utf-8') as f:
            self.waits = list(csv.DictReader(f))
        with (HERE / 'comparison.csv').open(encoding='utf-8') as f:
            self.data = list(csv.DictReader(f))
        self.areas = {r['code']: tuple(int(r[field]) for field in HEADERS) for r in self.data}

    def test_geography_and_totals(self):
        self.assertEqual(len(self.areas), 38)
        self.assertIn('Unmapped', self.areas)
        self.assertEqual(self.areas['England'], TOTALS)
        self.assertEqual(totals([v for k, v in self.areas.items() if k != 'England']), TOTALS)
        self.assertEqual(sum(int(r['answered_within_120s']) for r in self.data if r['code'] != 'England'),
                         10704354)
        self.assertEqual(sum(int(r['outcomes_minus_inbound']) for r in self.data if r['code'] != 'England'),
                         1209)
        self.assertEqual(len(list(report(self.areas, self.waits))), 39)

    def test_small_area_example_keeps_its_denominators_and_gap(self):
        demo = dict(code='Example', level='ICB', area='Sample', answered='5', missed='1',
                    answered_within_120s='3', answered_0_60s='1', answered_61_120s='2')
        _, row = report({'Example': (10, 5, 3, 2, 1)}, [demo])
        self.assertEqual(row[7:], (1, 3, '30.0000', '10.0000', '60.0000'))

    def test_quoted_rows(self):
        by_area = {r['code']: r for r in self.data}
        for code, target in [('England', (59.0, 25.9, 11.1)), ('QKK', (61.8, 28.2, 8.2)),
                             ('QHM', (61.6, 22.7, 13.2))]:
            r = by_area[code]
            incoming, answered, menu, _, missed = self.areas[code]
            self.assertEqual((round(100 * int(r['answered_within_120s']) / answered, 1),
                              round(100 * menu / incoming, 1), round(100 * missed / incoming, 1)), target)

    def test_wrong_count_or_duplicate_or_missing_board(self):
        for bad in [self.waits + [self.waits[0]], self.waits[1:],
                    [dict(self.waits[0], answered='1')] + self.waits[1:],
                    [dict(self.waits[0], answered_within_120s='1')] + self.waits[1:]]:
            with self.subTest(), self.assertRaises(ValueError):
                list(report(self.areas, bad))

    def test_wrong_file(self):
        with self.assertRaisesRegex(ValueError, 'October workbook version'):
            table3(Path(__file__))
