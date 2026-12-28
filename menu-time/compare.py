"""Join the verified October 2026 GP phone summary to the waiting-time totals."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from xml.etree import ElementTree
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'reconcile'))
from reconcile import HEADERS, SHA256, TOTALS, counts, csv_bytes, difference, totals

# NHS England, October 2026. See README.md for attribution, source and limits.
WAITS = HERE.parent / 'gp-phone-waits' / 'waits.csv'
WAITS_DIGEST = '8282237a98ccb62839c56c91482aad6f4fc511e7cca2991f09d8d7bf5cb5de24'


def table3(path):
    data = path.read_bytes()
    if sha256(data).hexdigest() != SHA256:
        raise ValueError('Check the October workbook version')
    with ZipFile(BytesIO(data)) as book:
        strings = [''.join(node.itertext()) for node in
                   ElementTree.fromstring(book.read('xl/sharedStrings.xml'))]
        sheet = ElementTree.fromstring(book.read('xl/worksheets/sheet5.xml'))
    groups = defaultdict(list)
    national = None
    for row in sheet.findall('{*}sheetData/{*}row'):
        n = int(row.get('r'))
        if n != 13 and not 15 <= n <= 5112:
            continue
        cells = {c.get('r').rstrip('0123456789'): c.findtext('{*}v') for c in row}
        if n == 13:
            national = counts(cells)
        else:
            groups[strings[int(cells['H'])]].append(counts(cells))
    if sum(map(len, groups.values())) != 5098 or national != TOTALS:
        raise ValueError('Check Table 3 coverage')
    areas = {code: totals(group) for code, group in groups.items()}
    if len(areas) != 37 or 'Unmapped' not in areas or totals(areas.values()) != national:
        raise ValueError('Check area totals against the England row')
    return {'England': national, **areas}


def report(areas, waits):
    yield ('code', 'area', *HEADERS, 'outcomes_minus_inbound', 'answered_within_120s',
           'menu_pct_inbound', 'missed_pct_inbound', 'within_120s_pct_answered')
    seen = set()
    for r in waits:
        if r['level'] not in ('England', 'ICB'):
            continue
        code = r['code']
        if code in seen or code not in areas:
            raise ValueError('Duplicate or unexpected area')
        seen.add(code)
        row = areas[code]
        inbound, answered, menu, _, missed = row
        if (answered, missed) != (int(r['answered']), int(r['missed'])):
            raise ValueError('Wait totals disagree with Table 3 for ' + code)
        fast = int(r['answered_within_120s'])
        if not 0 <= fast <= answered or fast != int(r['answered_0_60s']) + int(r['answered_61_120s']):
            raise ValueError('Check the two-minute count for ' + code)
        yield (code, r['area'], *row, difference(row), fast, f'{100*menu/inbound:.4f}',
               f'{100*missed/inbound:.4f}', f'{100*fast/answered:.4f}')
    if seen != set(areas):
        raise ValueError('Missing waiting-time area')


def build(path):
    if sha256(WAITS.read_bytes()).hexdigest() != WAITS_DIGEST:
        raise ValueError('Rebuild the original October waits first')
    with WAITS.open(encoding='utf-8', newline='') as f:
        return csv_bytes(report(table3(path), csv.DictReader(f)))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('workbook', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    output = build(args.workbook)
    if args.check:
        if output != (HERE / 'comparison.csv').read_bytes():
            sys.exit('Check comparison.csv')
        print('Matched England, 36 integrated care boards and the unmapped group.')
    else:
        sys.stdout.buffer.write(output)
