"""Offline checks for the virtual callback table."""
import csv
import io
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import callback_counts as study


def counts(requested=None, made=None):
    return {key: value for key, value in ((study.REQUEST, requested), (study.MADE, made))
            if value is not None}


class TestCallbacks(unittest.TestCase):
    def test_eligibility_and_directions(self):
        records = {
            'equal': {1: counts(2, 2), 2: counts(3, 3)},
            'offset': {1: counts(2, 1), 2: counts(1, 2)},
            'one-sided': {1: counts(3), 2: counts(None, 3)},
            'different': {1: counts(1, 2), 2: counts(1, 3)},
            'zero': {1: counts(0, 0)},
            'missing': {1: counts(1)},
            'outside': {1: counts(4, 4)},
        }
        keys = (set(records) - {'outside'}) | {'absent'}
        row = study.summarize('month', counts(15, 17), keys, records)
        self.assertEqual(row['matched_practices'], 7)
        self.assertEqual(row['positive_monthly_pairs'], 4)
        self.assertEqual(row['monthly_equal'], 3)
        self.assertEqual(row['equal_with_paired_day'], 2)
        self.assertEqual(row['equal_with_unequal_day'], 1)
        self.assertEqual(row['equal_with_both_directions'], 1)

    def test_one_sided_day_contributes_only_to_month(self):
        row = study.summarize('month', counts(4, 4), {'a'},
                              {'a': {1: counts(1, 4), 2: counts(3)}})
        self.assertEqual(row['equal_with_unequal_day'], 1)
        self.assertEqual(row['equal_with_both_directions'], 0)

    def test_time_bands_pool_even_on_weekends(self):
        data = io.BytesIO()
        with ZipFile(data, 'w') as archive:
            archive.writestr('sample.csv', 'header\n' + ''.join(
                f'2026-09-05,R,I,,,P,{metric},{slot},{n}.0\n' for metric, slot, n in [
                    ('CBT001', '06:00-07:59', 8), ('CBT004', '08:00-09:59', 2),
                    ('CBT005', '08:00-09:59', 3), ('CBT006', '08:00-09:59', 1),
                    ('CBT006', '10:00-11:59', 2)])
                + '2026-09-05,R,I,,,Unassigned,CBT005,06:00-07:59,5.0\n')
        name = 'sample.zip'
        meta = ('unused', sha256(data.getvalue()).hexdigest(), 1, 8, 2)
        with patch.dict(study.ARCHIVES, {name: meta}), patch.dict(study.NATIONAL, {name: ('2026-09', 8, 3)}), \
                patch.object(Path, 'read_bytes', return_value=data.getvalue()) as read:
            active, national, daily = study.read_month(name, Path('.'))
            row = study.summarize('month', national, active, daily)
            self.assertEqual(row['national_requested'], 8)
            self.assertEqual(row['positive_monthly_pairs'], 1)
            self.assertEqual(row['equal_with_paired_day'], 1)
            self.assertEqual(row['equal_with_unequal_day'], 0)
            read.return_value = b'changed archive'
            with self.assertRaisesRegex(ValueError, 'pinned NHS file'):
                study.read_month(name, Path('.'))

    def test_reference_counts(self):
        with study.TABLE.open(encoding='utf-8', newline='') as f:
            rows = list(csv.reader(f))[1:]
        self.assertEqual(rows, [
            ['2026-09', '2670810', '2661045', '4992', '4340', '3912', '3912', '6', '6'],
            ['2026-10', '2537289', '2527225', '4992', '4322', '3915', '3915', '4', '4'],
        ])


if __name__ == '__main__':
    unittest.main()
