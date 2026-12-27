"""Check NHS England's October 2026 phone outcomes. Python 3.10+, standard library."""
import argparse
import csv
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from xml.etree import ElementTree
from zipfile import ZipFile

# NHS England, Cloud Based Telephony Publication Summary October 2026, Table 3.
# Contains information from NHS England, licenced under the current version
# of the Open Government Licence. See README.md for source, definitions and licence.
SHA256 = '24715ea10fe1af7b057306234984715b1bb5ca208bff91e24deccf23cc0901d7'
HEADERS = ('inbound', 'answered', 'ended_in_menu', 'callbacks_requested', 'missed')
TOTALS = (32820183, 18140267, 8489050, 2537289, 3654786)
HERE = Path(__file__).resolve().parent


def counts(cells):
    # Do not include column X, callbacks made, as a fifth inbound outcome.
    result = []
    for column in 'LNPRU':
        value = cells.get(column)
        if not value or not value.isdecimal():
            raise ValueError('Missing or invalid call count')
        result.append(int(value))
    return tuple(result)


def source_rows(path):
    data = path.read_bytes()
    if sha256(data).hexdigest() != SHA256:
        raise ValueError('Source has changed. Check the release before reporting.')
    # Read only the published workbook with the byte fingerprint above.
    with ZipFile(BytesIO(data)) as book:
        strings = [''.join(node.itertext()) for node in
                   ElementTree.fromstring(book.read('xl/sharedStrings.xml'))]
        sheet = ElementTree.fromstring(book.read('xl/worksheets/sheet5.xml'))
    rows = []
    national = None
    for row in sheet.findall('{*}sheetData/{*}row'):
        number = int(row.get('r'))
        if number != 13 and not 15 <= number <= 5112:
            continue
        cells = {c.get('r').rstrip('0123456789'): c.findtext('{*}v') for c in row}
        if number == 13:
            national = counts(cells)
            continue
        if cells.get('A') != '46296':  # 1 October 2026 in the source workbook
            raise ValueError('Unexpected reporting month')
        shared = strings[int(cells['B'])] == 'Unassigned'
        area = strings[int(cells['H'])] == 'QHM'
        rows.append((shared, area, counts(cells)))
    if len(rows) != 5098 or national != TOTALS or totals([r for _, _, r in rows]) != national:
        raise ValueError('Check the Table 3 rows and national totals')
    return rows


def totals(group):
    return tuple(map(sum, zip(*group, strict=True)))


def difference(row):
    return sum(row[1:]) - row[0]


def summary(label, group):
    gaps = [difference(row) for row in group]
    above = [g for g in gaps if g > 0]
    below = [-g for g in gaps if g < 0]
    return (label, len(group), *totals(group), gaps.count(0), len(above), sum(above),
            len(below), sum(below), sum(gaps), sum(map(abs, gaps)))


def report(rows, exercise=False):
    all_rows = [r for _, _, r in rows]
    local = [r for _, area, r in rows if area]
    if exercise:
        # Keep each sign together so opposing differences survive aggregation.
        yield ('batch', 'source_rows', *HEADERS)
        for label, sign in [('A', -1), ('B', 0), ('C', 1)]:
            group = [r for r in local if (difference(r) > 0) - (difference(r) < 0) == sign]
            yield (label, len(group), *totals(group))
        return
    yield ('scope', 'rows', *HEADERS, 'exact_rows', 'rows_above', 'excess',
           'rows_below', 'shortfall', 'net_difference', 'sum_absolute_differences')
    yield summary('England', all_rows)
    yield summary('England practice code', [r for shared, _, r in rows if not shared])
    yield summary('England Unassigned', [r for shared, _, r in rows if shared])
    yield summary('North East and North Cumbria', local)


def csv_bytes(rows):
    from io import StringIO
    buf = StringIO(newline='')
    csv.writer(buf, lineterminator='\n').writerows(rows)
    return buf.getvalue().encode('utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workbook', type=Path)
    parser.add_argument('--check', action='store_true', help='Compare both saved CSV files')
    parser.add_argument('--exercise', action='store_true', help='Print the three buyer batches')
    args = parser.parse_args()
    records = source_rows(args.workbook)
    if args.check:
        for exercise, name in [(False, 'results.csv'), (True, 'batches.csv')]:
            if csv_bytes(report(records, exercise)) != (HERE / name).read_bytes():
                sys.exit('Mismatch in ' + name)
            print(name, 'matches')
    else:
        sys.stdout.buffer.write(csv_bytes(report(records, args.exercise)))
