"""Rebuild Emble Labs' September to October 2026 matched sample using Python and openpyxl."""
import argparse
import csv
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from statistics import median
from openpyxl import load_workbook

# The downloads are the NHS England publication summary and participation spreadsheets.
FILES = {
    'september-outcomes.xlsx': ('https://files.digital.nhs.uk/E8/55C63E/Cloud%20Based%20Telephony%20Publication%20Summary%20September%202026.xlsx', '4efac1b32e995b3835e04b3c8e05be75fbf38092b0d1b59b07be667d6e7b6c59'),
    'september-coverage.xlsx': ('https://files.digital.nhs.uk/BF/B51D48/CBT-participation-and-submission-breakdown-by-GP-Practice%20-%20September%202026.xlsx', '4fc7d7c9174fc859e0d42ccd93e3838d12f307e6cffd6703e22d1ffbb95c72ed'),
    'october-outcomes.xlsx': ('https://files.digital.nhs.uk/79/F3E7F5/Cloud%20Based%20Telephony%20Publication%20Summary%20October%202026.xlsx', '24715ea10fe1af7b057306234984715b1bb5ca208bff91e24deccf23cc0901d7'),
    'october-coverage.xlsx': ('https://files.digital.nhs.uk/E6/B263F0/CBT-participation-and-submission-breakdown-by-GP-Practice%20-%20October%202026.xlsx', '687c09012606d22939a9dfaca81de29566d38e609f4409958b647fb1e020eddc'),
}


def workbook(folder, name):
    path = folder / name
    url, expected = FILES[name]
    if not path.exists() or sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f'Check {name} against {url}. A new version requires a fresh source review.')
    return load_workbook(path, read_only=True, data_only=True)


def month(folder, name, n):
    coverage = workbook(folder, name+'-coverage.xlsx')
    included = set()
    for r in coverage['Table 1'].values:
        if isinstance(r[0], datetime):
            assert (r[0].year, r[0].month) == (2026, n)
            if r[12:14] == ('Yes','No'):
                assert r[1] not in included
                included.add(r[1])
    coverage.close()
    book = workbook(folder, name+'-outcomes.xlsx')
    national = [r[2] for r in book['Table 1'].values]
    matched = {}
    calls = missed = 0
    for r in book['Table 3'].values:
        if not isinstance(r[0], datetime):
            continue
        assert (r[0].year,r[0].month) == (2026,n)
        total, lost = r[11], r[20]
        assert type(total) is int and type(lost) is int and 0 <= lost <= total
        calls += total
        missed += lost
        if r[1] == 'Unassigned':
            continue
        assert r[1] not in matched and total > 0
        matched[r[1]] = (r[7],r[8],r[9],r[10],total,lost)
    book.close()
    assert (calls, missed) == (national[18], national[32])
    assert set(matched) == included
    return matched


def summarize(pairs):
    a,b,c,d = map(sum,zip(*pairs))
    delta = [m2*n1-m1*n2 for n1,m1,n2,m2 in pairs]
    fewer = sum(m2 < m1 for _,m1,_,m2 in pairs)
    return dict(practices=len(pairs),sep_inbound=a,sep_missed=b,oct_inbound=c,oct_missed=d,
                sep_missed_pct=round(100*b/a,4),oct_missed_pct=round(100*d/c,4),
                change_pp=round(100*(d/c-b/a),4),
                median_practice_change_pp=round(median(100*(m2/n2-m1/n1) for n1,m1,n2,m2 in pairs),4),
                rate_up=sum(x>0 for x in delta),rate_down=sum(x<0 for x in delta),rate_equal=delta.count(0),
                count_down=fewer,count_down_rate_up=sum(m2<m1 and x>0 for (_,m1,_,m2),x in zip(pairs,delta)),
                count_up_rate_down=sum(m2>m1 and x<0 for (_,m1,_,m2),x in zip(pairs,delta)))


def build(folder):
    sep,octo = month(folder,'september',9), month(folder,'october',10)
    groups=defaultdict(list)
    for key in sorted(sep.keys() & octo.keys()):
        s,t=sep[key],octo[key]
        if (s[0],s[2]) != (t[0],t[2]):
            continue
        for level,code,name in [('England','ENG','England'),('Region',t[2],t[3]),('ICB',t[0],t[1])]:
            groups[level,code,name].append(s[4:]+t[4:])
    rows=[dict(level=level,code=code,area=name,**summarize(values))
          for (level,code,name),values in sorted(groups.items())]
    national=rows[0]
    assert national['level']=='England' and len(rows)==44
    for level,size in [('Region',7),('ICB',36)]:
        subset=[r for r in rows if r['level']==level]
        assert len(subset)==size
        for key,val in national.items():
            if isinstance(val,int):
                assert sum(r[key] for r in subset)==val
    assert all(r['rate_down']+r['rate_up']+r['rate_equal']==r['practices'] for r in rows)
    print('Single-practice reporters, September / October / intersection:',len(sep),len(octo),len(sep.keys() & octo.keys()))
    print(national)
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path,help='Local folder with the four source spreadsheets named as in FILES')
    parser.add_argument('--output',type=Path,default=Path('gp-missed-calls.csv'))
    args=parser.parse_args()
    rows=build(args.directory)
    with args.output.open('w',encoding='utf-8',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
