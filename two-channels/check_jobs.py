"""Check a supplier's fictional job export. Python 3.9+, standard library."""
import csv
import sys
from collections import defaultdict
from pathlib import Path

def check(stream):
    rows = csv.DictReader(stream)
    if rows.fieldnames != ['event', 'job']:
        raise ValueError('Expected two columns, event and job')
    with Path(__file__).with_name('contacts.csv').open(encoding='utf-8', newline='') as f:
        requests = {r['event']: r['request'] for r in csv.DictReader(f)}
    seen = set()
    by_job = defaultdict(set)
    by_request = defaultdict(set)
    for n, row in enumerate(rows, 2):
        if None in row or not row.get('job') or not row['job'].strip():
            raise ValueError(f'Expected one event and a nonempty job ID at row {n}')
        event = row['event']
        if event not in requests or event in seen:
            raise ValueError(f'Unknown or repeated event at row {n}')
        seen.add(event)
        job = row['job'].strip()
        by_job[job].add(requests[event])
        by_request[requests[event]].add(job)
    errors = []
    for event in sorted(requests.keys() - seen):
        errors.append(f'Missing event {event} for request {requests[event]}')
    for request, jobs in sorted(by_request.items()):
        if len(jobs) > 1:
            errors.append(f'Request {request} split across {len(jobs)} jobs')
    for group in by_job.values():
        if len(group) > 1:
            errors.append(f"Multiple requests on one job: {', '.join(sorted(group))}")
    return errors

if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python3 check_jobs.py job-export.csv')
    try:
        with Path(sys.argv[1]).open(encoding='utf-8-sig', newline='') as f:
            errors = check(f)
    except (OSError, ValueError, csv.Error) as error:
        sys.exit(str(error))
    if errors:
        sys.exit('\n'.join(errors))
    print('Pass. All nine events map to the correct seven separate requests.')
