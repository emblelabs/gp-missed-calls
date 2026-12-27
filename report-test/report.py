"""Read a verified, public aggregate table. Reproduce the report locally with Python 3.10+.
Use --generate with the named GGUF and local llama-server to collect new observations.
"""
import argparse
from contextlib import closing
import csv
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from http.client import HTTPConnection, HTTPException
import json
from pathlib import Path
import socket
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'gp-phone-waits' / 'waits.csv'
SOURCE_SHA = '8282237a98ccb62839c56c91482aad6f4fc511e7cca2991f09d8d7bf5cb5de24'
MODEL_SHA = '9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031'
HOST = '127.0.0.1'
FIELDS = [outcome + suffix for outcome in ('answered','missed')
          for suffix in ('','_0_60s','_61_120s','_121_300s','_over_300s')]
PAIR = ('missed_over_300s','missed')
NAME = {'type':'string','enum':FIELDS}
SCHEMA = {'type':'object', 'properties':{'numerator':NAME,'denominator':NAME,'percent':{'type':'number'}},
          'required':['numerator','denominator','percent'], 'additionalProperties':False}
QUESTION = ('Among missed calls, what percentage waited more than five minutes? '
            'Choose the numerator and denominator using the exact field names from these counts. '
            'Give the percentage from 0 to 100 rounded to one decimal place. '
            'Return only the fields numerator, denominator and percent.\n')


def inputs():
    if sha256(SOURCE.read_bytes()).hexdigest() != SOURCE_SHA:
        raise ValueError('Check the source file and its revision')
    with SOURCE.open(newline='',encoding='utf8') as f:
        rows = [r for r in csv.DictReader(f) if r['level']=='ICB' and r['code']!='Unmapped']
    if len(rows)!=36 or len({r['code'] for r in rows})!=36:
        raise ValueError('Check board coverage')
    for row in rows:
        values = {name:int(row[name]) for name in FIELDS}
        if min(values.values())<0 or values['missed']==0:
            raise ValueError('Check source counts')
        for j in (0,5):
            if sum(values[k] for k in FIELDS[j+1:j+5]) != values[FIELDS[j]]:
                raise ValueError('Check count bands')
        yield row['code'],row['area'],values


def ask(port, area, values):
    prompt = QUESTION + area + '\n' + json.dumps(values)
    body = dict(model='gp-report', temperature=0, seed=42, max_tokens=96,
                messages=[dict(role='user',content=prompt)],json_schema=SCHEMA,cache_prompt=False)
    with closing(HTTPConnection(HOST,port,timeout=30)) as c:
        c.request('POST','/v1/chat/completions',json.dumps(body),{'Content-Type':'application/json'})
        response = c.getresponse()
        if response.status != 200:
            return {'status':'http_error'}
        choice = json.load(response)['choices'][0]
    status = 'stop' if choice['finish_reason']=='stop' else 'incomplete'
    return {'status':status,'output':choice['message']['content']}


def generate(model, dest):
    rows = list(inputs())
    if sha256(model.read_bytes()).hexdigest()!=MODEL_SHA:
        raise ValueError('Check model hash')
    with socket.socket() as s:
        s.bind((HOST,0))
        port = s.getsockname()[1]
    args = ['llama-server','-m',str(model),'--host',HOST,'--port',str(port),'--alias','gp-report',
            '-c','2048','-np','1','--reasoning','off','--no-cache-prompt','--no-webui']
    proc = subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(90):
            if proc.poll() is not None:
                raise RuntimeError('Local server stopped')
            try:
                with closing(HTTPConnection(HOST,port,timeout=2)) as c:
                    c.request('GET','/health')
                    if c.getresponse().status==200:
                        break
            except (OSError,HTTPException):
                pass
            time.sleep(0.5)
        else:
            raise RuntimeError('Local server unavailable')
        with dest.open('x',encoding='utf8') as f:
            for code,area,values in rows:
                try:
                    result = ask(port,area,values) if proc.poll() is None else {'status':'unavailable'}
                except (OSError,HTTPException,KeyError,TypeError,IndexError,ValueError):
                    result = {'status':'request_error'}
                f.write(json.dumps(dict(code=code,**result))+'\n')
                f.flush()
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def ratio(num, den):
    if den <= 0:
        raise ValueError('No denominator')
    return (Decimal(num)*100/den).quantize(Decimal('0.1'),rounding=ROUND_HALF_UP)


def score(code, counts, result):
    reference = ratio(*(counts[k] for k in PAIR))
    bands = sum(counts[k] for k in FIELDS[6:])
    # Round to an integer number of tenths. A half goes up.
    tenths = (2000*counts['missed_over_300s']+bands)//(2*bands)
    if Decimal(tenths)/10 != reference:
        raise ValueError('Independent arithmetic disagrees')
    out = dict(code=code,reference_pct=reference, status=result.get('status','missing'),
               numerator='',denominator='',pair_correct='',model_pct='',model_match='',
               calculated_pct='',calculated_match='',approved_pct='')
    if out['status']!='stop':
        return out
    try:
        p = json.loads(result['output'],parse_float=Decimal,parse_int=Decimal)
        if (not isinstance(p,dict) or set(p)!=set(SCHEMA['required']) or
                not isinstance(p['percent'],Decimal) or not p['percent'].is_finite()):
            raise ValueError
        pair = p['numerator'],p['denominator']
        if not all(k in FIELDS for k in pair):
            raise ValueError
    except (ValueError,TypeError,KeyError):
        out['status']='malformed'
        return out
    out.update(numerator=pair[0],denominator=pair[1],pair_correct=int(pair==PAIR),
               model_pct=p['percent'],model_match=int(p['percent']==reference))
    if counts[pair[1]]>0:
        calculated = ratio(*(counts[k] for k in pair))
        out.update(calculated_pct=calculated,calculated_match=int(calculated==reference))
        if pair==PAIR:
            out['approved_pct']=calculated
    return out


def replay(path, file):
    with path.open(encoding='utf8') as f:
        results = [json.loads(line) for line in f if line.strip()]
    replies = {r['code']:r for r in results}
    rows = list(inputs())
    if len(replies)!=len(results) or set(replies)-{r[0] for r in rows}:
        raise ValueError('Duplicate or unknown board')
    scores = [score(k,v,replies.get(k,{})) for k,_,v in rows]
    w = csv.DictWriter(file,fieldnames=list(scores[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(scores)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--generate',type=Path,metavar='GGUF')
    cli.add_argument('--observations',type=Path,default=HERE/'observations.jsonl')
    args = cli.parse_args()
    if args.generate:
        generate(args.generate,args.observations)
    replay(args.observations,sys.stdout)
