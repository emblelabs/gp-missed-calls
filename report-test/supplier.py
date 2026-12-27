"""Compare supplier CSVs offline using the same fixed counts and scoring as report.py."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
from pathlib import Path
import re
import sys

import report

HEADER = ['code','status','numerator','denominator','percent']
DECIMAL = re.compile(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?')
VERDICTS = ('correct','wrong_fields','wrong_number_only','withheld','missing','invalid')


def prepare(folder):
    rows = list(report.inputs())
    brief = (Path(__file__).resolve().parent / 'packet' / 'README.md').read_bytes()
    folder.mkdir()
    (folder/'README.md').write_bytes(brief)
    with (folder/'counts.csv').open('w',encoding='utf-8',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['code','area',*report.FIELDS])
        for code, area, counts in rows:
            w.writerow([code,area,*(counts[k] for k in report.FIELDS)])
    with (folder/'reply.csv').open('w',encoding='utf-8',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(HEADER)
        w.writerows([code,'','','',''] for code,_,_ in rows)


def read(file, codes):
    replies = {}
    with file.open('r',encoding='utf-8-sig',newline='') as f:
        rows = csv.reader(f,strict=True)
        if next(rows,None)!=HEADER:
            raise ValueError('Use the five original headers in order')
        for line in rows:
            if not line:
                continue
            if len(line)!=5 or line[0] not in codes or line[0] in replies:
                raise ValueError(f'Check line {rows.line_num} for repeated or unknown codes or extra columns')
            replies[line[0]] = line[1:]
    return replies


def evaluate(code, counts, row):
    reference = report.score(code,counts,{})['reference_pct']
    result = dict(code=code,verdict='invalid',reference_pct=reference,numerator='',denominator='',
                  pair_correct='',submitted_pct='',number_correct='',recalculated_pct='',recalculated_correct='')
    if not row or not any(row):
        result['verdict']='missing'
        return result
    status,num,den,pct = row
    if status=='withheld' and not any((num,den,pct)):
        result['verdict']='withheld'
        return result
    if (status!='reported' or num not in report.FIELDS or den not in report.FIELDS
            or len(pct)>32 or not DECIMAL.fullmatch(pct)):
        return result
    # Only an allowed field name and a plain decimal can reach this string.
    reply = '{"numerator":"%s","denominator":"%s","percent":%s}' % (num,den,pct)
    score = report.score(code,counts,{'status':'stop','output':reply})
    if score['status']!='stop' or score['model_pct']!=Decimal(pct):
        raise ValueError('Check the scoring format')
    verdict = ('wrong_fields' if not score['pair_correct'] else
               'wrong_number_only' if not score['model_match'] else 'correct')
    result.update(verdict=verdict,numerator=num,denominator=den,pair_correct=score['pair_correct'],
                  submitted_pct=pct,number_correct=score['model_match'],
                  recalculated_pct=score['calculated_pct'],recalculated_correct=score['calculated_match'])
    return result


def compare(files, output, log):
    source = list(report.inputs())
    boards = {k for k,_,_ in source}
    table = []
    for i,file in enumerate(files,1):
        replies = read(file,boards)
        for code,_,counts in source:
            record=evaluate(code,counts,replies.get(code))
            table.append(dict(supplier=i,**record))
    # Validate every file before printing any scores. A missing reply still has a row.
    w = csv.DictWriter(output,fieldnames=list(table[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(table)
    for i in range(1,len(files)+1):
        tally = Counter(r['verdict'] for r in table if r['supplier']==i)
        wrong = sum(1 for r in table if r['supplier']==i and r['number_correct']==0)
        print(f'Supplier {i} of {len(files)} · {sum(tally.values())} boards · '+
              ' · '.join(f'{k} {tally[k]}' for k in VERDICTS)+f' · wrong percentages across all complete replies {wrong}',file=log)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare', type=Path, metavar='NEW_DIRECTORY',
                        help='Create the counts export and blank reply sheet in a new directory')
    parser.add_argument('replies', type=Path, nargs='*', help='One or more reply CSVs, in comparison order')
    args=parser.parse_args()
    if bool(args.prepare)==bool(args.replies):
        parser.error('Choose either --prepare NEW_DIRECTORY or one or more CSVs')
    try:
        if args.prepare:
            prepare(args.prepare)
        else:
            compare(args.replies,sys.stdout,sys.stderr)
    except (csv.Error,ValueError) as issue:
        parser.error(str(issue))
    except FileExistsError:
        parser.error('Use a new directory to avoid overwriting your files')
    except OSError:
        parser.error('Check local file locations and access')
