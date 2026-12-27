"""Rebuild matched and full missed-call counts from two NHS England releases.

Save the original Day and Time ZIPs as september.zip and october.zip, then run
python3 -B sources.py DIRECTORY > scope.csv

Contains information from NHS England, licenced under the current version
of the Open Government Licence.
https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/
https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/september-2026
https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026

Counts cover all dates and time bands. Each row is a separate geography.
England includes calls without an assigned board. Never sum it with the boards.
"""

import argparse
import calendar
import csv
import hashlib
import io
import sys
import zipfile
from collections import defaultdict
from pathlib import Path


MONTHS = (
    ("September", 9, 5001, "90d8e12b13b2e42ed5a6f1a703ea0cafd7520c1fe93419b545924115b2490d2e"),
    ("October", 10, 5004, "df09351a7dfd25d97fe1561a26ed6fe233a28624db7e79d5030e4b13d4fd6087"),
)
REGIONS = ("Y56", "Y58", "Y59", "Y60", "Y61", "Y62", "Y63", "Unmapped")
COLUMNS = (
    "Date", "REGION_CODE", "ICB_CODE", "SUB_ICB_LOCATION_CODE", "PCN_CODE",
    "PRACTICE_CODE", "Indicator", "Time_Category", "Value",
)
OUTPUT = (
    "code", "practices", "sep_missed", "sep_inbound", "oct_missed", "oct_inbound",
    "full_sep_missed", "full_sep_inbound", "full_oct_missed", "full_oct_inbound",
)
INDEX = {"CBT004": 0, "CBT001": 1}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(directory, name, month, expected_practices, digest):
    raw = (directory / (name.lower() + ".zip")).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == digest, f"Use the original {name} archive")
    files = {
        f"Cloud Based Telephony By Day and Time - {name} 2026_{region}.csv": region
        for region in REGIONS
    }
    dates = {
        f"2026-{month:02d}-{day:02d}"
        for day in range(1, calendar.monthrange(2026, month)[1] + 1)
    }
    observed = set()
    full = defaultdict(lambda: [0, 0])
    individual = defaultdict(lambda: [0, 0])
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        require(sorted(archive.namelist()) == sorted(files), f"Unexpected files in {name}")
        for member, region in files.items():
            with archive.open(member) as stream:
                rows = csv.reader(io.TextIOWrapper(stream, encoding="utf-8-sig"), strict=True)
                require(tuple(next(rows)) == COLUMNS, f"Unexpected columns in {member}")
                for row in rows:
                    day, area, board, _, _, practice, indicator, _, value = row
                    if day not in dates or area != region:
                        raise ValueError(f"Check dates and region in {member}")
                    observed.add(day)
                    if indicator not in INDEX:
                        continue
                    n = float(value)
                    require(n.is_integer() and n >= 0, "Expected whole, nonnegative calls")
                    col = INDEX[indicator]
                    count = int(n)
                    full["ENG"][col] += count
                    if board != "Unmapped":
                        full[board][col] += count
                    # Grouped accounts cannot be matched to individual practices.
                    if practice != "Unassigned":
                        individual[practice, board, area][col] += count

    require(observed == dates, f"Missing dates in {name}")
    codes = {key[0] for key in individual}
    require(len(individual) == len(codes) == expected_practices, f"Check {name} practice keys")
    require(len(full) == 37, f"Check {name} board count")
    for missed, inbound in individual.values():
        require(0 <= missed <= inbound and inbound > 0, "Invalid practice counts")
    return individual, full


def build(directory):
    require(directory.is_dir(), "Supply a directory containing both ZIP files")
    (sep, full_sep), (october, full_oct) = [load(directory, *m) for m in MONTHS]
    # Only separately reported practices with the same code, board and region qualify.
    matched = set(sep) & set(october)
    require(len(matched) == 4992, "Unexpected number of matched practices")
    groups = defaultdict(list)
    for key in matched:
        groups[key[1]].append(key)
    groups["ENG"] = list(matched)
    require(set(groups) == set(full_sep) == set(full_oct), "Geography mismatch")
    output = []
    for code in ["ENG"] + sorted(set(groups) - {"ENG"}):
        keys = groups[code]
        counts = [sum(data[k][i] for k in keys) for data in (sep, october) for i in (0, 1)]
        output.append([code, len(keys), *counts, *full_sep[code], *full_oct[code]])
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Rebuild the 37 area rows from NHS England.")
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        result = build(args.directory)
    except (OSError, ValueError, zipfile.BadZipFile, csv.Error) as exc:
        parser.error(str(exc))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(OUTPUT)
    writer.writerows(result)
