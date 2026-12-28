"""Compare GP wait thresholds using October 2026 all-hours England data.

Run python3 -B timing.py [path/to/waits.csv] > timing.csv
Each row describes recorded waits. It does not predict callback offers or take-up.
"""
import argparse
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys

DEFAULT = Path(__file__).with_name("waits.csv")
OCTOBER = "8282237a98ccb62839c56c91482aad6f4fc511e7cca2991f09d8d7bf5cb5de24"
OUTCOMES = ("missed", "answered")
BANDS = ("0_60s", "61_120s", "121_300s", "over_300s")
LIMITS = (60, 120, 300)


def count(row, key):
    value = row.get(key)
    if not value or not value.isascii() or not value.isdecimal():
        raise ValueError(f"Expected a whole nonnegative count in {key}")
    return int(value)


def compare(row):
    result = {k: row[k] for k in ("level", "code", "area")}
    for name in OUTCOMES:
        counts = [count(row, f"{name}_{part}") for part in BANDS]
        total = count(row, name)
        if total != sum(counts) or count(row, name + "_within_120s") != sum(counts[:2]):
            raise ValueError(f"Check {name} wait bands for {row['code']}")
        result[name] = total
        for index, seconds in enumerate(LIMITS, 1):
            # A wait equal to the threshold is outside the comparison.
            later = sum(counts[index:])
            col = f"{name}_over_{seconds}s"
            result[col] = later
            result[col + "_pct"] = f"{100 * later / total:.4f}" if total else ""
        result[name + "_61_120s"] = counts[1]
    missed = result["missed_61_120s"]
    answered = result["answered_61_120s"]
    result["answered_per_missed_61_120s"] = f"{answered / missed:.4f}" if missed else ""
    return result


def summarize(rows):
    data = {}
    for row in rows:
        key = row["level"], row["code"]
        if key in data:
            raise ValueError(f"Repeated geography: {key}")
        data[key] = compare(row)
    england = data.get(("England", "England"))
    if not england or len(data) != 46:
        raise ValueError("Expected England and both complete geographic breakdowns")
    for level, named in (("ICB", 36), ("Region", 7)):
        group = [r for r in data.values() if r["level"] == level]
        if len(group) != named + 1 or (level, "Unmapped") not in data:
            raise ValueError(f"Missing {level} or unmapped records")
        # Reconcile each breakdown independently. Never pool regions and boards.
        for key, value in england.items():
            if isinstance(value, int) and sum(r[key] for r in group) != value:
                raise ValueError(f"{level} counts disagree with England for {key}")
    return [v for (_, code), v in data.items() if code != "Unmapped"]


def load(path):
    # Require this edition of the data, allowing local checkout line endings.
    text = path.read_text(encoding="utf-8-sig")
    if sha256(text.encode()).hexdigest() != OCTOBER:
        raise ValueError("Use the October 2026 waits.csv from this study")
    return summarize(csv.DictReader(StringIO(text)))


def render(rows):
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=DEFAULT)
    try:
        sys.stdout.buffer.write(render(load(parser.parse_args().source)).encode("utf8"))
    except (OSError, ValueError) as error:
        parser.error(str(error))
