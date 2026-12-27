"""Reproduce Emble Labs' six-call GP reception exercise with Python 3.10+.

    python3 -B call_queue.py > patterns.csv
    python3 -B call_queue.py --calls > example_calls.csv
    python3 -B call_queue.py --desks 2 --pattern 3 0 0 0 0 3 --calls
    python3 -B -m unittest -v test_call_queue

All calls are fictional administrative requests, each requiring five uninterrupted
minutes with a receptionist. One or two desks start free at 08:00. Work continues
after 08:30 until every caller has finished. The 462 arrival patterns are possible
schedules on this grid, with no probabilities assigned. They are not observed
demand, a staffing recommendation, or a measurement of any phone service.

Wait means time from arrival to the start of human help. Compare staying on hold
with a callback that keeps exactly the same place and connects instantly. In this
idealised comparison both use the same schedule. A callback changes time on hold
but cannot make a desk free earlier. Ask suppliers to show actual start times,
failed attempts and who owns each unfinished request. This model excludes retries,
unanswered callbacks, dial time, interruptions, abandonment and priority changes.
"""

import argparse
import csv
from dataclasses import dataclass
from itertools import combinations_with_replacement
import sys


MARKS = (0, 5, 10, 15, 20, 25)  # Minutes since 08:00.
CALLS = 6
DURATION = 5
CUTOFF = 30
EXAMPLES = {
    (1, 1, 1, 1, 1, 1): "even",
    (6, 0, 0, 0, 0, 0): "opening",
    (3, 0, 0, 0, 0, 3): "split",
    (0, 0, 0, 0, 0, 6): "late",
}


def clock(minutes: int) -> str:
    """All six calls finish before 09:00, even if they arrive on the last mark."""
    return f"08:{minutes:02d}"


def patterns():
    # A sorted list of six arrival marks uniquely identifies a count vector.
    # No extra weight for the number of ways to label callers at the same time.
    for times in combinations_with_replacement(MARKS, CALLS):
        yield tuple(times.count(mark) for mark in MARKS)


@dataclass(frozen=True)
class Call:
    arrival: int
    desk: int
    start: int
    finish: int

    @property
    def wait(self):
        return self.start - self.arrival

    @property
    def status(self):
        # A desk freed at 08:30 can take another caller at 08:30.
        if self.finish <= CUTOFF:
            return "finished"
        if self.start <= CUTOFF:
            return "in_call"
        return "waiting"


def schedule(counts, desks: int) -> list[Call]:
    """Serve in arrival order. Break ties by earliest free time, then desk ID."""
    counts = tuple(counts)
    if (len(counts) != len(MARKS)
            or any(type(n) is not int or n < 0 for n in counts)
            or sum(counts) != CALLS):
        raise ValueError("Supply six nonnegative integer counts totalling six.")
    if type(desks) is not int or desks not in (1, 2):
        raise ValueError("Choose one or two desks.")

    free = [0] * desks
    calls = []
    for arrival, number in zip(MARKS, counts):
        for _ in range(number):
            # min retains the first desk on equal free times, including at opening.
            desk = min(range(desks), key=free.__getitem__)
            start = max(arrival, free[desk])
            free[desk] = start + DURATION
            calls.append(Call(arrival, desk + 1, start, free[desk]))
    return calls


def summary(counts, desks):
    counts = tuple(counts)
    calls = schedule(counts, desks)
    return {
        "example": EXAMPLES.get(counts, ""),
        "desks": desks,
        **{f"arrivals_08{m:02d}": n for m, n in zip(MARKS, counts)},
        "max_wait_min": max(c.wait for c in calls),
        "total_wait_min": sum(c.wait for c in calls),
        "unfinished_at_0830": sum(c.finish > CUTOFF for c in calls),
        "in_call_at_0830": sum(c.status == "in_call" for c in calls),
        "waiting_at_0830": sum(c.status == "waiting" for c in calls),
        "last_finish": clock(max(c.finish for c in calls)),
    }


def details(counts, desks):
    counts = tuple(counts)
    for i, c in enumerate(schedule(counts, desks), start=1):
        yield {
            "example": EXAMPLES.get(counts, ""),
            "desks": desks,
            "call": i,  # Numbered within one pattern and desk count.
            "arrival": clock(c.arrival),
            "desk": c.desk,
            "start": clock(c.start),
            "finish": clock(c.finish),
            "wait_min": c.wait,
            "status_at_0830": c.status,
        }


def main():
    parser = argparse.ArgumentParser(description="Six calls at GP reception. Write CSV to stdout.")
    parser.add_argument("--desks", type=int, choices=(1, 2), help="Default is to run both desk counts.")
    parser.add_argument("--calls", action="store_true",
                        help="Show individual calls for the four examples or a supplied pattern.")
    parser.add_argument("--pattern", nargs=6, type=int, metavar="N",
                        help="Arrival counts at 08:00, 08:05, …, 08:25. Must total six.")
    args = parser.parse_args()
    if args.pattern is not None:
        if min(args.pattern) < 0 or sum(args.pattern) != CALLS:
            parser.error("Arrival counts must be nonnegative and total six.")
        cases = [tuple(args.pattern)]
    else:
        cases = EXAMPLES if args.calls else patterns()
    capacities = (args.desks,) if args.desks else (1, 2)
    writer = None
    for case in cases:
        for n in capacities:
            rows = details(case, n) if args.calls else [summary(case, n)]
            for row in rows:
                if writer is None:
                    writer = csv.DictWriter(sys.stdout, fieldnames=list(row), lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)


if __name__ == "__main__":
    main()
