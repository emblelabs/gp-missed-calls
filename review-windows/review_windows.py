"""Which GP call records would a fixed review budget pick up?
Python 3.10+ standard library. Input folder contains september.zip and october.zip.
Outputs aggregate counts only. SOURCE is the archive provenance; no network needed.
Contains information from NHS England, licenced under the current version of the
Open Government Licence. https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/
See https://digital.nhs.uk/data-and-information/publications/statistical/cloud-based-telephony-data-in-general-practice
and that series' supporting information. No NHS England endorsement implied.
"""
import argparse
from calendar import monthrange
from collections import Counter
from csv import reader, writer
from datetime import date
from hashlib import sha256
from io import TextIOWrapper, BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile

SOURCE = {
    9: ('september', 'https://files.digital.nhs.uk/7E/33E844/Cloud%20Based%20Telephony%20By%20Day%20and%20Time%20-%20September%202026.zip',
        '90d8e12b13b2e42ed5a6f1a703ea0cafd7520c1fe93419b545924115b2490d2e', 5001, 33681565, 3953552),
    10: ('october', 'https://files.digital.nhs.uk/17/305ED1/Cloud%20Based%20Telephony%20By%20Day%20and%20Time%20-%20October%202026.zip',
        'df09351a7dfd25d97fe1561a26ed6fe233a28624db7e79d5030e4b13d4fd6087', 5004, 32820183, 3654786),
}
PERIODS = ['08:00-09:59','10:00-11:59','12:00-13:59','14:00-15:59','16:00-17:59']
SLOTS = range(25)
MEASURES = {'CBT001':0,'CBT004':1}
HEADER = 'Date REGION_CODE ICB_CODE SUB_ICB_LOCATION_CODE PCN_CODE PRACTICE_CODE Indicator Time_Category Value'.split()
MONDAY = [0,1]


def ingest(folder, month):
    name, _, digest, expected_practices, incoming, missed = SOURCE[month]
    buf = (folder / (name + '.zip')).read_bytes()
    if sha256(buf).hexdigest() != digest:
        raise ValueError(f'{name} file has changed. Check source and revisions first.')
    dates = [date(2026, month, d) for d in range(1, monthrange(2026, month)[1]+1)]
    days = {d.isoformat(): (d.weekday(), d.day) for d in dates}
    weekdays = Counter(d.weekday() for d in dates)
    totals = [0,0]
    raw = {}
    with ZipFile(BytesIO(buf)) as z:
        for part in z.namelist():
            with z.open(part) as fp:
                rows = reader(TextIOWrapper(fp, encoding='utf-8-sig', newline=''))
                if next(rows) != HEADER:
                    raise ValueError('Unexpected columns')
                for stamp,region,icb,_,_,practice,measure,window,value in rows:
                    if measure not in MEASURES:
                        continue
                    m = MEASURES[measure]
                    x = float(value)
                    if not x.is_integer() or x < 0:
                        raise ValueError('Unexpected count')
                    n = int(x)
                    totals[m] += n
                    if practice == 'Unassigned':
                        continue
                    key = (practice,icb,region)
                    if key not in raw:
                        # Counts over the full month and first 28 dates, with date masks for coverage.
                        raw[key] = [[0]*50, [0]*50, [0]*50]
                    dow, day = days[stamp]
                    if dow >= 5 or window not in PERIODS:
                        continue
                    j = 25*m + 5*dow + PERIODS.index(window)
                    full, four, observed = raw[key]
                    if observed[j] & (1 << day):
                        raise ValueError('Repeated day and time record')
                    observed[j] |= 1 << day
                    full[j] += n
                    if day <= 28:
                        four[j] += n
    if totals != [incoming,missed] or len(raw) != expected_practices or len({k[0] for k in raw}) != len(raw):
        raise ValueError('Coverage or national counts changed')
    # Twenty is divisible by both four and five. Use integer units of 1/20 of a call per occurrence.
    for full, four, observed in raw.values():
        for j in range(50):
            full[j] *= 20 // weekdays[(j%25)//5]
            four[j] *= 5
    return raw


def ranked(values):
    # Break ties Monday before Tuesday, then earlier slots on the same day.
    return sorted(SLOTS, key=lambda i: (-values[i],i))


def shortlist(volume, missed, size):
    v, m = ranked(volume), ranked(missed)
    choices = {'monday':MONDAY[:size], 'inbound':v[:size], 'missed':m[:size]}
    if size == 2:
        choices['inbound_then_missed'] = [v[0], next(j for j in m if j != v[0])]
    return choices


def outcome(v, m, actual, size):
    # Any window tied for the highest observed October average counts as a hit.
    peak = max(actual)
    if peak <= 0:
        raise ValueError('No positive target peak')
    return {k: int(max(actual[i] for i in choices) == peak)
            for k,choices in shortlist(v,m,size).items()}


def analyse(september, october, output):
    pairs = sorted(september.keys() & october.keys())
    if len(pairs) != 4992:
        raise ValueError('Matched sample differs')
    results = Counter()
    for key in pairs:
        a, b = september[key], october[key]
        v,m,actual = a[0][:25], a[0][25:], b[0][25:]
        if not min(max(v),max(m),max(actual)):
            continue
        groups = ['all']
        if min(v)>0 and min(b[0][:25])>0:
            groups.append('positive_inbound_each_window')
        if all(a[2]) and all(b[2]):
            groups.append('at_least_one_row_each_measure_and_window')
        if sum(x.bit_count() for x in a[2]+b[2]) == 440:
            groups.append('all_daily_rows_present')
        if all(x.count(max(x))==1 for x in (v,m,actual)):
            groups.append('unique_peaks')
        if min(max(a[1][:25]),max(a[1][25:]),max(b[1][25:])):
            groups.append('first_28_dates')
        for g in groups:
            x,y,z = (a[1][:25],a[1][25:],b[1][25:]) if g == 'first_28_dates' else (v,m,actual)
            for size in [1,2]:
                hits = outcome(x,y,z,size)
                for rule,hit in hits.items():
                    results[g,size,rule,hit,hits['monday']] += 1
    w = writer(output,lineterminator='\n')
    w.writerow(['sample','slots','rule','practices','peak_hit','pct','both_hit','rule_only','monday_only','neither_hit'])
    for g,size,rule in sorted({key[:3] for key in results}):
        both,rule_only,mon_only,neither = (results[g,size,rule,i,j] for i,j in ((1,1),(1,0),(0,1),(0,0)))
        n = both + rule_only + mon_only + neither
        hit = both + rule_only
        w.writerow([g,size,rule,n,hit,f'{100*hit/n:.2f}',both,rule_only,mon_only,neither])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    args=parser.parse_args()
    analyse(ingest(args.folder,9),ingest(args.folder,10),sys.stdout)
