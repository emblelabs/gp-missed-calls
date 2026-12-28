import io
import unittest
from pathlib import Path
from check_jobs import check

class JobExport(unittest.TestCase):
    bad = Path(__file__).with_name('job-export.csv').read_text()
    correct = bad.replace('W6,7', 'W6,1').replace('P2,2', 'P2,7')

    def test_seven_wrong_jobs(self):
        self.assertEqual(check(io.StringIO(self.bad)), [
            'Request E split across 2 jobs',
            'Multiple requests on one job: F, G',
        ])

    def test_correct_mapping(self):
        self.assertEqual(check(io.StringIO(self.correct)), [])

    def test_omitted_event(self):
        self.assertEqual(check(io.StringIO(self.correct.replace('P1,1\n', ''))),
                         ['Missing event P1 for request E'])

    def test_input_errors(self):
        for row in ('P2,1', 'UNKNOWN,7', 'P4,', 'W1,1,2'):
            with self.assertRaises(ValueError):
                check(io.StringIO(self.correct + row + '\n'))
        with self.assertRaises(ValueError):
            check(io.StringIO(self.correct.replace('event,job', 'job,event')))
