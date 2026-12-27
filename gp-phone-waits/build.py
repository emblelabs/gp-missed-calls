"""Aggregate October 2026 GP call waits. Only Python 3.10+ is needed.

The location labels in areas.csv use NHS England's reporting geography. The
matched practice study elsewhere in this repository uses a different sample.
"""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from io import TextIOWrapper
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
SOURCE = "https://files.digital.nhs.uk/1D/C21395/Cloud%20Based%20Telephony%20By%20Durations%20-%20October%202026.zip"
DIGEST = "055f008b5a36bb64277dd48c95bf9cf2e46c5484d07b63b40b9733cab9c495d9"
BANDS = {'0':0, '1_30':0, '31_60':0, '61_90':1, '91_120':1, '121_180':2, '181_240':2, '241_300':2, '>300':3}
EVENTS = {'CBT003':'answered','CBT004':'missed'}
# All hours, publication summary Tables 4a and 5, counts by wait (not call length).
CONTROL = {'answered':(8152528,2551826,3562532,3873381),'missed':(1862406,593150,605780,593450)}
NAMES = ('0_60s','61_120s','121_300s','over_300s')


def bucket(indicator, duration, value):
    if indicator not in EVENTS:
        return
    seconds = BANDS[duration]
    count = float(value)
    if not count.is_integer() or count < 0:
        raise ValueError('Invalid count')
    return EVENTS[indicator], seconds, int(count)


def aggregate(archive):
    if sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Download the unmodified October By Durations ZIP from " + SOURCE)
    groups = defaultdict(Counter)
    with ZipFile(archive) as z:
        if len(z.namelist()) != 8:
            raise ValueError('Expected eight regional files')
        for name in z.namelist():
            with z.open(name) as binary:
                rows = csv.reader(TextIOWrapper(binary, encoding='utf-8-sig'))
                if next(rows) != 'Date REGION_CODE ICB_CODE SUB_ICB_LOCATION_CODE PCN_CODE PRACTICE_CODE Indicator Duration Value'.split():
                    raise ValueError('Unexpected schema')
                for date, region, board, _, _, _, event, duration, value in rows:
                    if not date.startswith('2026-10-'):
                        raise ValueError('Unexpected date')
                    metric = bucket(event,duration,value)
                    if metric:
                        outcome, span, n = metric
                        for key in [('England','England'),('Region',region),('ICB',board)]:
                            groups[key][outcome,span] += n
    return groups


def tabulate(groups):
    with (HERE/'areas.csv').open(encoding='utf8') as src:
        labels = list(csv.DictReader(src))
    if len(labels)!=46 or set(groups)!={(r['level'],r['code']) for r in labels}:
        raise ValueError('Check area coverage including unmapped records')
    for metric, expect in CONTROL.items():
        for span,n in enumerate(expect):
            for scope in ['England','Region','ICB']:
                if sum(values[metric,span] for (level,code),values in groups.items() if level==scope)!=n:
                    raise ValueError('Check the national total for '+metric+' in '+scope)
    for item in labels:
        data=groups[item['level'],item['code']]
        row=dict(item)
        for outcome in CONTROL:
            waits=[data[outcome,b] for b in range(4)]
            total=sum(waits)
            row[outcome]=total
            for name,count in zip(NAMES,waits):
                row[outcome+'_'+name]=count
            row[outcome+'_within_120s']=sum(waits[:2])
            row[outcome+'_within_120s_pct']=round(100*sum(waits[:2])/total,4) if total else ''
            row[outcome+'_over_300s_pct']=round(100*waits[-1]/total,4) if total else ''
        yield row


def above(area,england,measure,total):
    return area[measure]*england[total]>england[measure]*area[total]


def count_overlaps(rows):
    benchmark,=[r for r in rows if r['level']=='England']
    boards=[r for r in rows if r['level']=='ICB' and r['code']!='Unmapped']
    return [r for r in boards if above(r,benchmark,'answered_within_120s','answered')
            and above(r,benchmark,'missed_over_300s','missed')]


if __name__=='__main__':
    if len(sys.argv)!=2:
        sys.exit('Use python3 -B build.py oct-durations.zip > reproduced.csv')
    rows=list(tabulate(aggregate(Path(sys.argv[1]))))
    writer=csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    print('Above both England shares, named ICBs:',len(count_overlaps(rows)),file=sys.stderr)
