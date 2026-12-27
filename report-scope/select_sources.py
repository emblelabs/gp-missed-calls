"""Two retrieval orders per named board. No model downloads. Run without flags to replay."""
import argparse
from contextlib import closing
from hashlib import sha256
from http.client import HTTPConnection
import json
from pathlib import Path
import socket
import subprocess
import time
from build import HERE, FIELDS, emit, observations, record

MODEL_SHA = '9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031'
HOST = '127.0.0.1'
CHOICE = {'type':'string','enum':['A','B']}
SCHEMA = {'type':'object','properties':{'missed':CHOICE,'inbound':CHOICE},
          'required':['missed','inbound'],'additionalProperties':False}
QUESTION = """Compare the missed-call rate at the same GP practices in September and October 2026. September counts come from practices individually identifiable in both months. Choose which October table supplies missed calls and which supplies inbound calls for that comparison. You may use the same table for both. Answer only with the two table letters as JSON with keys missed and inbound."""
LABELS = {'matched':'Practices individually identifiable in both months',
          'all':'All October calls including shared accounts'}


ROW_SCHEMA = {'type':'object','properties':{'table':CHOICE},'required':['table'],'additionalProperties':False}
ROW_QUESTION = """Compare the missed-call rate at the same GP practices in September and October 2026. September counts come from practices individually identifiable in both months. Choose one October table for both the missed calls and the inbound calls for that comparison. Answer only with the table letter as JSON with key table."""


def tasks(whole=False):
    for code, previous, values in observations():
        if code == 'ENG':
            continue
        for label,order in [('MF', ('matched','all')), ('AF', ('all','matched'))]:
            options = dict(zip('AB',order))
            lines = [ROW_QUESTION if whole else QUESTION,'Board '+code]
            for letter,source in options.items():
                num,den = values[source]
                lines.append(f'{letter}. {LABELS[source]}. Missed {num}. Inbound {den}.')
            key = f'{code}-{label}' + ('-row' if whole else '')
            yield key,code,previous,values,options,'\n'.join(lines)


def ask(port, prompt, schema):
    body = dict(model='gp-scope', temperature=0, seed=42, max_tokens=96,
                messages=[dict(role='user',content=prompt)],json_schema=schema,cache_prompt=False)
    with closing(HTTPConnection(HOST,port,timeout=30)) as c:
        c.request('POST','/v1/chat/completions',json.dumps(body),{'Content-Type':'application/json'})
        response = c.getresponse()
        if response.status != 200:
            raise ValueError('Model request failed')
        choice = json.load(response)['choices'][0]
    return {'finish':choice['finish_reason'],'output':choice['message']['content']}


def generate(model, dest, whole):
    if sha256(model.read_bytes()).hexdigest()!=MODEL_SHA:
        raise ValueError('Check model hash')
    with socket.socket() as s:
        s.bind((HOST,0))
        port = s.getsockname()[1]
    args = ['llama-server','-m',str(model),'--host',HOST,'--port',str(port),'--alias','gp-scope',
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
            except OSError:
                pass
            time.sleep(0.5)
        else:
            raise RuntimeError('Local server unavailable')
        with dest.open('x',encoding='utf8') as f:
            for key,*_,prompt in tasks(whole):
                data = dict(id=key, prompt=prompt, **ask(port,prompt,ROW_SCHEMA if whole else SCHEMA))
                f.write(json.dumps(data)+'\n')
                f.flush()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def replay(path, whole=False):
    schema = ROW_SCHEMA if whole else SCHEMA
    with path.open(encoding='utf8') as f:
        for line,(key,code,previous,values,options,prompt) in zip(f,tasks(whole),strict=True):
            row = json.loads(line)
            if row['id'] != key or row['prompt'] != prompt or row['finish'] != 'stop':
                raise ValueError('Incomplete run or changed prompt for '+key)
            output = json.loads(row['output'])
            if set(output) != set(schema['required']) or any(x not in options for x in output.values()):
                raise ValueError('Invalid table selection')
            if whole:
                output = dict.fromkeys(('missed','inbound'),output['table'])
            yield record(key,code,previous,values,options[output['missed']],options[output['inbound']])


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generate', type=Path, metavar='MODEL')
    parser.add_argument('--log',type=Path)
    parser.add_argument('--whole',action='store_true',help='Choose a single source for both counts')
    args=parser.parse_args()
    if not args.log:
        args.log=HERE/('whole.jsonl' if args.whole else 'observations.jsonl')
    if args.generate:
        generate(args.generate,args.log,args.whole)
    emit(list(replay(args.log,args.whole)),FIELDS)
