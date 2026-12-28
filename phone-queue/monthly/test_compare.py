"""Run from this folder with python3 -B -m unittest test_compare."""
from collections import Counter
import io
import unittest
from pathlib import Path

from compare import PREMIUM, ULTIMATE, charge, compare, write_table


class PlanTest(unittest.TestCase):
    def test_subscription_and_first_extra_minute(self):
        for plan, fee, allowance in [(PREMIUM, 3000, 100), (ULTIMATE, 12000, 450)]:
            self.assertEqual(charge(0, plan), fee)
            self.assertEqual(charge(allowance, plan), fee)
            self.assertEqual(charge(allowance + 1, plan), fee + 30)
            self.assertEqual(charge(400, plan), 12000)

    def test_never_treat_unknown_as_idle(self):
        for value in (None, "", -1, True, 0.5, "450"):
            with self.assertRaises(ValueError):
                compare(value, 600)
            with self.assertRaises(ValueError):
                compare(300, value)

    def test_examples(self):
        for first, second, premium, ultimate, lower, gap in [
            (450, 450, "270.00", "240.00", "Ultimate", "30.00"),
            (300, 600, "270.00", "285.00", "Premium", "15.00"),
            (349, 551, "270.00", "270.30", "Premium", "0.30"),
            (350, 550, "270.00", "270.00", "Equal", "0.00"),
            (351, 549, "270.00", "269.70", "Ultimate", "0.30"),
            (0, 900, "300.00", "375.00", "Premium", "75.00"),
            (0, 0, "60.00", "240.00", "Premium", "180.00"),
        ]:
            self.assertEqual(compare(first, second)[2:], (premium, ultimate, lower, gap))

    def test_reset_does_not_depend_on_month_order(self):
        totals = Counter()
        for first in range(901):
            a, b = first, 900 - first
            result = compare(a, b)[2:]
            self.assertEqual(result, compare(b, a)[2:])
            totals[result[2]] += 1
        self.assertEqual(totals, {"Premium": 700, "Equal": 2, "Ultimate": 199})

    def test_all_published_rows(self):
        stream = io.StringIO()
        write_table(stream)
        saved = Path(__file__).with_name("splits.csv").read_text(encoding="utf-8")
        self.assertEqual(stream.getvalue(), saved)

    def test_custom_months(self):
        stream = io.StringIO()
        write_table(stream, [420, 520])
        self.assertEqual(stream.getvalue().splitlines()[1], "420,520,282.00,261.00,Ultimate,21.00")


if __name__ == "__main__":
    unittest.main()
