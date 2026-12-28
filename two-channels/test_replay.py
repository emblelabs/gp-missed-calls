import unittest
from collections import Counter
from replay import load, merges, score

class TwoChannels(unittest.TestCase):
    def test_all_merges(self):
        data=load()
        orders={tuple(x['event'] for x in seq) for seq in merges(data)}
        self.assertEqual(len(orders),84)
        for seq in orders:
            for c,n in [('P',3),('W',6)]:
                self.assertEqual([s for s in seq if s.startswith(c)],[c+str(i) for i in range(1,n+1)])

    def test_correct_count_can_hide_two_failures(self):
        results=Counter(score(seq,'contact') for seq in merges(load()))
        self.assertEqual(set(results),{(7,'F','E'),(7,'G','E')})
        self.assertEqual(sum(results.values()),84)

    def test_open_every_event(self):
        for seq in merges(load()):
            self.assertEqual(score(seq,'event'),(9,'','EF'))

    def test_verified_reference(self):
        for seq in merges(load()):
            self.assertEqual(score(seq,'request'),(7,'',''))

    def test_distinct_contact_per_request(self):
        other=[dict(x,contact=x['request']) for x in load()]
        for seq in merges(other):
            self.assertEqual(score(seq,'contact'),(7,'',''))

    def test_unknown_input(self):
        with self.assertRaises(ValueError):
            list(merges([{'channel':'unknown'}]))

if __name__=='__main__':
    unittest.main()
