"""Run from this folder with python3 -B test_audit.py path/to/inputs."""
import sys
import tempfile
import unittest
from pathlib import Path

import audit

INPUT = Path(__file__).resolve().parent / "inputs"


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.access = audit.read(INPUT, audit.ACCESS)
        cls.waits = audit.read(INPUT, audit.WAITS)
        cls.volumes = audit.read(INPUT, audit.VOLUME)
        cls.html = (INPUT / 'report.html').read_text(encoding='utf-8')
        cls.a = audit.index(cls.access, 'geography_type', 'geography_code')
        cls.w = audit.index(cls.waits, 'level', 'code')

    def test_live_capture_and_join(self):
        rows = audit.audit(INPUT)
        self.assertEqual([r[2] for r in rows], [1, 8, 37, 1, 9, 38])
        for r in rows[:3]:
            self.assertEqual(r[3:], [32820183, 3654786, 3654786, 593450])
        self.assertEqual(rows[-1][3:], [33156352, 3698257, 3691341, 600783])
        self.assertEqual(rows[-2][3:], [33089349, 3691341, 3698257, 602085])

    def test_order_independent(self):
        a = audit.index(reversed(self.access), 'geography_type', 'geography_code')
        self.assertEqual(audit.join_counts(a, self.w), audit.join_counts(self.a, self.w))
        audit.compare(a, self.w, reversed(self.volumes), self.html)

    def test_duplicate_area(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate area'):
            audit.index(self.waits + self.waits[:1], 'level', 'code')

    def test_incomplete_mappings(self):
        w = self.w.copy()
        del w['ICB', 'Unmapped']
        with self.assertRaisesRegex(ValueError, 'Mismatched'):
            audit.join_counts(self.a, w)

    def test_missing_volume_period(self):
        with self.assertRaisesRegex(ValueError, 'Missing window'):
            audit.compare(self.a, self.w, self.volumes[:-1], self.html)

    def test_input_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / audit.ACCESS).write_bytes((INPUT / audit.ACCESS).read_bytes() + b'\n')
            with self.assertRaisesRegex(ValueError, 'source version'):
                audit.audit(Path(tmp))

    def test_changed_unmapped_count_breaks_rollup(self):
        key = ('ICB', 'Unmapped')
        a = self.a.copy()
        a[key] = dict(a[key], all_hours_inbound='336168')
        with self.assertRaisesRegex(ValueError, 'ICB does not reconcile'):
            audit.join_counts(a, self.w)

    def test_rendered_numbers(self):
        for old, new, reason in [
            ('593,450 of 3,654,786', '600,783 of 3,654,786', 'National wait statement'),
            ('32,820,183 inbound', '33,156,352 inbound', 'National outcome statement'),
            ('data-code="QKK"', 'data-code="QOX"', 'Duplicate report row'),
            ('<td>11.1%</td>', '<td>11.2%</td>', 'Displayed values'),
            ('data-waits="8152528,', 'data-waits="8152527,', 'Published waits'),
            ('data-volume="2225064,', 'data-volume="2225063,', 'Published volume'),
            ('data-outcomes="32820183,', 'data-outcomes="32820184,', 'Published outcomes'),
            ('data-counts="2465061,', 'data-counts="2465060,', 'Published counts'),
        ]:
            with self.subTest(reason=reason):
                self.assertIn(old, self.html)
                with self.assertRaisesRegex(ValueError, reason):
                    audit.compare(self.a, self.w, self.volumes, self.html.replace(old, new, 1))


if __name__ == '__main__':
    if len(sys.argv) > 1 and not sys.argv[1].startswith('-'):
        INPUT = Path(sys.argv.pop(1))
    unittest.main()
