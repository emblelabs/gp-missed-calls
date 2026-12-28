"""Reproduce the September–October 2026 GP call outcomes from four local NHS files.

Contains information from NHS England, licenced under the current version of the
Open Government Licence. See README.md for credit, source links and limitations.
"""
import argparse
import csv
import io
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
from pathlib import Path

from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
CONTROL = HERE.parent / 'gp-missed-calls.csv'
OUTPUT = HERE / 'areas.csv'
FILES = {
    'september-outcomes.xlsx': '4efac1b32e995b3835e04b3c8e05be75fbf38092b0d1b59b07be667d6e7b6c59',
    'september-coverage.xlsx': '4fc7d7c9174fc859e0d42ccd93e3838d12f307e6cffd6703e22d1ffbb95c72ed',
    'october-outcomes.xlsx': '24715ea10fe1af7b057306234984715b1bb5ca208bff91e24deccf23cc0901d7',
    'october-coverage.xlsx': '687c09012606d22939a9dfaca81de29566d38e609f4409958b647fb1e020eddc',
}
CALLS = ('inbound', 'answered', 'ivr', 'requested', 'missed')
COUNTS = ('practices', *(f'{m}_{name}' for m in ('sep', 'oct') for name in CALLS),
          'missed_down', 'answered_up', 'answered_equal', 'both_down', 'ivr_up',
          'requested_up', 'both_up', 'reconciled', 'reconciled_missed_down',
          'reconciled_both_down', 'missed_down_1pp', 'both_down_1pp')
HEADERS = ('level', 'code', 'area', *COUNTS)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(folder, name):
    data = (folder / name).read_bytes()
    require(sha256(data).hexdigest() == FILES[name], f'Unexpected source revision for {name}')
    return load_workbook(io.BytesIO(data), data_only=True, read_only=True)


def unique_add(records, key, value):
    require(key and key not in records, 'Missing or duplicate key')
    records[key] = value


def dated(sheet, month):
    for row in sheet.values:
        if isinstance(row[0], datetime):
            require((row[0].year, row[0].month) == (2026, month), 'Wrong publication month')
            yield row


def read_month(folder, name, month):
    coverage = load(folder, name + '-coverage.xlsx')
    included = {}
    try:
        for row in dated(coverage['Table 1'], month):
            unique_add(included, row[1], row[12:14] == ('Yes', 'No'))
    finally:
        coverage.close()
    book = load(folder, name + '-outcomes.xlsx')
    practices = {}
    totals = [0] * 5
    try:
        national = [r[2] for r in book['Table 1'].values]
        for r in dated(book['Table 3'], month):
            counts = tuple(r[i] for i in (11, 13, 15, 17, 20))
            require(counts[0] > 0 and all(type(n) is int and 0 <= n <= counts[0] for n in counts),
                    'Missing or impossible call counts')
            totals = [a + b for a, b in zip(totals, counts)]
            # Only the all-reporter check includes the repeated Unassigned rows.
            if r[1] != 'Unassigned':
                unique_add(practices, r[1], (r[7], r[8], r[9], r[10], counts))
        require(totals == [national[i] for i in (18, 21, 22, 23, 32)], 'National totals differ')
        require(practices.keys() == {key for key, ok in included.items() if ok}, 'Coverage mismatch')
    finally:
        book.close()
    return practices


def compare(sep, octo):
    """Share changes for one practice. Use inbound attempts in each month."""
    base = sep[0] * octo[0]
    require(sep[0] > 0 and octo[0] > 0, 'Two positive inbound counts required')
    answered, ivr, requests, missed = (
        b * sep[0] - a * octo[0] for a, b in zip(sep[1:], octo[1:]))
    lost = missed < 0
    both = lost and answered < 0
    balanced = all(sum(month[1:]) == month[0] for month in (sep, octo))
    point = -100 * missed >= base
    flags = dict(
        missed_down=lost, answered_up=lost and answered > 0,
        answered_equal=lost and answered == 0, both_down=both,
        ivr_up=both and ivr > 0, requested_up=both and requests > 0,
        both_up=both and ivr > 0 and requests > 0, reconciled=balanced,
        reconciled_missed_down=balanced and lost, reconciled_both_down=balanced and both,
        missed_down_1pp=point, both_down_1pp=point and -100 * answered >= base)
    return dict(practices=1, **{'sep_' + k: v for k, v in zip(CALLS, sep)},
                **{'oct_' + k: v for k, v in zip(CALLS, octo)},
                **{k: int(v) for k, v in flags.items()})


def group(sep, octo):
    counts = defaultdict(Counter)
    for key in sorted(sep.keys() & octo.keys()):
        a, b = sep[key], octo[key]
        if (a[0], a[2]) != (b[0], b[2]):
            continue
        result = compare(a[-1], b[-1])
        for area in [('England', 'ENG', 'England'), ('Region', b[2], b[3]), ('ICB', b[0], b[1])]:
            counts[area].update(result)
    return [dict(level=level, code=code, area=name, **values)
            for (level, code, name), values in sorted(counts.items())]


def index(rows):
    result = {}
    for row in rows:
        unique_add(result, (row['level'], row['code']), row)
    return result


def check(rows, control):
    current = index(rows)
    with control.open(encoding='utf-8', newline='') as f:
        reference = index(csv.DictReader(f))
    require(current.keys() == reference.keys() and len(current) == 44, 'Different areas')
    for key, r in current.items():
        old = reference[key]
        require(r['area'] == old['area'], 'Area changed')
        for field in ('practices', 'sep_inbound', 'oct_inbound', 'sep_missed', 'oct_missed', 'missed_down'):
            require(r[field] == int(old['rate_down' if field == 'missed_down' else field]),
                    f'{key} differs from matched series for {field}')
        require(r['answered_up'] + r['answered_equal'] + r['both_down'] == r['missed_down'],
                'Answer groups differ')
    national = current['England', 'ENG']
    for level, n in [('Region', 7), ('ICB', 36)]:
        area = [r for r in rows if r['level'] == level]
        require(len(area) == n, f'Unexpected {level} count')
        for field in COUNTS:
            require(sum(r[field] for r in area) == national[field], f'{level} sum differs for {field}')


def render(rows):
    text = io.StringIO(newline='')
    out = csv.DictWriter(text, fieldnames=HEADERS, lineterminator='\n')
    out.writeheader()
    out.writerows(rows)
    return text.getvalue().encode('utf-8')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', type=Path, help='Directory with the four source XLSX files')
    cli.add_argument('--control', type=Path, default=CONTROL, help='Original matched series CSV')
    cli.add_argument('--output', type=Path, default=OUTPUT)
    cli.add_argument('--check', action='store_true', help='Compare with published CSV without writing')
    args = cli.parse_args()
    rows = group(read_month(args.folder, 'september', 9), read_month(args.folder, 'october', 10))
    check(rows, args.control)
    data = render(rows)
    if args.check:
        require(data == args.output.read_bytes(), 'Comparison differs from the published CSV')
    else:
        args.output.write_bytes(data)
    total = index(rows)['England', 'ENG']
    print(f"{len(rows)} areas checked. Both shares fell at {total['both_down']} of "
          f"{total['missed_down']} practices with a lower missed share.")


if __name__ == '__main__':
    main()
