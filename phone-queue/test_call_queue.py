"""Independent checks of the GP call exercise. No third-party packages needed."""
from collections import Counter, deque
import csv
from itertools import product
from pathlib import Path
import subprocess
import sys
import unittest

import call_queue as model


HERE = Path(__file__).resolve().parent
COLUMNS = ["arrivals_08%02d" % n for n in range(0, 30, 5)]


def by_minute(counts, desks):
    """Tick forward one minute at a time, separately queuing callers and free desks.

    This does not track a next-free time or assign future work. A desk joins the
    back of the idle queue as it becomes free. Releases at the same minute join
    in ascending desk order. Add the queue length each minute to find total wait.
    """
    idle = deque(range(1, desks + 1))
    pending = deque()
    occupied = {}
    starts = []
    caller_minutes = 0
    for minute in range(56):
        for desk in sorted(occupied):
            if occupied[desk] == minute:
                del occupied[desk]
                idle.append(desk)
        if minute < 30 and minute % 5 == 0:
            pending.extend([minute] * counts[minute // 5])
        while pending and idle:
            arrived, desk = pending.popleft(), idle.popleft()
            occupied[desk] = minute + 5
            starts.append((arrived, desk, minute, minute + 5))
        if minute == 30:
            in_call, waiting = len(occupied), len(pending)
        caller_minutes += len(pending)
    if occupied or pending or len(starts) != 6:
        raise AssertionError("Every call should have been handled by 08:55")
    return starts, caller_minutes, in_call, waiting


class QueueTest(unittest.TestCase):
    def test_all_arrival_patterns_and_two_capacities(self):
        # Independent enumeration of all nonnegative counts totalling six.
        all_cases = {x for x in product(range(7), repeat=6) if sum(x) == 6}
        generated = list(model.patterns())
        self.assertEqual(len(generated), 462)
        self.assertEqual(all_cases, set(generated))
        for desks in [1, 2]:
            histogram = Counter()
            for counts in generated:
                with self.subTest(desks=desks, counts=counts):
                    ref, total, in_call, waiting = by_minute(counts, desks)
                    observed = model.schedule(counts, desks)
                    self.assertEqual([(c.arrival, c.desk, c.start, c.finish)
                                      for c in observed], ref)
                    row = model.summary(counts, desks)
                    self.assertEqual(tuple(row[k] for k in COLUMNS), counts)
                    self.assertEqual(row["desks"], desks)
                    self.assertEqual(row["max_wait_min"], max(t - a for a, _, t, _ in ref))
                    self.assertEqual(row["total_wait_min"], total)
                    self.assertEqual(row["in_call_at_0830"], in_call)
                    self.assertEqual(row["waiting_at_0830"], waiting)
                    self.assertEqual(row["unfinished_at_0830"], in_call + waiting)
                    self.assertEqual(row["last_finish"], "08:%02d" % ref[-1][3])
                    histogram[in_call + waiting] += 1
            expected = [132, 165, 110, 44, 10, 1] if desks == 1 else [391, 46, 19, 5, 1]
            self.assertEqual(histogram, dict(enumerate(expected)))

    def test_examples(self):
        expected = {
            "even": [(0, 0, 0, "08:30"), (0, 0, 0, "08:30")],
            "opening": [(25, 75, 0, "08:30"), (10, 30, 0, "08:15")],
            "split": [(10, 30, 2, "08:40"), (5, 10, 1, "08:35")],
            "late": [(25, 75, 5, "08:55"), (10, 30, 4, "08:40")],
        }
        self.assertEqual(set(model.EXAMPLES.values()), set(expected))
        for counts, name in model.EXAMPLES.items():
            for desks in [1, 2]:
                row = model.summary(counts, desks)
                self.assertEqual(row["example"], name)
                self.assertEqual(tuple(row[k] for k in
                                       ["max_wait_min", "total_wait_min",
                                        "unfinished_at_0830", "last_finish"]),
                                 expected[name][desks - 1])

    def test_cutoff_and_desk_order(self):
        split = list(model.details((3, 0, 0, 0, 0, 3), 1))
        self.assertEqual([r["status_at_0830"] for r in split[-3:]],
                         ["finished", "in_call", "waiting"])
        even = model.schedule([1] * 6, 2)
        self.assertEqual([c.desk for c in even], [1, 2, 1, 2, 1, 2])
        opening = model.schedule((6, 0, 0, 0, 0, 0), 2)
        self.assertEqual([c.desk for c in opening], [1, 2, 1, 2, 1, 2])
        self.assertEqual([c.start for c in opening], [0, 0, 5, 5, 10, 10])

    def test_invalid_values(self):
        for bad in [[1] * 5, [2] * 6, [-1, 7, 0, 0, 0, 0], [1.0] * 6, [True] * 6]:
            with self.assertRaises(ValueError):
                model.schedule(bad, 1)
        for bad in [0, 3, False, 1.0, "2"]:
            with self.assertRaises(ValueError):
                model.schedule([1] * 6, bad)

    def test_published_files(self):
        for name, args, size in [("patterns.csv", [], 924),
                                 ("example_calls.csv", ["--calls"], 48)]:
            actual = subprocess.check_output([sys.executable, "-B", "call_queue.py", *args],
                                             cwd=HERE, text=True)
            self.assertEqual(actual, (HERE / name).read_text(encoding="utf-8"))
            rows = list(csv.DictReader(actual.splitlines()))
            self.assertEqual(len(rows), size)
            if args:
                self.assertEqual(Counter(r["example"] for r in rows),
                                 {k: 12 for k in model.EXAMPLES.values()})
                for counts, label in model.EXAMPLES.items():
                    for capacity in [1, 2]:
                        records = [r for r in rows if r["example"] == label
                                   and int(r["desks"]) == capacity]
                        ref = by_minute(counts, capacity)[0]
                        self.assertEqual(len(records), 6)
                        for i, (r, (a, d, start, end)) in enumerate(zip(records, ref), 1):
                            self.assertEqual(int(r["call"]), i)
                            self.assertEqual(int(r["desk"]), d)
                            self.assertEqual(r["arrival"], "08:%02d" % a)
                            self.assertEqual(r["start"], "08:%02d" % start)
                            self.assertEqual(r["finish"], "08:%02d" % end)
                            self.assertEqual(int(r["wait_min"]), start - a)
                            status = ("finished" if end <= 30 else
                                      "in_call" if start <= 30 else "waiting")
                            self.assertEqual(r["status_at_0830"], status)


if __name__ == "__main__":
    unittest.main()
