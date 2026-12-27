"""Tests use edited fixtures separately from the measured model responses."""
import csv
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import supplier as s


HERE = Path(__file__).resolve().parent


class BuyerCheck(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.base = Path(self.folder.name)
        self.rows = list(s.report.inputs())
        self.code, _, self.values = self.rows[0]

    def test_materials(self):
        packet = self.base/'packet'
        s.prepare(packet)
        with self.assertRaises(FileExistsError):
            s.prepare(packet)
        for name in ('counts.csv','reply.csv','README.md'):
            self.assertEqual((packet/name).read_bytes(),(HERE/'packet'/name).read_bytes())
        with (packet/'counts.csv').open() as f:
            values = csv.DictReader(f)
            self.assertEqual(values.fieldnames,['code','area',*s.report.FIELDS])
            rows=list(values)
            self.assertEqual(len(rows),36)
            self.assertEqual(len({r['code'] for r in rows}),36)
            self.assertNotIn('Unmapped',{r['code'] for r in rows})

    def test_outcomes(self):
        cases = [
            (['reported','missed_over_300s','missed','17.20'],'correct',1,1,1),
            (['reported','missed_over_300s','missed','17.1714'],'wrong_number_only',0,1,1),
            (['reported','missed_over_300s','answered','17.2'],'wrong_fields',1,0,0),
            (['reported','missed_over_300s','answered','11.1'],'wrong_fields',0,0,0),
            (['withheld','','',''],'withheld','','',''),
            (['withheld','','','1'],'invalid','','',''),
            (['reported','missed_over_300s','answered','NaN'],'invalid','','',''),
            (['reported','missed_over_300s','answered','=2+2'],'invalid','','',''),
            (['reported','missed_over_300s','not_a_count','1'],'invalid','','',''),
            (None,'missing','','',''),(['','','',''],'missing','','','')]
        for row,status,num,pair,calc in cases:
            with self.subTest(row=row):
                r = s.evaluate(self.code,self.values,row)
                self.assertEqual((r['verdict'],r['number_correct'],r['pair_correct'],r['recalculated_correct']),
                                 (status,num,pair,calc))

    def test_measured_example_matches_original(self):
        out,log = StringIO(),StringIO()
        s.compare([HERE/'example.csv',HERE/'packet'/'reply.csv'],out,log)
        got = list(csv.DictReader(StringIO(out.getvalue())))
        self.assertEqual(len(got),72)
        self.assertTrue(all(r['supplier']=='2' and r['verdict']=='missing' for r in got[36:]))
        with (HERE/'scores.csv').open() as old:
            records=list(csv.DictReader(old))
        for new,previous in zip(got[:36],records,strict=True):
            self.assertEqual(new['supplier'],'1')
            self.assertEqual(new['verdict'],'wrong_fields')
            for a,b in [('submitted_pct','model_pct'),('recalculated_pct','calculated_pct'),
                        ('pair_correct','pair_correct'),('code','code'),('numerator','numerator'),
                        ('denominator','denominator'),('number_correct','model_match')]:
                self.assertEqual(new[a],previous[b])
        self.assertIn('wrong percentages across all complete replies 36',log.getvalue())

    def test_omissions_stay_visible(self):
        p=self.base/'reply.csv'
        p.write_text(','.join(s.HEADER)+'\nQWE,reported,missed_over_300s,missed,20.0\nQJ2,withheld,,,\n')
        out,log = StringIO(),StringIO()
        s.compare([p],out,log)
        rows={r['code']:r['verdict'] for r in csv.DictReader(StringIO(out.getvalue()))}
        self.assertEqual((len(rows),rows['QWE'],rows['QJ2']),(36,'correct','withheld'))
        self.assertEqual(list(rows.values()).count('missing'),34)

    def test_ambiguity_rejects_batch(self):
        p=self.base/'reply.csv'
        header=','.join(s.HEADER)+'\n'
        for bad in ('',header+'QWE,,,,\nQWE,,,,',header+'ZZZ,,,,',header+'QWE,withheld',header+'QWE,,,,,extra'):
            p.write_text(bad)
            out,log=StringIO(),StringIO()
            with self.assertRaises(ValueError):
                s.compare([HERE/'example.csv',p],out,log)
            self.assertEqual(out.getvalue(),'')
            self.assertEqual(log.getvalue(),'')


if __name__=='__main__':
    unittest.main()
