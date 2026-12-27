import csv
from pathlib import Path
import unittest

from reconcile import counts, difference, source_rows, summary, totals

HERE = Path(__file__).resolve().parent


class ReconcileTest(unittest.TestCase):
    def test_opposing_differences_can_hide_in_a_balanced_total(self):
        rows = [(10, 5, 2, 1, 4), (10, 5, 2, 1, 0), (4, 3, 0, 0, 1)]
        self.assertEqual(summary('test', rows)[-7:], (1, 1, 2, 1, 2, 0, 4))

    def test_column_mapping_ignores_callbacks_made(self):
        cells = dict(L='21', N='6', P='8', R='3', U='4', X='3')
        self.assertEqual(counts(cells), (21, 6, 8, 3, 4))
        self.assertEqual(difference(counts(cells)), 0)
        for invalid in [None, '', '1.2', '-', '-1']:
            with self.assertRaises(ValueError):
                counts(dict(cells, R=invalid))

    def test_wrong_source_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Source has changed'):
            source_rows(HERE / 'batches.csv')

    def test_worked_case(self):
        with (HERE / 'batches.csv').open() as f:
            header, *rows = csv.reader(f)
        self.assertEqual(header[:2], ['batch', 'source_rows'])
        self.assertEqual([r[0] for r in rows], ['A', 'B', 'C'])
        self.assertEqual(sum(int(r[1]) for r in rows), 270)
        values = [tuple(map(int, r[2:])) for r in rows]
        self.assertEqual(list(map(difference, values)), [-117, 0, 173])
        self.assertEqual(totals(values), (2051215, 1191492, 464831, 125050, 269898))
        self.assertEqual(summary('area', values)[-2:], (56, 290))

    def test_england_rows_partition(self):
        with (HERE / 'results.csv').open() as f:
            _, *rows = csv.reader(f)
        england, coded, unassigned, area = [tuple(map(int, r[1:])) for r in rows]
        self.assertEqual(england, totals([coded, unassigned]))
        self.assertEqual(england[0], 5098)
        self.assertEqual(england[-7:], (4983, 106, 1662, 9, 453, 1209, 2115))
        self.assertEqual(area[-7:], (253, 15, 173, 2, 117, 56, 290))
        for row in (england, coded, unassigned, area):
            self.assertEqual(row[0], row[6] + row[7] + row[9])
            self.assertEqual(row[-2], sum(row[2:6]) - row[1])
            self.assertEqual(row[-1], row[8] + row[10])


if __name__ == '__main__':
    unittest.main()
