"""Offline tests for build.py. No NHS workbooks required."""
import csv
import io
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import build


class Outcomes(unittest.TestCase):
    def test_rates_not_counts(self):
        # More answered calls and more missed calls, but both *shares* fell.
        row = build.compare((100, 55, 25, 10, 10), (200, 108, 52, 22, 18))
        self.assertEqual([row[k] for k in ('both_down', 'both_up', 'both_down_1pp',
                                           'reconciled_both_down')], [1, 1, 1, 1])
        self.assertEqual(row['answered_up'], 0)
        self.assertEqual(row['ivr_up'] + row['requested_up'] - row['both_up'], 1)

    def test_unequal_totals_do_not_define_new_calls(self):
        row = build.compare((100, 56, 25, 9, 10), (100, 55, 25, 10, 8))
        self.assertEqual(row['both_down'], 1)
        self.assertEqual(row['reconciled'], 0)
        self.assertEqual(row['reconciled_both_down'], 0)
        self.assertEqual(row['ivr_up'], 0)
        self.assertEqual(row['requested_up'], 1)

    def test_small_difference_and_boundary(self):
        sep = (1000, 560, 240, 100, 100)
        row = build.compare(sep, (1000, 551, 259, 100, 90))
        self.assertEqual(row['missed_down_1pp'], 1)
        self.assertEqual(row['both_down'], 1)
        self.assertEqual(row['both_down_1pp'], 0)
        self.assertEqual(build.compare(sep, (1000, 550, 260, 100, 90))['both_down_1pp'], 1)

    def test_exact_ties_and_zero_denominator(self):
        sep = (100, 60, 20, 10, 10)
        row = build.compare(sep, (200, 120, 54, 16, 10))
        self.assertEqual((row['missed_down'], row['answered_equal'], row['both_down']), (1, 1, 0))
        self.assertEqual(build.compare(sep, tuple(n * 2 for n in sep))['missed_down'], 0)
        with self.assertRaisesRegex(ValueError, 'positive inbound'):
            build.compare(sep, (0, 0, 0, 0, 0))

    def test_match_both_area_codes_and_practice(self):
        first = ('A', 'Area', 'R', 'Region', (100, 56, 25, 9, 10))
        later = ('A', 'Area', 'R', 'Region', (100, 57, 25, 10, 8))
        early = dict(stable=first, moved=first, changed=first, left=first)
        late = dict(stable=later, moved=('B', *later[1:]), changed=('A', 'Area', 'S', *later[3:]), new=later)
        rows = build.group(early, late)
        self.assertEqual([r['level'] for r in rows], ['England', 'ICB', 'Region'])
        for row in rows:
            self.assertEqual(row['practices'], 1)
            self.assertEqual(row['answered_up'], 1)
        self.assertNotIn(b'stable', build.render(rows))

    def test_unexpected_input_or_duplicate_key(self):
        with TemporaryDirectory() as tmp:
            name = next(iter(build.FILES))
            (Path(tmp) / name).write_bytes(b'changed source release')
            with self.assertRaisesRegex(ValueError, 'source revision'):
                build.load(Path(tmp), name)
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            build.unique_add({'A': False}, 'A', True)
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            build.index([dict(level='ICB', code='A')] * 2)

    def test_published_totals(self):
        data = build.OUTPUT.read_bytes()
        rows = list(csv.DictReader(io.StringIO(data.decode('utf-8'))))
        self.assertEqual(tuple(rows[0]), build.HEADERS)
        self.assertEqual(build.render(rows), data)
        lookup = build.index(rows)
        self.assertEqual(len(lookup), 44)
        country = lookup['England', 'ENG']
        for key, expected in dict(practices=4992, missed_down=2974, both_down=776, answered_up=2198,
                                  ivr_up=730, requested_up=401, both_up=355, reconciled=4871,
                                  reconciled_missed_down=2906, reconciled_both_down=759,
                                  missed_down_1pp=1672, both_down_1pp=169).items():
            self.assertEqual(int(country[key]), expected, key)
        for level in ('ICB', 'Region'):
            for key in build.COUNTS:
                self.assertEqual(sum(int(row[key]) for row in rows if row['level'] == level),
                                 int(country[key]), key)
        board = lookup['ICB', 'QYG']
        self.assertEqual([int(board[k]) for k in ('practices', 'missed_down', 'both_down')],
                         [226, 133, 58])


if __name__ == '__main__':
    unittest.main()
