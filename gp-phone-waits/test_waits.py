"""Compare the duration archive with separate NHS England summary tables."""
import csv
import unittest
from pathlib import Path

import build


def rows(name):
    with (Path(__file__).with_name(name)).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Checks(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(build.bucket("CBT003","0","3.0"),("answered",0,3))
        self.assertEqual(build.bucket("CBT004","91_120","2.0"),("missed",1,2))
        self.assertEqual(build.bucket("CBT004","241_300","2.0"),("missed",2,2))
        self.assertEqual(build.bucket("CBT004",">300","1.0"),("missed",3,1))
        self.assertIsNone(build.bucket("CBT007",">300","5.0"))
        with self.assertRaises(ValueError):
            build.bucket("CBT004",">300","1.5")

    def test_workbook(self):
        published=[r for r in rows('waits.csv') if r['code']!='Unmapped']
        expected=rows('summary-check.csv')
        self.assertEqual(len(expected),44)
        self.assertEqual(len(published),44)
        actual={r['code']:r for r in published}
        self.assertEqual(set(actual),{r['code'] for r in expected})
        for source in expected:
            for k,v in source.items():
                self.assertEqual(actual[source['code']][k],v,(source['code'],k))

    def test_totals(self):
        data=rows('waits.csv')
        for r in data:
            for name in build.CONTROL:
                vals=[int(r[name+'_'+suffix]) for suffix in build.NAMES]
                total=sum(vals)
                self.assertEqual(total,int(r[name]))
                self.assertEqual(sum(vals[:2]),int(r[name+'_within_120s']))
                self.assertEqual(round(100*vals[3]/total,4),float(r[name+'_over_300s_pct']))
                self.assertEqual(round(100*sum(vals[:2])/total,4),float(r[name+'_within_120s_pct']))
        for name in ('answered','missed'):
            for level in ('ICB','Region'):
                for band,total in zip(build.NAMES,build.CONTROL[name]):
                    self.assertEqual(sum(int(r[name+'_'+band]) for r in data if r['level']==level),total)

    def test_boards(self):
        sample=[{k:v if k in ('code','level','area') else int(v) for k,v in r.items() if not k.endswith('_pct')} for r in rows('waits.csv')]
        self.assertEqual({r['code'] for r in build.count_overlaps(sample)},
                         {'QKK','QMF','QNC','QOP','QWE','QWU','QYG','S0E4D','Z9B2Z'})
        self.assertEqual(sum(build.above(r,sample[0],'answered_within_120s','answered') for r in sample if r['level']=='ICB' and r['code']!='Unmapped'),14)


if __name__=='__main__':
    unittest.main()
