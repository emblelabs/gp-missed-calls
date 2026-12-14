import csv
from pathlib import Path

rows=list(csv.DictReader(Path(__file__).with_name("gp-missed-calls.csv").open(encoding="utf-8")))
country,=[r for r in rows if r['level']=='England']
assert len(rows)==44 and len(rows[0])==18
for level,expected in [('ICB',36),('Region',7)]:
    group=[r for r in rows if r['level']==level]
    assert len(group)==expected
    for key in ('practices','sep_inbound','oct_inbound','sep_missed','oct_missed',
                'rate_up','rate_down','rate_equal','count_down','count_down_rate_up','count_up_rate_down'):
        assert sum(int(r[key]) for r in group)==int(country[key]),(level,key)
for r in rows:
    assert int(r['rate_up'])+int(r['rate_down'])+int(r['rate_equal'])==int(r['practices'])
    assert int(r['oct_missed'])*int(r['sep_inbound'])<int(r['sep_missed'])*int(r['oct_inbound'])
print(f"{country['rate_up']} of {country['practices']} practices had a higher missed-call rate.")
print("All 36 ICB comparisons and seven regional totals reconcile with England.")
