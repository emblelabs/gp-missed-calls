"""Compare aggregate practice records for October 2026. Python 3.10+, no network.
Contains information from NHS England, licenced under the current version of the
Open Government Licence. See README.md for the source archives and limitations.
"""
import argparse
import csv
import hashlib
import io
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import date
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'review-windows'))
from review_windows import ingest, PERIODS

DIGEST = '1f866ac8f0a610e11e097b93a30292ef530d25870482f9813b259d71f5d1ef34'
HEADER = ('DATE GP_CODE GP_NAME SUPPLIER PCN_CODE PCN_NAME SUB_ICB_LOCATION_CODE '
          'SUB_ICB_LOCATION_NAME ICB_CODE ICB_NAME REGION_CODE REGION_NAME WEEKDAY '
          'SUBMISSION_TIME CLINICAL ADMIN UNKNOWN_OTHER TOTAL').split()
HOURS = {f'{h:02d}:00 - {h:02d}:59': (h - 8) // 2 for h in range(8, 18)}
PARTIAL = {'gp triage','oneadvanced limited','silicon practice ltd','smart general practice ltd'}
WEEK = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
DAYS = {date(2026, 10, d).isoformat(): date(2026, 10, d) for d in range(1, 32)}
FREQ = Counter(d.weekday() for d in DAYS.values())
MASK = sum(1 << d.day for d in DAYS.values() if d.weekday() < 5)


def online(folder):
    data = (folder/'online.zip').read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError('Check the release. The online source has changed.')
    series = defaultdict(lambda: [0]*25)
    active, flagged = Counter(), set()
    count = total = 0
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for info in archive.namelist():
            with archive.open(info) as f:
                rows = csv.reader(io.TextIOWrapper(f, encoding='utf-8-sig', newline=''))
                if next(rows) != HEADER:
                    raise ValueError('Unexpected columns.')
                for row in rows:
                    day = DAYS[row[0]]
                    dow = day.weekday()
                    if row[12] != WEEK[dow] or len(row) != len(HEADER):
                        raise ValueError('Unexpected date or field count.')
                    key = (row[1], row[8], row[10])
                    v = series[key]
                    suppliers = {s.strip().casefold() for s in row[3].split(',')}
                    if PARTIAL & suppliers:
                        flagged.add(key)
                    n = int(row[-1])
                    if n < 0:
                        raise ValueError('Negative submissions.')
                    count += 1
                    total += n
                    if n and dow < 5 and row[13] in HOURS:
                        j = dow * 5 + HOURS[row[13]]
                        v[j] += n
                        active[key] |= 1 << day.day
    if (count, total, len(series), len({k[0] for k in series})) != (1126941,10063595,5964,5964):
        raise ValueError('Unexpected source coverage.')
    return series, active, flagged


def peaks(v, normalize=False):
    # Compare integer multiples of 1/20. October had four Mondays but five Thursdays.
    if normalize:
        v = [n * (20 // FREQ[j // 5]) for j,n in enumerate(v)]
    top = max(v)
    return frozenset(j for j,n in enumerate(v) if n == top and top > 0)


def compare(group):
    records = list(group)
    # A match must exist at one exact slot. Pairwise matches can use different slots.
    return dict(practices=len(records),
                calls_online=sum(bool(a & b) for a,b,c in records),
                calls_missed=sum(bool(a & c) for a,b,c in records),
                online_missed=sum(bool(b & c) for a,b,c in records),
                triple=sum(bool(a & b & c) for a,b,c in records),
                monday_calls_online=sum(0 in (a & b) for a,b,c in records),
                shared_peak_missed_elsewhere=sum(bool(a & b) and not (a & b & c) for a,b,c in records))


def outside_pairing(rows):
    # Equal weight to each practice. Pair its calls with every other practice's
    # online peak in the same ICB, keeping all ties and excluding itself.
    if len(rows) < 2:
        raise ValueError('A comparison area needs two or more practices.')
    counts = Counter(b for _,b,_ in rows)
    hits = sum(sum(n for other,n in counts.items() if a & other) - bool(a & b)
               for a,b,_ in rows)
    return Fraction(hits, len(rows)-1)


def as_totals(units):
    # Undo the phone importer's scaling of each weekday mean by 20.
    out = []
    for j, n in enumerate(units):
        count, remainder = divmod(n, 20 // FREQ[j // 5])
        if remainder:
            raise ValueError('Invalid phone count.')
        out.append(count)
    return out


def method_check(pairs, scope):
    table = Counter((bool(a & b), bool(x & y)) for (a,b,c),(x,y,z) in pairs)
    return dict(scope=scope, practices=len(pairs),
                both=table[True,True], means_only=table[True,False],
                totals_only=table[False,True], neither=table[False,False],
                inbound_disjoint=sum(not (a & x) for (a,b,c),(x,y,z) in pairs),
                online_disjoint=sum(not (b & y) for (a,b,c),(x,y,z) in pairs),
                missed_disjoint=sum(not (c & z) for (a,b,c),(x,y,z) in pairs))


def calculate(folder):
    phone = ingest(folder, 10)
    forms, active, flagged = online(folder)
    shared = phone.keys() & forms.keys()
    if len(shared) != 4909:
        raise ValueError('Unexpected join.')
    matched, daily, without_partial, untied = [], [], [], []
    groups = defaultdict(list)
    comparisons = []
    for key in sorted(shared):
        calls, _, _ = phone[key]
        row = (peaks(calls[:25]), peaks(forms[key], True), peaks(calls[25:]))
        if not all(row):
            continue
        monthly = (peaks(as_totals(calls[:25])), peaks(forms[key]), peaks(as_totals(calls[25:])))
        comparisons.append((row, monthly))
        matched.append(row)
        groups[key[1]].append(row)
        if all(len(x) == 1 for x in row):
            untied.append(row)
        if active[key] == MASK:
            daily.append(row)
        if key not in flagged:
            without_partial.append(row)
    with (ROOT.parent/'gp-phone-waits/areas.csv').open(encoding='utf8') as f:
        names = {r['code']:r['area'] for r in csv.DictReader(f) if r['level']=='ICB' and r['code']!='Unmapped'}
    if set(names) != set(groups):
        raise ValueError('Check the geography lookup.')
    cases = [('main',matched),('unique_peaks',untied),('activity_all_22_weekdays',daily),
             ('exclude_four_partial_suppliers',without_partial)]
    checks = [dict(scope=name,**compare(rows)) for name,rows in cases]
    areas, counterfactual = [], Fraction()
    for code,rows in sorted(groups.items()):
        estimate = outside_pairing(rows)
        counterfactual += estimate
        areas.append(dict(code=code, area=names[code], **compare(rows),
                          other_practice_equivalent=f'{float(estimate):.5f}'))
    england = dict(code='All', area='Matched sample', **compare(matched),
                   other_practice_equivalent=f'{float(counterfactual):.5f}')
    timing = []
    for j in range(25):
        timing.append(dict(weekday=WEEK[j//5], hours=PERIODS[j%5],
                           inbound_peak=sum(j in a for a,b,c in matched),
                           online_peak=sum(j in b for a,b,c in matched),
                           missed_peak=sum(j in c for a,b,c in matched),
                           calls_online_peak=sum(j in (a & b) for a,b,c in matched),
                           triple_peak=sum(j in (a & b & c) for a,b,c in matched)))
    unique = [(a,b) for a,b in comparisons if all(len(x) == 1 for x in (*a,*b))]
    methods = [method_check(comparisons,'main'), method_check(unique,'unique_both_methods')]
    return {'sensitivity.csv':checks,'areas.csv':[england,*areas],'slots.csv':timing,
            'methods.csv':methods}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path,help='Folder containing october.zip and online.zip')
    parser.add_argument('output',type=Path,help='New folder to receive four aggregate CSVs')
    args = parser.parse_args()
    results = calculate(args.source)
    args.output.mkdir(parents=True,exist_ok=False)
    for fname,records in results.items():
        with (args.output/fname).open('x',encoding='utf8',newline='') as csvfile:
            writer = csv.DictWriter(csvfile,fieldnames=list(records[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
