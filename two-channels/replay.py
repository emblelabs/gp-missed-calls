"""Exhaust every merge of two ordered streams. Reads only the included fictional fixture."""
import csv
from collections import Counter
from itertools import combinations
from pathlib import Path

def load():
    with Path(__file__).with_name("contacts.csv").open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))

def merges(data):
    phone=[x for x in data if x['channel']=='phone']
    forms=[x for x in data if x['channel']=='form']
    if len(phone)+len(forms)!=len(data):
        raise ValueError('Unknown channel')
    for slots in combinations(range(len(data)),len(phone)):
        a,b=iter(phone),iter(forms)
        yield [next(a if i in slots else b) for i in range(len(data))]

def score(order,key):
    # One job per key, with the first event choosing its request.
    jobs={}
    for event in order:
        jobs.setdefault(event[key],event['request'])
    counts=Counter(jobs.values())
    needed={e['request'] for e in order}
    missing=sorted(needed-set(counts))
    extra=sorted(x for x,n in counts.items() for _ in range(n-1))
    return len(jobs), ''.join(missing), ''.join(extra)

def run():
    fixture=load()
    print('key,jobs,missing_request,extra_job_for,orders')
    for key in ('event','contact','request'):
        results=Counter(score(order,key) for order in merges(fixture))
        for (jobs,missing,extra),total in sorted(results.items()):
            print(key,jobs,missing or '-',extra or '-',total,sep=',')

if __name__=='__main__':
    run()
