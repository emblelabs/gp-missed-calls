"""Compare three fictional callback runs. Python 3.9+, no third-party packages."""

import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent
QUERY = (HERE / "coverage.sql").read_text(encoding="utf-8")
SCENARIOS = ("retry", "no_reply", "acknowledged")


def sample():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript((HERE / "sample.sql").read_text(encoding="utf-8"))
    return db


def snapshot(db, scenario, minute):
    rows = db.execute(QUERY, {"scenario": scenario, "cutoff": minute}).fetchall()
    return {
        "requests": len(rows),
        "attempts": sum(row["attempts"] for row in rows),
        "tried": sum(row["attempts"] > 0 for row in rows),
        "reached": sum(row["first_ack"] is not None for row in rows),
        "untouched": [row["request_id"] for row in rows if not row["attempts"]],
        "unconfirmed": [row["request_id"] for row in rows
                        if row["attempts"] and row["first_ack"] is None],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--minute", type=int, default=15, help="inclusive cutoff (default 15)")
    minute = parser.parse_args().minute
    if minute < 0:
        parser.error("Use a minute of zero or later.")
    print(f"Fictional callback runs through minute {minute}")
    print(f"{'Run':<14} {'Requests':>8} {'Attempts':>9} {'Tried':>6} {'Reached':>8}")
    with closing(sample()) as db:
        for name in SCENARIOS:
            s = snapshot(db, name, minute)
            print(f"{name:<14} {s['requests']:>8} {s['attempts']:>9} {s['tried']:>6} {s['reached']:>8}")
            if s["untouched"]:
                print("  No attempt for", ", ".join(s["untouched"]))
            if s["unconfirmed"]:
                print("  Tried without acknowledgement for", ", ".join(s["unconfirmed"]))


if __name__ == "__main__":
    main()
