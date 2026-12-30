"""Run fixed fictional events against a private, disposable HAPI FHIR R4 process."""
from contextlib import contextmanager
import hashlib
from http.client import HTTPConnection
import json
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlencode

if __package__:
    from .queue_events import audit
else:
    from queue_events import audit

HERE = Path(__file__).resolve().parent
WAR_SHA = 'f79f6554b54bb28917d6b0f00396c6eb3f312de1d919c0966176b7fc22f226b5'
INPUT_SHA = 'b89ea103361c71236b56a09e3fd245e5876a794e81f906496be45d52608bbb62'
SYSTEM = 'https://example.org/fictional-queue'
EXPECTED = [('practice-a', 'demo-001'), ('practice-b', 'demo-001'), ('practice-a', 'demo-003')]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def fixture():
    raw = (HERE / 'examples/queue_log').read_bytes()
    check(hashlib.sha256(raw).hexdigest() == INPUT_SHA, 'Only the supplied fictional calls are allowed')
    parsed = audit(raw.decode('ascii').splitlines())
    pairs = [(item['practice'], item['call']) for item in parsed.pop('candidates')]
    check(pairs == EXPECTED and parsed == dict(held=0, answered=1, duplicate_rows=2),
          'Review the queue parser')
    return pairs, parsed


def request(port, base, method, path, body=None, headers=None):
    # Fixed host, no proxy, credentials or redirects. The only caller starts its own server.
    client = HTTPConnection('127.0.0.1', port, timeout=40)
    try:
        client.request(method, base + path, json.dumps(body).encode() if body else None, {
            'Content-Type': 'application/fhir+json', 'Accept': 'application/fhir+json',
            'Cache-Control': 'no-cache', 'Prefer': 'return=representation', **(headers or {})})
        reply = client.getresponse()
        payload = reply.read(8_000_001)
        # HAPI can return an empty 200 for a matching conditional create.
        # Always search the exact identifier and read the persisted task separately.
        if (not payload and reply.status == 200 and method == 'POST' and path == '/Task'
                and headers and 'If-None-Exist' in headers):
            return reply.status, None
        check(0 < len(payload) <= 8_000_000 and 'json' in reply.getheader('Content-Type',''),
              f'Unexpected local FHIR response {reply.status}')
        return reply.status, json.loads(payload)
    finally:
        client.close()


@contextmanager
def temporary_server(war):
    required = Path(war).resolve(strict=True)
    check(required.is_file(), 'Missing HAPI server file')
    java = shutil.which('java')
    check(java is not None, 'Use a Java 21 JDK')
    with tempfile.TemporaryDirectory(prefix='reception-') as folder:
        root = Path(folder)
        local = root / 'main.war'
        shutil.copyfile(required, local)
        with local.open('rb') as artifact:
            check(hashlib.file_digest(artifact, 'sha256').hexdigest() == WAR_SHA,
                  'This test only runs the pinned HAPI server build')
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            port = listener.getsockname()[1]
        prefix = '/trial-' + secrets.token_hex(10)
        cmd = [java, '-Xmx1536m', '-Djava.awt.headless=true', '-Duser.home=' + folder,
               '-Djava.io.tmpdir=' + folder, '--class-path', 'main.war',
               '-Dloader.path=main.war!/WEB-INF/classes/,main.war!/WEB-INF/',
               'org.springframework.boot.loader.launch.PropertiesLauncher',
               '--server.address=127.0.0.1', '--server.port=' + str(port),
               '--server.servlet.context-path=' + prefix,
               '--spring.datasource.url=jdbc:h2:mem:reception',
               '--hapi.fhir.fhir_version=R4', '--hapi.fhir.openapi_enabled=false']
        with (root/'server.log').open('wb') as log:
            proc = subprocess.Popen(cmd, cwd=root, stdin=subprocess.DEVNULL, stdout=log,
                                    stderr=subprocess.STDOUT, env={'LANG':'en_US.UTF-8','TZ':'UTC'})
            def call(*args):
                check(proc.poll() is None, 'Local HAPI server exited')
                return request(port, prefix + '/fhir', *args)
            try:
                deadline = time.monotonic() + 180
                while time.monotonic() < deadline:
                    try:
                        status, info = call('GET','/metadata')
                        if status == 200:
                            break
                    except (ConnectionError, TimeoutError, ValueError):
                        if proc.poll() is not None:
                            raise
                    time.sleep(1)
                else:
                    raise TimeoutError('Local HAPI server did not start')
                check(info.get('resourceType') == 'CapabilityStatement' and
                      info.get('fhirVersion') == '4.0.1' and
                      info.get('software', {}).get('version') == '9.0.0', 'Expected HAPI 9.0.0 R4')
                yield call
            except Exception:
                print((root/'server.log').read_text(errors='replace')[-1300:], file=sys.stderr)
                raise
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=20)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()


def task(practice_ref, value, mode):
    # Synthetic administrative work only. No phone number, patient or permission to call.
    return {
        'resourceType': 'Task', 'intent': 'order', 'status': 'requested',
        'identifier': [{'system': SYSTEM + '/' + mode, 'value': value}],
        'code': {'text': 'Review a fictional abandoned queue call'},
        'owner': {'reference': practice_ref},
    }


def query(resource):
    token, = resource['identifier']
    return urlencode({'identifier': token['system'] + '|' + token['value']})


