"""Audit the October 2026 waiting time comparison using two tables and the NHS source.
Python 3.10+. No network access. Writes one CSV to standard output.
"""

import sys
import csv
import io
import zipfile
import hashlib
from pathlib import Path
from collections import defaultdict
from fractions import Fraction

HASH = "7d03f11976f1b0d9f02ee82275cbde1602974da02b613f819dc7ed01cab97a8e"
NATIONAL = ("England", "England")
CATEGORIES = ["Core_8_10", "Core_10_1830", "Non-Core"]
FAST = {"0", "1_30", "31_60", "61_90", "91_120"}


def need(check, problem):
    if not check:
        raise ValueError(problem)


def table(path, keys):
    out = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            key = tuple(r[k] for k in keys)
            need(key not in out, "Duplicate " + str(key))
            out[key] = r
    need(len(out) == 46, "October table must include all 46 rows")
    return out


def read_archive(archive):
    need(
        hashlib.sha256(Path(archive).read_bytes()).hexdigest() == HASH,
        "Use the original Calls Answered Metric ZIP",
    )
    rows = defaultdict(lambda: [0] * 6)
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            with z.open(name) as stream:
                for r in csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig")):
                    need(
                        r["Date"].startswith("2026-10-") and r["Indicator"] == "CBT003",
                        "Unexpected date or metric",
                    )
                    ix = CATEGORIES.index(r["Core_Category"]) * 2
                    n = float(r["Value"])
                    need(n.is_integer() and n >= 0, "Invalid count")
                    n = int(n)
                    fast = n if r["Wait_Time"] in FAST else 0
                    for key in (
                        NATIONAL,
                        ("ICB", r["ICB_CODE"]),
                        ("Region", r["REGION_CODE"]),
                    ):
                        v = rows[key]
                        v[ix] += fast
                        v[ix + 1] += n
    return rows


def calculate(access, waits, archive):
    a = table(access, ("geography_type", "geography_code"))
    w = table(waits, ("level", "code"))
    raw = read_archive(archive)
    need(a.keys() == w.keys() == raw.keys(), "Source geography differs")
    data = {}
    for key, row in a.items():
        need(row["month"] == "2026-10", "Unexpected month")
        pairs = list(
            map(
                int,
                [
                    row["morning_within_120_seconds"],
                    row["morning_answered"],
                    row["later_within_120_seconds"],
                    row["later_answered"],
                ],
            )
        )
        need(pairs == raw[key][:4], "Core agreement failed " + str(key))
        e, d = pairs[0] + pairs[2], pairs[1] + pairs[3]
        n, m, inbound = (
            int(w[key]["answered_within_120s"]),
            int(w[key]["answered"]),
            int(row["all_hours_inbound"]),
        )
        need(
            [n - e, m - d] == raw[key][4:],
            "Core plus Non-Core agreement failed " + str(key),
        )
        need(
            0 < e <= d <= m <= inbound and 0 < n <= m and 0 <= n - e <= m - d,
            "Count bounds " + str(key),
        )
        data[key] = (e, d, n - e, m - d, n, m, inbound)
    for level, count in [("ICB", 36), ("Region", 7)]:
        rows = [v for k, v in data.items() if k[0] == level]
        need(len(rows) == count + 1 and (level, "Unmapped") in data, level + " rows")
        need(
            tuple(map(sum, zip(*rows))) == data[NATIONAL],
            level + " total minus England is nonzero",
        )

    def shares(t):
        return (Fraction(t[0], t[1]), Fraction(t[4], t[5]), Fraction(t[4], t[6]))

    nation = shares(data[NATIONAL])
    for key, t in data.items():
        rates = shares(t)
        comparison = tuple(
            "above" if x > y else "below" if x < y else "same"
            for x, y in zip(rates, nation)
        )
        yield (
            *key,
            a[key]["geography_name"],
            *t,
            *(f"{float(x * 100):.6f}" for x in rates),
            *comparison,
        )


def main():
    rows = list(calculate(*sys.argv[1:]))
    icbs = [r for r in rows if r[0] == "ICB" and r[1] != "Unmapped"]
    need(len(icbs) == 36, "ICB sample")
    print(
        "PASS 46 rows. Core + Non-Core verified on all rows against NHS England CBT003. England matches all regions and all boards separately, including the appropriate Unmapped row.",
        file=sys.stderr,
    )
    print("England", next(r for r in rows if r[0] == "England"), file=sys.stderr)
    for i in [-3, -2, -1]:
        print(
            "ICBs above England",
            sum(r[i] == "above" for r in icbs),
            "of 36. Different side from all-hours / answered:",
            [r[1] for r in icbs if r[i] != r[-2]],
            file=sys.stderr,
        )
    print(
        "Largest change by time window",
        max(icbs, key=lambda r: abs(Fraction(r[3], r[4]) - Fraction(r[7], r[8]))),
        file=sys.stderr,
    )
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        "level code area core_fast core_answered noncore_fast noncore_answered all_fast all_answered all_inbound core_fast_pct_answered all_fast_pct_answered all_fast_pct_inbound core_vs_england all_answered_vs_england all_inbound_vs_england".split()
    )
    writer.writerows(rows)


if __name__ == "__main__":
    main()
