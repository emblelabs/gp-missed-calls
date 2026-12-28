"""Run with python3 -B test_ranking.py /path/to/october/files -v."""
import csv
from decimal import Decimal
from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import ranking as r

HERE = Path(__file__).resolve().parent
INPUT = HERE
if __name__ == "__main__" and len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
    INPUT = Path(sys.argv.pop(1)).resolve()


class Ranking(unittest.TestCase):
    def test_exact_coverage_before_rounding(self):
        rows = [r.Board("below", "", 799999, 1000000, 30, 20),
                r.Board("equal", "", 4, 5, 30, 20)]
        self.assertEqual(r.rankings(rows, 80), ([rows[1]], [rows[1]]))

    def test_tie_and_close_values(self):
        rows = [r.Board(name, "", 1, 1, n, 1000000)
                for name, n in [("Z", 1100001), ("B", 1100000), ("A", 1100000)]]
        for order in r.rankings(rows, 0):
            self.assertEqual([a.code for a in order], ["Z", "A", "B"])

    def test_saved_example(self):
        with (HERE / "areas.csv").open(newline="", encoding="utf-8") as f:
            records = list(csv.DictReader(f))
        self.assertEqual(len(records), 36)
        self.assertEqual(sum(int(a["in_scope"]) for a in records), 30)
        for key, codes, total in [("rank_pct", ["QWU","QOC","QT1","QWO"], "21230.25"),
                                  ("rank_extra", ["Z9B2Z","QOP","QWO","QHM"], "40300.00")]:
            top = sorted((a for a in records if a[key]), key=lambda a: int(a[key]))[:4]
            self.assertEqual([a["code"] for a in top], codes)
            self.assertEqual(sum(Decimal(a["extra_per_monday"]) for a in top), Decimal(total))

    def test_reject_changed_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in r.DIGESTS:
                with self.assertRaisesRegex(ValueError, "Missing"):
                    list(r.rows(folder, name))
                (folder / name).write_bytes(b"month,changed\n")
                with self.assertRaisesRegex(ValueError, "File changed"):
                    list(r.rows(folder, name))

    def test_bad_coverage(self):
        for value in ("-1", "101", "80.1"):
            p = subprocess.run([sys.executable, "-B", str(HERE / "ranking.py"),
                                str(INPUT), "--coverage", value], capture_output=True)
            self.assertEqual(p.returncode, 2)
            self.assertFalse(p.stdout)


class SourceRecords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.areas = r.load(INPUT)

    def test_rebuild_every_row(self):
        rebuilt = r.as_csv(self.areas, 80)
        self.assertEqual(rebuilt, (HERE / "areas.csv").read_text(encoding="utf-8"))

    def test_every_coverage_floor(self):
        for floor in range(101):
            rows = list(csv.DictReader(StringIO(r.as_csv(self.areas, floor))))
            eligible = [x for x in rows if int(x["reporting"])*100 >= floor*int(x["eligible"])]
            self.assertEqual(len(rows), 36)
            for x in rows:
                if x not in eligible:
                    self.assertEqual((x["in_scope"], x["rank_pct"], x["rank_extra"]), ("0", "", ""))
            for field in ("rank_pct", "rank_extra"):
                self.assertEqual(sorted(int(x[field]) for x in eligible), list(range(1, len(eligible)+1)))

    def test_overlap_by_floor(self):
        for floor, count, shared in [(0, 36, set()), (80, 30, {"QWO"}), (90, 17, {"QMF", "QT1", "QWU"})]:
            a,b = r.rankings(self.areas, floor)
            self.assertEqual(len(a), count)
            self.assertEqual({x.code for x in a[:4]} & {x.code for x in b[:4]}, shared)

    def test_too_few_eligible(self):
        result = subprocess.check_output([sys.executable, "-B", str(HERE / "ranking.py"),
                                          str(INPUT), "--coverage", "100"])
        self.assertIn(b"1 of 36", result)
        self.assertIn(b"Too few boards", result)
        self.assertNotIn(b"On both lists", result)


if __name__ == "__main__":
    unittest.main()
