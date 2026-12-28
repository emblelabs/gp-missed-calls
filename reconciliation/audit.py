"""Reconcile Emble Labs' October 2026 phone report using only local public files."""
import argparse
import csv
import hashlib
from collections import Counter, defaultdict
from html.parser import HTMLParser
from io import StringIO
from pathlib import Path

ACCESS = 'gp-phone-access-oct-2026.csv'
WAITS = 'gp-call-waits-oct-2026.csv'
VOLUME = 'gp-weekday-calls-oct-2026.csv'
PIN = {
    ACCESS: '2e330f0551b27ef2b60b29d171556dac13220984a96ab1c6bf083fe0a56cec62',
    WAITS: '8282237a98ccb62839c56c91482aad6f4fc511e7cca2991f09d8d7bf5cb5de24',
    VOLUME: '085321b6bcb3f074728d15b25a6ebbacee6d51aee1c69a71e0017f2b8112d075',
}
ENGLAND = ('England', 'England')
DAYS = dict(Monday=4, Tuesday=4, Wednesday=4, Thursday=5, Friday=5)
TIMES = ['08:00-09:59', '10:00-11:59', '12:00-13:59', '14:00-15:59', '16:00-17:59']
COUNTS = ['morning_within_120_seconds', 'morning_answered', 'later_within_120_seconds',
          'later_answered', 'reporting_practices', 'eligible_practices']
OUTCOMES = ['all_hours_inbound', 'all_hours_missed', 'all_hours_callbacks_requested']
BANDS = [state + '_' + end for state in ['answered', 'missed']
         for end in ['0_60s', '61_120s', '121_300s', 'over_300s']]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(folder, name):
    data = (folder / name).read_bytes()
    require(hashlib.sha256(data).hexdigest() == PIN[name], f'Check source version: {name}')
    return list(csv.DictReader(StringIO(data.decode('utf-8'))))


def index(rows, level, code):
    table = {}
    for row in rows:
        key = row[level], row[code]
        require(key not in table, f'Duplicate area {key}')
        table[key] = row
    return table


def join_counts(access, waits):
    """Keep England, regions and boards separate. Include both unmapped buckets."""
    require(access.keys() == waits.keys(), 'Mismatched area keys')
    require(Counter(k[0] for k in access) == {'England': 1, 'Region': 8, 'ICB': 37}, 'Area coverage')
    for key, row in access.items():
        other = waits[key]
        require(row['month'] == '2026-10' and row['geography_name'] == other['area'], f'Scope {key}')
        require(row['all_hours_missed'] == other['missed'], f'Missed count {key}')
        for status in ['answered', 'missed']:
            count = sum(int(other[field]) for field in BANDS if field.startswith(status))
            require(count == int(other[status]), f'Wait bands for {status} {key}')

    results = []
    for match in ['level_and_code', 'code_only']:
        # Second join deliberately omits geography level. Group by left side.
        for level in ['England', 'Region', 'ICB']:
            pairs = [(a, w) for (area, code), a in access.items() if area == level
                     for (kind, name), w in waits.items()
                     if name == code and (match == 'code_only' or kind == area)]
            totals = [sum(int(pair[i][f]) for pair in pairs) for i, f in [
                (0, 'all_hours_inbound'), (0, 'all_hours_missed'), (1, 'missed'), (1, 'missed_over_300s')]]
            if match == 'level_and_code' and level != 'England':
                require(totals == results[0][3:], f'{level} does not reconcile to England')
            results.append([match, level, len(pairs), *totals])
    return results


