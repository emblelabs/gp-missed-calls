"""Verify and summarize the frozen observations. No model or server needed."""
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from io import StringIO
import csv
import json
from pathlib import Path

import report


def double_rounding():
    # A separate, later check of the published export. No model is involved.
    rows = []
    with report.SOURCE.open(encoding="utf8",newline="") as stream:
        for row in csv.DictReader(stream):
            if row['level']!='ICB' or row['code']=='Unmapped':
                continue
            pct = Decimal(row['missed_over_300s_pct'])
            num, den = int(row['missed_over_300s']), int(row['missed'])
            if (Decimal(num)*100/den).quantize(Decimal('.0001'),rounding=ROUND_HALF_UP)!=pct:
                raise ValueError('Verify the exported percentage')
            via_export = pct.quantize(Decimal('0.1'),rounding=ROUND_HALF_UP)
            direct = report.ratio(num,den)
            if via_export != direct:
                rows.append(dict(code=row['code'],numerator=num,denominator=den,
                                 via_export=str(via_export),from_counts=str(direct)))
    return rows


def summarize(observations):
    f = StringIO()
    report.replay(observations, f)
    rows = list(csv.DictReader(StringIO(f.getvalue())))
    valid = [r for r in rows if r["status"]=="stop"]
    selected = [r for r in valid if r["pair_correct"]=="1"]
    def rounded(x):
        return Decimal(x["model_pct"]).quantize(Decimal("0.1"),rounding=ROUND_HALF_UP)
    def in_range(x):
        return 0 <= Decimal(x["model_pct"]) <= 100
    def breakdown(key):
        return dict(Counter(r[key] for r in valid))
    def tally(predictions):
        correct = sum(Decimal(target) == Decimal(given) for target,given in predictions if given)
        provided = sum(bool(given) for target,given in predictions)
        return {"correct":correct,"wrong":provided-correct,"no_value":len(rows)-provided}
    measures = {}
    for key in ("model_pct","calculated_pct","approved_pct","reference_pct"):
        measures[key]=tally([(r["reference_pct"],r[key]) for r in rows])
    return {
        "boards":len(rows),
        "statuses":dict(Counter(r["status"] for r in rows)),
        "numerator":breakdown("numerator"),
        "denominator":breakdown("denominator"),
        "correct_pairs":len(selected),
        "model_errors_given_correct_pair":sum(r['model_match']=="0" for r in selected) if selected else None,
        "model_right_with_wrong_pair":sum(r['model_match']=="1" and r['pair_correct']=="0" for r in valid),
        "calculation_right_with_wrong_pair":sum(r['calculated_match']=="1" and r['pair_correct']=="0" for r in valid),
        "scores":measures,
        "additional_diagnostics":{
            "double_rounding_difference":double_rounding(),
            "model_in_range":sum(in_range(r) for r in valid),
            "model_in_range_and_one_decimal_or_less":sum(in_range(r) and rounded(r)==Decimal(r['model_pct']) for r in valid),
            "model_correct_after_rounding":sum(rounded(r)==Decimal(r['reference_pct']) for r in valid),
        }
    }


if __name__=='__main__':
    print(json.dumps(summarize(Path(__file__).with_name("observations.jsonl")),indent=2))
