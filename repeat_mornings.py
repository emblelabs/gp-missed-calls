"""Did more missed calls in the quieter window recur the following month?

Uses NHS England data under the Open Government Licence. See README.md.
No practice identifiers are written. Only the original September and October
2026 archives are used, with the same matched keys as morning_calls.py.
"""
import argparse
import csv
import io
from collections import Counter
from pathlib import Path

from morning_calls import ARCHIVES, PERIODS, ROOT, compare, month

OUTPUT = ROOT / 'gp-morning-repeat.csv'
GROUPS = ('quieter_more_missed', 'quieter_below_threshold', 'not_quieter')


def group(record, minimum):
    early, late = PERIODS
    if min(record[t, 'inbound'] for t in PERIODS) <= 0:
        raise ValueError('A time window is missing or has no incoming calls')
    if record[late, 'inbound'] >= record[early, 'inbound']:
        return GROUPS[2]
    return GROUPS[0] if record[late, 'missed'] - record[early, 'missed'] >= minimum else GROUPS[1]


def rebuild(directory):
    first, second = [month(name, directory) for name in ARCHIVES]
    keys = first.keys() & second.keys()
    if len(keys) != 4992:
        raise ValueError('Unexpected matched population')
    missing = [{k for k in keys if any((p, 'missed') not in records[k] for p in PERIODS)}
               for records in (first, second)]
    incomplete = set.union(*missing)
    if [len(missing[0]), len(missing[1]), len(incomplete)] != [7, 6, 10]:
        raise ValueError('Check missing missed-call measures')
    if any(compare(records[k])[1] for records, absent in zip((first, second), missing) for k in absent):
        raise ValueError('A missing measure may affect the count of flagged practices')
    complete = keys - incomplete
    prior = {k for k in complete if compare(first[k])[1]}
    later = {k for k in complete if compare(second[k])[1]}
    if (len(complete), len(prior), len(later), len(prior & later)) != (4982, 1343, 1367, 869):
        raise ValueError('Unexpected complete-case counts')
    for records in first, second:
        for k in keys:
            quieter, more_missed = compare(records[k])
            expected = GROUPS[0] if more_missed else GROUPS[1] if quieter else GROUPS[2]
            if group(records[k], 1) != expected:
                raise ValueError('Different definition from morning_calls.py')
    buf = io.StringIO()
    out = csv.writer(buf, lineterminator='\n')
    out.writerow(['minimum_extra_misses', 'september', 'september_practices',
                  *('october_' + name for name in GROUPS), 'october_quieter_more_missed_pct'])
    for minimum in (1, 10):
        transitions = Counter((group(first[k], minimum), group(second[k], minimum)) for k in keys)
        for source in GROUPS:
            counts = [transitions[source, dest] for dest in GROUPS]
            n = sum(counts)
            out.writerow([minimum, source, n, *counts, f'{100 * counts[0] / n:.1f}'])
    return buf.getvalue()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path,
                        help='Read september.zip and october.zip locally instead of downloading')
    parser.add_argument('--print-table', action='store_true', help='Print the rebuilt CSV to stdout')
    args = parser.parse_args()
    table = rebuild(args.directory)
    if args.print_table:
        print(table, end='')
    elif table != OUTPUT.read_text(encoding='utf-8'):
        raise ValueError('Values differ from the supplied CSV')
    else:
        print('Matched all six rows across the two missed-call thresholds.')
