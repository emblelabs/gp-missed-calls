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

# Section 6 of the notebook uses two intermediate counts. Cross-check those
# independently using the difference in volumes and the difference in rates.
from fractions import Fraction

def verify_split(row, saved):
    v0, v1, m0, m1 = (int(row[k]) for k in ("sep_inbound", "oct_inbound", "sep_missed", "oct_missed"))
    r0, r1 = Fraction(m0, v0), Fraction(m1, v1)
    assert v0 > v1 and r0 > r1
    assert row["area"] == saved["area"] and row["code"] == saved["code"]
    assert int(saved["fewer_missed"]) == m0 - m1
    parts = {
        "volume_first_volume": (v0 - v1) * r0,
        "volume_first_rate": v1 * (r0 - r1),
        "rate_first_volume": (v0 - v1) * r1,
        "rate_first_rate": v0 * (r0 - r1)
    }
    for field, value in parts.items():
        assert abs(Fraction(saved[field]) - value) <= Fraction(1, 2000), (row["code"], field)
    comparisons = [parts[first + "_volume"] - parts[first + "_rate"] for first in ("volume_first", "rate_first")]
    label = ("Volume larger both ways" if min(comparisons) > 0 else
             "Rate larger both ways" if max(comparisons) < 0 else "Close split")
    assert saved["comparison"] == label
    return label


with Path(__file__).with_name("volume-and-rate.csv").open(encoding="utf-8", newline="") as file:
    decomposed = list(csv.DictReader(file))
scope = [country] + [r for r in rows if r["level"] == "ICB"]
assert len(decomposed) == len(scope) == 37
checks = {row["code"]: verify_split(row, saved) for row, saved in zip(scope, decomposed)}
assert len(checks) == 37
assert {code for code, label in checks.items() if label == "Close split"} == {"QWE", "S0E4D"}
assert sum(checks[r["code"]] == "Rate larger both ways" for r in scope[1:]) == 29
print("Both calculation orders verified for 36 areas and the pooled England row.")
