"""Reproduce the 148 filter controls. Inputs are public aggregate files. Python 3.10+."""
from pathlib import Path
import csv
from hashlib import sha256
import itertools
import sys

HERE = Path(__file__).resolve().parent
TABLES = {
    '../gp-missed-calls.csv':'81934b90da0eb19651d2dd408f194f19dd8c7917765ce487cb64bc05e879b41e',
    'gp-phone-access-oct-2026.csv':'2e330f0551b27ef2b60b29d171556dac13220984a96ab1c6bf083fe0a56cec62',
    '../gp-phone-waits/waits.csv':'8282237a98ccb62839c56c91482aad6f4fc511e7cca2991f09d8d7bf5cb5de24',
}
FIELDS = 'id code sep_missed sep_inbound oct_missed oct_inbound missed_source inbound_source'.split()


def areas(file, digest):
    source = HERE/file
    if sha256(source.read_bytes()).hexdigest() != digest:
        raise ValueError('Check the version of ' + file)
    by_code = {}
    with source.open(newline='', encoding='utf8') as csv_file:
        for row in csv.DictReader(csv_file):
            level = row.get('level') or row['geography_type']
            area = row.get('code') or row['geography_code']
            if level not in ('England', 'ICB') or area == 'Unmapped':
                continue
            code = 'ENG' if level == 'England' else area
            if not code or code in by_code or row.get('month','2026-10') != '2026-10':
                raise ValueError('Duplicate or missing area or wrong reporting month')
            by_code[code] = row
    if len(by_code) != 37 or 'ENG' not in by_code:
        raise ValueError('Expected England and 36 named boards')
    return by_code


def observations():
    matched, full, waits = [areas(f, digest) for f, digest in TABLES.items()]
    if not matched.keys() == full.keys() == waits.keys():
        raise ValueError('Mismatched coverage')
    for code in sorted(matched):
        sample = matched[code]
        report = full[code]
        if report['all_hours_missed'] != waits[code]['missed']:
            raise ValueError('Conflicting October missed counts in ' + code)
        values = {'matched': (int(sample['oct_missed']), int(sample['oct_inbound'])),
                  'all': (int(report['all_hours_missed']), int(report['all_hours_inbound']))}
        previous = (int(sample['sep_missed']), int(sample['sep_inbound']))
        if any(calls < 1 or not 0 <= missed <= calls for missed,calls in [previous,*values.values()]):
            raise ValueError('Invalid phone counts in ' + code)
        if any(a > b for a,b in zip(values['matched'],values['all'])):
            raise ValueError('Check group membership for ' + code)
        yield code,previous,values


def record(key,code,previous,values,num,den):
    return dict(zip(FIELDS,[key, code,*previous,values[num][0],values[den][1],num,den],strict=True))


def controls():
    for code,previous,values in observations():
        for k,(num,den) in enumerate(itertools.product(values,repeat=2),1):
            yield record(f'{code}-{k}',code,previous,values,num,den)


def emit(rows,columns):
    w = csv.DictWriter(sys.stdout, fieldnames=columns,lineterminator='\n')
    w.writeheader()
    w.writerows(rows)


if __name__ == '__main__':
    emit(controls(),FIELDS)