def saved(call, path):
    code, resource = call('GET', '/' + path)
    check(code == 200 and resource['resourceType'] + '/' + resource['id'] == path,
          'The server did not return this record')
    return resource


def matches(call, example):
    code, bundle = call('GET', '/Task?' + query(example))
    check(code == 200 and bundle.get('type') == 'searchset', 'Task search failed')
    rows = [e['resource'] for e in bundle.get('entry', [])]
    check(bundle.get('total', len(rows)) == len(rows)
          and not any(item['relation'] == 'next' for item in bundle.get('link', [])),
          'Incomplete search results')
    check(all(row['resourceType'] == 'Task' and row['identifier'] == example['identifier']
              for row in rows), 'Unexpected task returned')
    return rows


def submit(call, draft):
    status, result = call('POST', '/Task', draft, {'If-None-Exist': query(draft)})
    check(status in (200, 201), f'Unexpected task response {status}')
    rows = matches(call, draft)
    check(len(rows) == 1, 'Expected one matching task')
    row = rows[0]
    if result is not None:
        check(result.get('id') == row['id'], f'Unexpected response type {result.get("resourceType")}')
    return status, saved(call, 'Task/' + row['id'])


def snapshot(call, pairs, owners, mode):
    history = []
    ids = {}
    for practice, key in pairs:
        value = key if mode == 'local' else practice + '-' + key
        draft = task(owners[practice], value, mode)
        code, row = submit(call, draft)
        ids[(practice,key)] = (row['id'], draft)
        other = {ref: p for p, ref in owners.items()}[row['owner']['reference']]
        check(row['status'] == 'requested', 'Unexpected initial status')
        history.append({'practice': practice, 'call': key, 'http': code,
                        'saved_owner': other, 'correct_owner': other == practice})
    count = len({v[0] for v in ids.values()})
    return {'distinct_saved':count, 'writes':history}, ids


def run(call, pairs, parsed):
    status, tasks = call('GET','/Task?_summary=count')
    check(status == 200 and tasks['total'] == 0, 'This trial needs a fresh task database')
    owners = {}
    for practice in ('practice-a','practice-b'):
        status, org = call('POST','/Organization',
                           {'resourceType':'Organization','name':'Fictional ' + practice})
        check(status == 201, 'Expected a new reception team')
        owners[practice] = 'Organization/' + org['id']
        check(saved(call, owners[practice])['name'] == 'Fictional ' + practice, 'Incorrect team')
    bad, bad_index = snapshot(call, pairs, owners, 'local')
    check(bad['distinct_saved'] == 2 and
          [r['http'] for r in bad['writes']] == [201,200,201] and
          [r['correct_owner'] for r in bad['writes']] == [True,False,True] and
          bad_index[pairs[0]][0] == bad_index[pairs[1]][0], 'Check the call-only control')
    good, index = snapshot(call, pairs, owners, 'scoped')
    check(good['distinct_saved'] == 3 and all(r['correct_owner'] and r['http'] == 201
          for r in good['writes']), 'The practice key did not preserve all three handoffs')

    # A desk accepts its own task between import and replay.
    identity, draft = index[pairs[1]]
    path = 'Task/' + identity
    current = saved(call, path)
    current['status'] = 'accepted'
    status, _ = call('PUT', '/' + path, current, {'If-Match':'W/"' + current['meta']['versionId'] + '"'})
    check(status == 200, 'The acceptance was not saved')
    accepted = saved(call, path)
    check(accepted['status'] == 'accepted', 'Expected an accepted task')
    retry = []
    for pair, (original, copy) in index.items():
        code, row = submit(call, copy)
        wanted = 'accepted' if pair == pairs[1] else 'requested'
        check(code == 200 and row['id'] == original and row['status'] == wanted
              and row['owner']['reference'] == owners[pair[0]], 'The retry changed a task')
        if wanted == 'accepted':
            check(row['meta']['versionId'] == accepted['meta']['versionId'], 'Acceptance version changed')
        retry.append({'practice':pair[0], 'call':pair[1], 'http':code,
                      'same_record':row['id'] == original, 'saved_status':row['status']})

    # Separate negative control. Never pick an arbitrary match from a duplicate set.
    ambiguous = task(owners['practice-a'], 'duplicate-control', 'ambiguous')
    for _ in range(2):
        check(call('POST','/Task', ambiguous)[0] == 201, 'Duplicate control setup failed')
    before = matches(call, ambiguous)
    status, outcome = call('POST','/Task',ambiguous,{'If-None-Exist':query(ambiguous)})
    after = matches(call, ambiguous)
    versions = lambda rows: {(r['id'], r['meta']['versionId']) for r in rows}
    check(len(before) == len(after) == 2 and versions(before) == versions(after)
          and status == 412 and outcome.get('resourceType') == 'OperationOutcome',
          f'Check the ambiguous task response {status}')
    return {'server': 'HAPI FHIR 9.0.0 / R4', 'fixture': parsed,
            'local_id_only': bad, 'practice_and_local_id': good, 'retry_after_acceptance':retry,
            'ambiguous_control':{'prior_matches':len(before),'http':status,'unchanged_matches':len(after)}}


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Run python3 -B replay.py /path/to/main.war with the pinned HAPI build')
    rows, summary = fixture()
    with temporary_server(sys.argv[1]) as local:
        print(json.dumps(run(local, rows, summary),indent=2))
