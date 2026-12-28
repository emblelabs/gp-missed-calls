"""Compare pooled and practice call peaks for October 2026. Python 3.10+.

Emble Labs. Contains information from NHS England, licenced under the current
version of the Open Government Licence.
https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/
https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice/october-2026
No network requests. No individual practice rows are exported.
"""
import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass, field
from datetime import date
from hashlib import sha256
from io import BytesIO, TextIOWrapper
from pathlib import Path
import re
import sys
from zipfile import ZipFile

SOURCE = ('https://files.digital.nhs.uk/17/305ED1/'
          'Cloud%20Based%20Telephony%20By%20Day%20and%20Time%20-%20October%202026.zip')
SHA256 = 'df09351a7dfd25d97fe1561a26ed6fe233a28624db7e79d5030e4b13d4fd6087'
HEADER = 'Date REGION_CODE ICB_CODE SUB_ICB_LOCATION_CODE PCN_CODE PRACTICE_CODE Indicator Time_Category Value'.split()
INBOUND, MISSED = 'CBT001', 'CBT004'
DAYS = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri')
WINDOWS = {f'{h:02}:00-{h+1:02}:59': i for i, h in enumerate(range(8, 18, 2))}
DATES = {date(2026, 10, d).isoformat(): date(2026, 10, d).weekday() for d in range(1, 32)}
OCCURRENCES = Counter(DATES.values())
INDEX = range(25)
COLUMNS = ('pcn_code', 'practices', 'network_inbound_peak', 'network_missed_peak',
           'local_missed_ties', 'local_inbound_match', 'covered', 'not_covered',
           'covered_by_missed', 'covered_by_either')


@dataclass
class Practice:
    geography: tuple
    inbound: list = field(default_factory=lambda: [0] * 25)
    missed: list = field(default_factory=lambda: [0] * 25)
    # One bit per calendar date. An explicit zero is still an observed record.
    observed: list = field(default_factory=lambda: [0] * 50)

    def add(self, stamp, measure, window, count):
        dow = DATES[stamp]
        if dow >= 5 or window not in WINDOWS:
            return
        i = 5 * dow + WINDOWS[window]
        k = i if measure == INBOUND else i + 25
        bit = 1 << int(stamp[-2:])
        if self.observed[k] & bit:
            raise ValueError('Repeated practice, date, measure and window')
        self.observed[k] |= bit
        # 20 is divisible by both four and five. Keep exact integer ties.
        values = self.inbound if measure == INBOUND else self.missed
        values[i] += count * (20 // OCCURRENCES[dow])


def read(archive):
    raw = archive.read_bytes()
    if sha256(raw).hexdigest() != SHA256:
        raise ValueError('Expected the October 2026 day and time ZIP from ' + SOURCE)
    practices = {}
    totals = Counter()
    with ZipFile(BytesIO(raw)) as z:
        for name in z.namelist():
            with z.open(name) as f:
                rows = csv.reader(TextIOWrapper(f, encoding='utf-8-sig', newline=''))
                if next(rows) != HEADER:
                    raise ValueError('Unexpected day and time columns')
                for stamp, region, icb, sub, network, key, measure, window, value in rows:
                    if measure not in (INBOUND, MISSED):
                        continue
                    n = float(value)
                    if not n.is_integer() or n < 0 or stamp not in DATES:
                        raise ValueError('Invalid call count or date')
                    totals[measure] += int(n)
                    if key == 'Unassigned':
                        continue
                    geography = region, icb, sub, network
                    if key not in practices:
                        practices[key] = Practice(geography)
                    if practices[key].geography != geography:
                        raise ValueError('A practice has more than one geography')
                    practices[key].add(stamp, measure, window, int(n))
    if totals != {INBOUND: 32820183, MISSED: 3654786} or len(practices) != 5004:
        raise ValueError('National totals or coverage differ')
    groups = defaultdict(list)
    for practice in practices.values():
        code = practice.geography[-1]
        if code == 'U':
            continue  # Placeholder does not establish shared network membership.
        if not re.fullmatch(r'U[0-9]{5}', code):
            raise ValueError('Unexpected network code')
        groups[code].append(practice)
    return groups


def peaks(values):
    maximum = max(values)
    return {i for i in INDEX if values[i] == maximum} if maximum > 0 else set()


def labels(indices):
    return '|'.join(f'{DAYS[i//5]} {8+2*(i%5):02}:00' for i in sorted(indices))


def eligible(p):
    return max(p.inbound) > 0 and max(p.missed) > 0


def compare(code, members):
    if len(members) < 2 or not all(map(eligible, members)):
        raise ValueError('A pooled comparison requires at least two positive records')
    incoming = peaks([sum(p.inbound[i] for p in members) for i in INDEX])
    missed = peaks([sum(p.missed[i] for p in members) for i in INDEX])
    targets = [peaks(p.missed) for p in members]

    def hits(selected):
        return sum(bool(local & selected) for local in targets)

    return dict(pcn_code=code, practices=len(members),
                network_inbound_peak=labels(incoming), network_missed_peak=labels(missed),
                local_missed_ties=sum(len(t) > 1 for t in targets),
                local_inbound_match=sum(bool(peaks(p.inbound) & incoming) for p in members),
                covered=hits(incoming), not_covered=len(members) - hits(incoming),
                covered_by_missed=hits(missed), covered_by_either=hits(incoming | missed))


def networks(groups, include=eligible):
    for code, members in sorted(groups.items()):
        selected = [p for p in members if eligible(p) and include(p)]
        if len(selected) >= 2:
            yield compare(code, selected)


def checks(groups):
    # Recompute the pooled peak after excluding practices. A different sample can
    # change both the selected time and the number of eligible networks.
    sets = {
        'main': groups,
        'one_icb_per_network': {g: ms for g, ms in groups.items()
                                if len({p.geography[:2] for p in ms}) == 1},
        'one_sub_icb_per_network': {g: ms for g, ms in groups.items()
                                    if len({p.geography[:3] for p in ms}) == 1},
    }
    for label, include in [
        ('both_measures_each_window', lambda p: all(p.observed)),
        ('every_daily_record', lambda p: sum(m.bit_count() for m in p.observed) == 220),
        ('single_local_missed_peak', lambda p: len(peaks(p.missed)) == 1),
    ]:
        sets[label] = {g: [p for p in ms if include(p)] for g, ms in groups.items()}
    for label, subset in sets.items():
        rows = list(networks(subset))
        yield dict(sample=label, networks=len(rows),
                   **{k: sum(r[k] for r in rows) for k in ('practices', *COLUMNS[4:])},
                   no_local_match=sum(r['covered'] == 0 for r in rows),
                   all_local_match=sum(r['not_covered'] == 0 for r in rows),
                   inbound_tied=sum('|' in r['network_inbound_peak'] for r in rows),
                   missed_tied=sum('|' in r['network_missed_peak'] for r in rows))


def write(rows, output):
    rows = list(rows)
    writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--checks', action='store_true', help='Print aggregate sensitivity comparisons')
    args = parser.parse_args()
    data = read(args.archive)
    write(checks(data) if args.checks else networks(data), sys.stdout)
