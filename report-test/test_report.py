"""Scoring checks. Fixture edits exercise rejection paths and are outside the measured run."""
import csv
from decimal import Decimal
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import report as r


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.rows = list(r.inputs())
        self.code, _, self.v = self.rows[0]
        self.assertEqual(self.code,'D7T5G')
        self.assertEqual((self.v['missed_over_300s'],self.v['missed']),(24217,141031))

    def evaluate(self, pair, pct):
        reply = {'numerator':pair[0],'denominator':pair[1],'percent':pct}
        return r.score(self.code,self.v,{'status':'stop','output':json.dumps(reply)})

    def test_reference(self):
        self.assertEqual(len(self.rows),36)
        for k,_,v in self.rows:
            # Independent sum of all published missed-call bands, no percentage field.
            total = sum(v[x] for x in ('missed_0_60s','missed_61_120s','missed_121_300s','missed_over_300s'))
            self.assertEqual(v['missed'],total)
            ref = Decimal((v['missed_over_300s']*2000+total)//(2*total))/10
            self.assertEqual(ref,r.score(k,v,{})['reference_pct'])

    def test_numeric_equivalence_and_arithmetic_error(self):
        good = self.evaluate(r.PAIR,17.2)
        self.assertEqual(good['approved_pct'],Decimal('17.2'))
        self.assertEqual(good['model_match'],1)
        same = r.score(self.code,self.v,dict(status='stop',output='{"numerator":"missed_over_300s","denominator":"missed","percent":17.20}'))
        self.assertEqual(same,good)
        off = self.evaluate(r.PAIR,17.1714)
        self.assertEqual(off['model_match'],0)
        self.assertEqual(off['calculated_match'],1)
        self.assertEqual(off['approved_pct'],Decimal('17.2'))

    def test_wrong_pair_even_when_model_number_matches(self):
        wrong = self.evaluate(('missed_over_300s','answered'),17.2)
        self.assertEqual(wrong['model_match'],1)
        self.assertEqual(wrong['pair_correct'],0)
        self.assertEqual(wrong['approved_pct'],'')
        self.assertEqual(wrong['calculated_match'],0)
        self.assertEqual(self.evaluate(('unknown','missed'),17.2)['status'],'malformed')

    def test_failure_and_missing(self):
        for res in ({}, {'status':'incomplete'}, {'status':'stop','output':'{}'},
                    {'status':'stop','output':'broken'}, {'status':'http_error'}):
            row=r.score(self.code,self.v,res)
            self.assertEqual((row['approved_pct'],row['calculated_match'],row['model_match']),('','',''))
        with TemporaryDirectory() as td:
            path = Path(td)/'empty.jsonl'
            path.write_text('')
            output=StringIO()
            r.replay(path,output)
            rows=list(csv.DictReader(StringIO(output.getvalue())))
            self.assertEqual(len(rows),36)
            self.assertTrue(all(x['status']=='missing' for x in rows))
            path.write_text(json.dumps(dict(code=self.code))+'\n'+json.dumps(dict(code=self.code))+'\n')
            with self.assertRaises(ValueError):
                r.replay(path,StringIO())

    def test_double_rounding(self):
        from summary import double_rounding
        self.assertEqual(double_rounding(),[dict(code="QJ2",numerator=10565,denominator=82863,
                                                 via_export="12.8",from_counts="12.7")])

    def test_evidence(self):
        out = StringIO()
        r.replay(r.HERE/'observations.jsonl',out)
        self.assertEqual(out.getvalue(),(r.HERE/'scores.csv').read_text(encoding='utf8'))


if __name__ == '__main__':
    unittest.main()
