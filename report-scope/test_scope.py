import csv
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
import audit
from build import HERE, controls
from select_sources import replay


class ScopeTests(TestCase):
    def test_counts(self):
        report=audit.verify()
        self.assertEqual(report['inputs']['accepted'],37)
        self.assertEqual(report['inputs']['held'],111)
        for key,mixed,other,swaps,changes in [('proposals',69,2,36,34),('whole',0,38,32,30)]:
            self.assertEqual(tuple(report[key][k] for k in
                                   ('mixed','different_group','change_on_reorder','count_change_on_reorder')),
                             (mixed,other,swaps,changes))
        for key,values in (('proposals',(1,71,18,0)),('whole',(34,38,1,1))):
            self.assertEqual(tuple(report[key][k] for k in
                                   ('accepted','held','would_reverse','correct_both_orders')),values)

    def test_sample(self):
        records=[r for r in controls() if r['code']=='QOX']
        with (HERE/'sample-results.csv').open(newline='') as f:
            actual=list(csv.DictReader(f))
        self.assertEqual(audit.score(records,actual)['accepted'],1)
        for i in range(4):
            for field,value in [('id','missing'),('trend','up'),('decision','other')]:
                bad=[dict(r) for r in actual]
                bad[i][field]=value
                with self.assertRaises(ValueError):
                    audit.score(records,bad)
        with self.assertRaises(ValueError):
            audit.score(records,actual[:-1])

    def test_no_silent_replacements_or_dropped_answers(self):
        lines=(HERE/'observations.jsonl').read_text().splitlines()
        with TemporaryDirectory() as d:
            file=Path(d)/'bad.jsonl'
            for edited in [lines[1:],lines[:-1],lines+[lines[0]]]:
                file.write_text('\n'.join(edited))
                with self.assertRaises(ValueError):
                    list(replay(file))
            for field,value in [('prompt','unknown'),('finish','length'),('output','{"table":"A"}')]:
                file.write_text(json.dumps({**json.loads(lines[0]),field:value})+'\n')
                with self.assertRaises(ValueError):
                    list(replay(file))

    def test_direction_by_exact_rates(self):
        self.assertEqual(audit.direction(1,4,2,8),'same')
        self.assertEqual(audit.direction(1,4,2,7),'up')
        self.assertEqual(audit.direction(54641,421719,51865,409945),'down')
        self.assertEqual(audit.direction(54641,421719,56085,429639),'up')
