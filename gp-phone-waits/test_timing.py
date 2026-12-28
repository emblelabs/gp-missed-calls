"""Run python3 -B test_timing.py [path/to/waits.csv] offline."""
import csv
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import timing

SOURCE = timing.DEFAULT


class Timing(unittest.TestCase):
    def setUp(self):
        with SOURCE.open(encoding="utf-8-sig", newline="") as source:
            self.source = list(csv.DictReader(source))

    def test_saved_table(self):
        actual = timing.render(timing.load(SOURCE))
        self.assertEqual(actual, Path(__file__).with_name("timing.csv").read_text(encoding="utf-8"))

    def test_thresholds_by_subtraction(self):
        out = {(r["level"], r["code"]): r for r in timing.summarize(self.source)}
        self.assertEqual(len(out), 44)
        for r in self.source:
            key = (r["level"], r["code"])
            if key[1] == "Unmapped":
                self.assertNotIn(key, out)
                continue
            area = out[key]
            self.assertEqual(area["area"], r["area"])
            for name in ("missed", "answered"):
                total = int(r[name])
                self.assertEqual(area[name + "_over_60s"], total - int(r[name + "_0_60s"]))
                self.assertEqual(area[name + "_over_120s"], total - int(r[name + "_within_120s"]))
                self.assertEqual(area[name + "_over_300s"], int(r[name + "_over_300s"]))
                self.assertEqual(area[name + "_61_120s"],
                                 area[name + "_over_60s"] - area[name + "_over_120s"])

    def test_national_and_board_findings(self):
        rows = timing.load(SOURCE)
        england, = [r for r in rows if r["level"] == "England"]
        boards = [r for r in rows if r["level"] == "ICB"]
        self.assertEqual(len(boards), 36)
        self.assertEqual(england["missed"], 3654786)
        self.assertEqual(england["answered"], 18140267)
        for seconds, missed, answered, majority in [
            (60, 1792380, 9987739, 18), (120, 1199230, 7435913, 0), (300, 593450, 3873381, 0)
        ]:
            key = f"missed_over_{seconds}s"
            self.assertEqual(england[key], missed)
            self.assertEqual(england[f"answered_over_{seconds}s"], answered)
            self.assertEqual(sum(2 * r[key] > r["missed"] for r in boards), majority)
        ratios = sorted((r["answered_61_120s"] / r["missed_61_120s"], r["code"]) for r in boards)
        self.assertEqual(ratios[0], (25951 / 10856, "QVV"))
        self.assertEqual(ratios[-1], (47081 / 5476, "QGH"))
        self.assertEqual(england["answered_per_missed_61_120s"], "4.3022")

    def test_zero_is_distinct_from_unknown(self):
        row = self.source[0]
        for k in row:
            if k.startswith("missed"):
                row[k] = "0"
        result = timing.compare(row)
        self.assertEqual(result["missed_over_60s"], 0)
        self.assertEqual(result["missed_over_60s_pct"], "")
        self.assertEqual(result["answered_per_missed_61_120s"], "")

    def test_invalid_or_incomplete_counts(self):
        for bad in ["", "-1", "15.5", "1"]:
            with self.assertRaises(ValueError):
                timing.compare(dict(self.source[0], missed_61_120s=bad))
        with self.assertRaises(ValueError):
            timing.summarize(self.source + [self.source[0]])
        with self.assertRaises(ValueError):
            timing.summarize([r for r in self.source if r["code"] != "Unmapped"])

    def test_breakdown_must_reconcile(self):
        r = next(r for r in self.source if r["level"] == "Region" and r["code"] == "Unmapped")
        for k in ("missed", "missed_over_300s"):
            r[k] = str(int(r[k]) + 1)
        with self.assertRaisesRegex(ValueError, "Region counts disagree"):
            timing.summarize(self.source)

    def test_source_edition_and_line_endings(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "input.csv"
            text = SOURCE.read_text(encoding="utf-8-sig")
            path.write_bytes(text.replace("\n", "\r\n").encode())
            self.assertEqual(timing.load(path), timing.load(SOURCE))
            path.write_bytes(text.replace("QVV", "OTHER").encode())
            with self.assertRaises(ValueError):
                timing.load(path)


if __name__ == "__main__":
    if len(sys.argv) == 2 and not sys.argv[1].startswith("-"):
        SOURCE = Path(sys.argv.pop())
    unittest.main()
