"""Compare two ways of choosing four areas to review. Python 3.10+, standard library."""
import argparse
import csv
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys

# Emble Labs, GP phone access in England, October 2026. See README for NHS England credit.
ACCESS = "gp-phone-access-oct-2026.csv"
VOLUME = "gp-weekday-calls-oct-2026.csv"
DIGESTS = {
    ACCESS: "2e330f0551b27ef2b60b29d171556dac13220984a96ab1c6bf083fe0a56cec62",
    VOLUME: "085321b6bcb3f074728d15b25a6ebbacee6d51aee1c69a71e0017f2b8112d075",
}
OPEN, LATER = "08:00-09:59", "10:00-11:59"
LIMIT = 4


@dataclass(frozen=True)
class Board:
    code: str
    name: str
    reporting: int
    eligible: int
    opening: int
    later: int

    @property
    def coverage(self):
        return Fraction(100 * self.reporting, self.eligible)

    @property
    def extra(self):
        return Fraction(self.opening - self.later, 4)

    @property
    def increase(self):
        return Fraction(100 * (self.opening - self.later), self.later)


def rows(folder, name):
    path = folder / name
    if not path.is_file():
        raise ValueError("Missing " + name + ". Extract both CSV files into the input folder.")
    with path.open("rb") as stream:
        raw = stream.read(100_001)
    if sha256(raw).hexdigest() != DIGESTS[name]:
        raise ValueError("File changed: " + name + ". Use the original October 2026 CSV.")
    for row in csv.DictReader(StringIO(raw.decode("utf-8"))):
        if (row["month"] == "2026-10" and row["geography_type"] == "ICB"
                and row["geography_code"] != "Unmapped"):
            yield row


def load(folder):
    totals = {}
    for row in rows(folder, VOLUME):
        slot = row["time_category"]
        if row["weekday"] != "Monday" or slot not in (OPEN, LATER):
            continue
        key = row["geography_code"], slot
        if row["weekday_occurrences"] != "4" or key in totals:
            raise ValueError("Expected one four-Monday total per area and time band.")
        totals[key] = int(row["inbound_calls"])
    areas = []
    for row in rows(folder, ACCESS):
        code = row["geography_code"]
        areas.append(Board(code, row["geography_name"], int(row["reporting_practices"]),
                           int(row["eligible_practices"]), totals[code, OPEN], totals[code, LATER]))
    if len(areas) != 36 or len({a.code for a in areas}) != 36 or len(totals) != 72:
        raise ValueError("Expected 36 named boards with both Monday time bands.")
    return sorted(areas, key=lambda a: a.code)


def rankings(areas, floor):
    eligible = [a for a in areas if a.coverage >= floor]
    # Rank exact fractions. Use geography code to break an exact tie.
    relative = sorted(eligible, key=lambda a: (-a.increase, a.code))
    absolute = sorted(eligible, key=lambda a: (-a.extra, a.code))
    return relative, absolute


def as_csv(areas, floor):
    relative, absolute = rankings(areas, floor)
    ranks = [{a.code: n for n, a in enumerate(order, 1)} for order in (relative, absolute)]
    out = StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow("code area reporting eligible coverage_pct minimum_coverage_pct "
                    "in_scope monday_count calls_08_10_total calls_10_12_total "
                    "extra_per_monday increase_pct rank_pct rank_extra".split())
    for a in areas:
        writer.writerow([a.code, a.name, a.reporting, a.eligible, f"{float(a.coverage):.4f}",
                         floor, int(a.code in ranks[0]), 4, a.opening, a.later,
                         f"{float(a.extra):.2f}", f"{float(a.increase):.4f}",
                         ranks[0].get(a.code, ""), ranks[1].get(a.code, "")])
    return out.getvalue()


def describe(areas, floor):
    relative, absolute = rankings(areas, floor)
    print(f"{len(relative)} of {len(areas)} boards meet {floor}% reporting coverage.")
    if len(relative) < LIMIT:
        print("Too few boards for two four-area lists. Lower --coverage or inspect --csv.")
        return
    print("8–10 am compared with 10 am–noon, four Mondays in October 2026")
    for title, top in (("Largest percentage increase", relative[:LIMIT]),
                       ("Most additional calls", absolute[:LIMIT])):
        print("\n" + title)
        for a in top:
            print(f"{a.code:5s}  {float(a.increase):6.2f}%  {float(a.extra):10,.2f}  {a.name}")
        print(f"Additional inbound calls per Monday across this list: {float(sum(a.extra for a in top)):,.2f}")
    shared = sorted(a.code for a in relative[:LIMIT] if a in absolute[:LIMIT])
    print("\nOn both lists: " + (", ".join(shared) or "none"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="folder containing the two original CSVs")
    parser.add_argument("--coverage", type=int, default=80, help="minimum reporting percentage, 0–100")
    parser.add_argument("--csv", action="store_true", help="print all 36 rows as CSV")
    args = parser.parse_args()
    if not 0 <= args.coverage <= 100:
        parser.error("--coverage must be between 0 and 100")
    try:
        areas = load(args.folder)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Cannot read study: {exc}\n")
    if args.csv:
        sys.stdout.write(as_csv(areas, args.coverage))
    else:
        describe(areas, args.coverage)


if __name__ == "__main__":
    main()
