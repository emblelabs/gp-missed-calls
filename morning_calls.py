"""Compare 8–10 am with 10 am–noon in the matched September–October 2026 GP sample.

Contains information from NHS England, licenced under the current version of the
Open Government Licence. See README.md for source pages, credit and limitations.
"""
import argparse
import csv
import io
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
TABLE = ROOT / 'gp-morning-calls.csv'
ARCHIVES = {
    'september.zip': (
        'https://files.digital.nhs.uk/7E/33E844/Cloud%20Based%20Telephony%20By%20Day%20and%20Time%20-%20September%202026.zip',
        '90d8e12b13b2e42ed5a6f1a703ea0cafd7520c1fe93419b545924115b2490d2e',
        5001, 33681565, 3953552,
    ),
    'october.zip': (
        'https://files.digital.nhs.uk/17/305ED1/Cloud%20Based%20Telephony%20By%20Day%20and%20Time%20-%20October%202026.zip',
        'df09351a7dfd25d97fe1561a26ed6fe233a28624db7e79d5030e4b13d4fd6087',
        5004, 32820183, 3654786,
    ),
}
PERIODS = ('08:00-09:59', '10:00-11:59')
MEASURES = {'CBT001': 'inbound', 'CBT004': 'missed'}
COLUMNS = [f'{period}_{metric}' for period in ('sep', 'oct', 'both')
           for metric in ('fewer_inbound', 'fewer_inbound_more_missed')]


def month(name, directory):
    url, digest, practices, inbound, missed = ARCHIVES[name]
    if directory is None:
        with urlopen(url, timeout=60) as source:
            data = source.read()
    else:
        data = (directory / name).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'{name} differs from the pinned NHS file. Check for revisions.')
    national = Counter()
    counts = defaultdict(Counter)
    with ZipFile(io.BytesIO(data)) as archive:
        for member in archive.namelist():
            with archive.open(member) as stream:
                rows = csv.reader(io.TextIOWrapper(stream, encoding='utf-8-sig', newline=''))
                next(rows)
                for day, region, icb, _, _, practice, indicator, period, raw in rows:
                    if indicator not in MEASURES:
                        continue
                    metric = MEASURES[indicator]
                    value = float(raw)
                    if not value.is_integer() or value < 0:
                        raise ValueError(f'Invalid count in {member}')
                    national[metric] += int(value)
                    if practice == 'Unassigned':
                        continue  # Shared accounts cannot be attributed to one practice.
                    record = counts[practice, icb, region]
                    record[metric] += int(value)
                    if period in PERIODS and date.fromisoformat(day).weekday() < 5:
                        record[period, metric] += int(value)
    if (len(counts), national['inbound'], national['missed']) != (practices, inbound, missed):
        raise ValueError(f'Coverage or national totals differ in {name}')
    return counts


def compare(record):
    early, late = PERIODS
    fewer = record[early, 'inbound'] > record[late, 'inbound'] > 0
    return fewer, fewer and record[late, 'missed'] > record[early, 'missed']


def rebuild(directory):
    sep, octo = (month(name, directory) for name in ARCHIVES)
    groups = defaultdict(Counter)
    for key in sep.keys() & octo.keys():
        _, icb, region = key
        a, b = compare(sep[key]), compare(octo[key])
        both = (a[0] and b[0], a[1] and b[1])
        row = Counter(dict(zip(COLUMNS, a + b + both)))
        row['practices'] = 1
        for prefix, record in [('sep', sep[key]), ('oct', octo[key])]:
            for metric in MEASURES.values():
                row[f'{prefix}_{metric}'] = record[metric]
        for area in [('England', 'ENG'), ('Region', region), ('ICB', icb)]:
            groups[area].update(row)

    # Match the original study's practice counts and all-hours totals in every area.
    with (ROOT / 'gp-missed-calls.csv').open(encoding='utf-8', newline='') as source:
        original = list(csv.DictReader(source))
    if len(groups) != 44 or len(original) != 44:
        raise ValueError('Expected England, seven regions and 36 ICBs')
    result = io.StringIO()
    writer = csv.writer(result, lineterminator='\n')
    writer.writerow(['level', 'code', 'area', 'practices', *COLUMNS])
    for old in original:
        area = old['level'], old['code']
        totals = groups.pop(area)
        for field in ('practices', 'sep_inbound', 'sep_missed', 'oct_inbound', 'oct_missed'):
            if totals[field] != int(old[field]):
                raise ValueError(f'{area} differs from the matched study on {field}')
        writer.writerow([*area, old['area'], totals['practices'], *(totals[c] for c in COLUMNS)])
    return result.getvalue()


def check(text):
    rows = list(csv.DictReader(io.StringIO(text)))
    country, = [r for r in rows if r['level'] == 'England']
    if len(rows) != 44 or [int(country[c]) for c in ['practices', *COLUMNS]] != [
            4992, 3237, 1344, 3106, 1367, 2900, 869]:
        raise ValueError('Unexpected matched sample or England result')
    for level, n in [('Region', 7), ('ICB', 36)]:
        subset = [r for r in rows if r['level'] == level]
        if len(subset) != n or len({r['code'] for r in subset}) != n:
            raise ValueError(f'Unexpected geography for {level}')
        for field in ['practices', *COLUMNS]:
            if sum(int(r[field]) for r in subset) != int(country[field]):
                raise ValueError(f'{level} totals differ from England on {field}')
    for row in rows:
        n, a, x, b, y, both, repeated = [int(row[c]) for c in ['practices', *COLUMNS]]
        if not (0 <= x <= a <= n and 0 <= y <= b <= n and
                max(0, a + b - n) <= both <= min(a, b) and
                max(0, x + y - n) <= repeated <= min(x, y, both)):
            raise ValueError(f"Invalid subset counts in {row['code']}")
        if row['level'] == 'ICB' and not repeated:
            raise ValueError('Expected at least one repeated case in each ICB')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument('--download', action='store_true', help='Read both pinned NHS ZIPs in memory')
    sources.add_argument('--directory', type=Path, help='Read september.zip and october.zip locally')
    parser.add_argument('--output', type=Path, help='Save the rebuilt table instead of comparing it')
    args = parser.parse_args()
    if args.download or args.directory:
        table = rebuild(args.directory)
        check(table)
        if args.output:
            args.output.write_bytes(table.encode('utf-8'))
        elif table != TABLE.read_text(encoding='utf-8'):
            raise ValueError('Rebuilt CSV differs from the published table')
        print('Rebuilt 44 aggregate rows from the two pinned NHS archives.')
    elif args.output:
        parser.error('--output requires --directory or --download')
    else:
        check(TABLE.read_text(encoding='utf-8'))
    print('869 of 2,900 practices recorded more missed calls in the quieter window in both months.')
