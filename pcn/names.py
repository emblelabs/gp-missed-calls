"""Join October 2026 PCN labels to the telephone sample by network code.

python3 -B names.py /path/to/online.zip > rebuilt-names.csv
Source: https://files.digital.nhs.uk/B5/8B4DCE/Submissions%20via%20OC%20Systems%20By%20Day%20and%20Time%20-%20October%202026.zip
Contains information from NHS England, licenced under the current version of the
Open Government Licence: https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/
The board names describe affiliations in the online source, not practice coverage.
"""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import re
import sys
from zipfile import ZipFile

NETWORKS = Path(__file__).with_name('networks.csv')
NETWORK_HASH = '5e13fef375187b8dae474f9f1cc5b3e1bc398d9974f09795742ca973fff0dc11'
ONLINE_HASH = '1f866ac8f0a610e11e097b93a30292ef530d25870482f9813b259d71f5d1ef34'
FIELDS = ('pcn_code', 'pcn_name', 'icb_name')


def verified(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f'Expected the October 2026 source for {path.name}')
    return data


def codes():
    source = verified(NETWORKS, NETWORK_HASH).decode('utf-8')
    keys = [row['pcn_code'] for row in csv.DictReader(io.StringIO(source))]
    if len(set(keys)) != len(keys) or not all(re.fullmatch('U[0-9]{5}', k) for k in keys):
        raise ValueError('Expected unique PCN codes')
    return keys


def labels(path):
    with ZipFile(io.BytesIO(verified(path, ONLINE_HASH))) as archive:
        for name in archive.namelist():
            with archive.open(name) as f:
                rows = csv.reader(io.TextIOWrapper(f, encoding='utf-8-sig', newline=''))
                header = next(rows)
                columns = [header.index(key) for key in ('PCN_CODE', 'PCN_NAME', 'ICB_NAME')]
                for row in rows:
                    yield row[columns[0]], row[columns[1]], row[columns[2]]


def join(keys, source):
    keep = set(keys)
    names = {}
    boards = {}
    for key, name, board in set(source):
        if key not in keep:
            continue
        for label in (name, board):
            if (not label or label != label.strip() or label[0] in '=+-@'
                    or not label.isprintable() or '|' in label):
                raise ValueError(f'Invalid label for {key}')
        if names.setdefault(key, name) != name:
            raise ValueError(f'Conflicting PCN names for {key}')
        boards.setdefault(key, set()).add(board)
    return [(k, names.get(k, ''), ' | '.join(sorted(boards.get(k, ())))) for k in keys]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('online_zip', type=Path)
    result = join(codes(), labels(parser.parse_args().online_zip))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(FIELDS)
    writer.writerows(result)