class Report(HTMLParser):
    """Capture the published area rows and two national sentences before JavaScript."""
    def __init__(self):
        super().__init__()
        self.level = self.key = self.paragraph = None
        self.rows, self.notes = {}, {}

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == 'tbody':
            self.level = attr.get('data-level')
        if tag == 'tr' and 'data-code' in attr:
            self.key = self.level, attr['data-code']
            require(self.key not in self.rows, f'Duplicate report row {self.key}')
            self.rows[self.key] = attr, []
        if self.key and tag in ('th', 'td'):
            self.rows[self.key][1].append('')
        if tag == 'p' and attr.get('id') in ('outcome-counts', 'wait-reading'):
            self.paragraph = attr['id']
            require(self.paragraph not in self.notes, 'Duplicate national sentence')
            self.notes[self.paragraph] = ''

    def handle_data(self, text):
        if self.key and self.rows[self.key][1]:
            self.rows[self.key][1][-1] += text
        if self.paragraph:
            self.notes[self.paragraph] += text

    def handle_endtag(self, tag):
        if tag == 'tr':
            self.key = None
        if tag == 'tbody':
            self.level = None
        if tag == 'p':
            self.paragraph = None


def compare(access, waits, volumes, html):
    page = Report()
    page.feed(html)
    page.close()
    slots = defaultdict(dict)
    for row in volumes:
        key = row['geography_type'], row['geography_code']
        day, hour = row['weekday'], row['time_category']
        require(row['month'] == '2026-10' and row['geography_name'] == access[key]['geography_name'],
                f'Weekday scope {key}')
        require(day in DAYS and hour in TIMES and int(row['weekday_occurrences']) == DAYS[day],
                f'Unknown window {key}')
        require((day, hour) not in slots[key], f'Duplicate window {key}')
        slots[key][day, hour] = row['inbound_calls']
    named = {k for k in access if k[1] != 'Unmapped'}
    require(len(named) == 44 and named == page.rows.keys() == slots.keys(), 'Published area coverage')
    for key in sorted(named):
        attr, cells = page.rows[key]
        row = access[key]
        require(len(slots[key]) == 25, f'Missing window {key}')
        volume = [slots[key][d, t] for d in DAYS for t in TIMES]
        for field, values in [('counts', [row[f] for f in COUNTS]),
                              ('outcomes', [row[f] for f in OUTCOMES]),
                              ('waits', [waits[key][f] for f in BANDS]), ('volume', volume)]:
            require(attr['data-' + field] == ','.join(values), f'Published {field} {key}')
        label = row['geography_name'].removeprefix('NHS ').removesuffix(' INTEGRATED CARE BOARD')
        label = label.title().replace(' And ', ' and ').replace(' Of ', ' of ').replace(' The ', ' the ')
        a, b, c, d, reporting, eligible = [int(row[f]) for f in COUNTS]
        calls, missed, requested = [int(row[f]) for f in OUTCOMES]
        monday = (int(volume[0]) + 2) // 4
        expected = [label, f'{a/b:.1%}', f'{c/d:.1%}', f'{reporting:,} / {eligible:,}',
                    f'{missed/calls:.1%}', f'{requested:,}', f'{monday:,}']
        require([cell.strip() for cell in cells] == expected, f'Displayed values {key}')
    calls, missed, requested = [int(access[ENGLAND][f]) for f in OUTCOMES]
    long = int(waits[ENGLAND]['missed_over_300s'])
    require(page.notes['wait-reading'] == (
        f'In England, the wait exceeded five minutes for {long:,} of {missed:,} missed calls '
        f'({long/missed:.1%}).'), 'National wait statement')
    require(page.notes['outcome-counts'] == (
        f'England recorded {missed:,} missed calls out of {calls:,} inbound calls ({missed/calls:.1%}). '
        f'Callers requested a virtual-queue callback {requested:,} times.'), 'National outcome statement')


def audit(folder):
    access = index(read(folder, ACCESS), 'geography_type', 'geography_code')
    waits = index(read(folder, WAITS), 'level', 'code')
    results = join_counts(access, waits)
    compare(access, waits, read(folder, VOLUME), (folder / 'report.html').read_text(encoding='utf-8'))
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='Directory containing the three CSV files and report.html')
    args = parser.parse_args()
    try:
        rows = audit(args.folder)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f'Report check failed: {exc}\n')
    print('join,level,pairs,inbound,missed_access,missed_waits,missed_over_300s')
    for record in rows:
        print(','.join(map(str, record)))
