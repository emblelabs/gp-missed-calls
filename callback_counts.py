"""Do equal monthly virtual callback counts also match day by day?

Contains information from NHS England, licenced under the current version of the
Open Government Licence. See README.md for source pages, credit and limitations.
The files count requests and calls made. They do not link those events to people.
"""
import argparse
import csv
import io
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

from morning_calls import ARCHIVES, ROOT

TABLE = ROOT / 'gp-virtual-callbacks.csv'
REQUEST, MADE = 'CBT005', 'CBT006'
NATIONAL = {
    'september.zip': ('2026-09', 2670810, 2661045),
    'october.zip': ('2026-10', 2537289, 2527225),
}


def read_month(name, directory):
    url, digest, practices, inbound, missed = ARCHIVES[name]
    month, requested, made = NATIONAL[name]
    if directory is None:
        with urlopen(url, timeout=60) as source:
            data = source.read()
    else:
        data = (directory / name).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'{name} differs from the pinned NHS file. Check for revisions.')

    national = Counter()
    active = set()
    by_date = defaultdict(lambda: defaultdict(Counter))
    with ZipFile(io.BytesIO(data)) as archive:
        for member in archive.namelist():
            with archive.open(member) as stream:
                rows = csv.reader(io.TextIOWrapper(stream, encoding='utf-8-sig', newline=''))
                next(rows)
                for day, region, icb, _, _, practice, indicator, _, raw in rows:
                    if indicator not in ('CBT001', 'CBT004', REQUEST, MADE):
                        continue
                    value = float(raw)
                    if not day.startswith(month + '-') or not value.is_integer() or value < 0:
                        raise ValueError(f'Unexpected month or count in {member}')
                    national[indicator] += int(value)
                    if practice == 'Unassigned':
                        continue
                    key = practice, icb, region
                    if indicator in ('CBT001', 'CBT004'):
                        active.add(key)  # Same inclusion rule as morning_calls.py.
                    else:
                        # Pool every time band, including weekends, before comparing days.
                        by_date[key][day][indicator] += int(value)
    if (len(active), national['CBT001'], national['CBT004'], national[REQUEST], national[MADE]) != (
            practices, inbound, missed, requested, made):
        raise ValueError(f'Unexpected practice coverage or national totals in {name}')
    return active, national, by_date


def positive_pair(counts):
    return all(key in counts and counts[key] > 0 for key in (REQUEST, MADE))


def summarize(month, national, cohort, by_date):
    result = dict(month=month, national_requested=national[REQUEST], national_made=national[MADE],
                  matched_practices=len(cohort), positive_monthly_pairs=0, monthly_equal=0,
                  equal_with_paired_day=0, equal_with_unequal_day=0, equal_with_both_directions=0)
    for practice in cohort:
        days = by_date.get(practice, {}).values()
        totals = Counter()
        for counts in days:
            totals.update(counts)  # Include one-sided dates in the reported monthly sums.
        if not positive_pair(totals):
            continue
        result['positive_monthly_pairs'] += 1
        if totals[REQUEST] != totals[MADE]:
            continue
        result['monthly_equal'] += 1
        # A missing or zero counter never qualifies for the daily comparison.
        gaps = [d[MADE] - d[REQUEST] for d in days if positive_pair(d)]
        if gaps:
            result['equal_with_paired_day'] += 1
            result['equal_with_unequal_day'] += any(gaps)
            result['equal_with_both_directions'] += min(gaps) < 0 < max(gaps)
    return result


def rebuild(directory=None):
    months = {name: read_month(name, directory) for name in NATIONAL}
    matched = set.intersection(*(values[0] for values in months.values()))
    if len(matched) != 4992:
        raise ValueError('Unexpected matched practice count')
    rows = [summarize(NATIONAL[name][0], national, matched, daily)
            for name, (_, national, daily) in months.items()]
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=rows[0].keys(), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-directory', type=Path, help='Read the two pinned ZIPs locally instead of downloading')
    parser.add_argument('--output', type=Path, help='Write a new table instead of verifying the published CSV')
    args = parser.parse_args()
    table = rebuild(args.source_directory)
    if args.output:
        args.output.write_bytes(table.encode('utf-8'))
    elif table.encode('utf-8') != TABLE.read_bytes():
        raise SystemExit('Rebuilt CSV differs from the published table.')
    print(table, end='')
