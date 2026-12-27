"""Verify the packaged inputs, observations and saved n8n results. No external requests."""
from collections import Counter
from fractions import Fraction
import json
import csv
from build import HERE, controls, observations
from select_sources import replay
from run import read_rows, workflow


def check(test, reason):
    if not test:
        raise ValueError(reason)


def direction(m1,n1,m2,n2):
    sep,october = Fraction(m1,n1), Fraction(m2,n2)
    return 'up' if october > sep else 'down' if october < sep else 'same'


def scope_basis():
    with (HERE/'scope.csv').open(newline='') as f:
        scope = list(csv.DictReader(f))
    by_code={r['code']:r for r in scope}
    check(len(scope)==len(by_code)==37,'Area missing or duplicated')
    expected=['sep_missed','sep_inbound','oct_missed','oct_inbound']
    matched=0
    for code,prior,groups in observations():
        item=by_code[code]
        sample=[int(item[k]) for k in expected]
        total=[int(item['full_'+k]) for k in expected]
        check(sample==[*prior,*groups['matched']], 'Matched workbook and day totals disagree')
        check(total[2:]==list(groups['all']), 'All October counts disagree')
        check(direction(*sample)==direction(*total)=='down','Check the direction in the source data')
        if code!='ENG':
            matched+=int(item['practices'])
    check(matched==int(by_code['ENG']['practices'])==4992,'Check matched practice count')


def score(rows,results):
    check(len(rows)==len(results)>0 and len({r['id'] for r in rows})==len(rows),'Invalid row count')
    totals=Counter()
    selected={}
    pairs={}
    for row,actual in zip(rows,results,strict=True):
        key=row['id']
        scope=row['missed_source'], row['inbound_source']
        ok=scope==('matched','matched')
        trend=direction(row['sep_missed'],row['sep_inbound'],row['oct_missed'],row['oct_inbound'])
        check(actual==dict(id=key,decision='pass' if ok else 'review',trend=trend if ok else ''),'Check result '+key)
        totals['accepted']+=int(ok)
        totals['held']+=int(not ok)
        totals['mixed']+=int(scope[0]!=scope[1])
        totals['different_group']+=int(scope==('all','all'))
        totals['would_reverse']+=int(trend=='up')
        selected.setdefault(row['code'],[]).append(scope)
        pairs.setdefault(row['code'],[]).append((row['oct_missed'], row['oct_inbound']))
    if all(len(v)==2 for v in selected.values()):
        totals['count_change_on_reorder']=sum(a!=b for a,b in pairs.values())
        totals['change_on_reorder']=sum(a!=b for a,b in selected.values())
        totals['correct_both_orders']=sum(a==b==('matched','matched') for a,b in selected.values())
    return dict(totals,rows=len(rows))


def verify():
    scope_basis()
    fixed=list(controls())
    sample=[r for r in fixed if r['code']=='QOX']
    check(workflow(sample)==json.loads((HERE/'workflow.json').read_text()), 'Sample workflow modified')
    summary={}
    for source,rows in [('inputs',fixed), ('sample',sample),
                        ('proposals',list(replay(HERE/'observations.jsonl'))),
                        ('whole',list(replay(HERE/'whole.jsonl',True)))]:
        check(rows==read_rows(HERE/(source+'.csv')),'Source selection mismatch for '+source)
        with (HERE/(source+'-results.csv')).open(newline='') as f:
            summary[source]=score(rows,list(csv.DictReader(f)))
    return summary


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
