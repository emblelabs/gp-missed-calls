"""Offline negative checks. All fake HTTP responses are local test doubles."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
if __package__:
    from . import replay
else:
    import replay


class SavedResults(unittest.TestCase):
    def test_task_order_and_owners(self):
        rows, stats = replay.fixture()
        data = json.loads((replay.HERE / 'result.json').read_text())
        self.assertEqual(data['fixture'], stats)
        self.assertEqual(len(rows),3)
        for name, owner_sequence in [('local_id_only', ['practice-a','practice-a','practice-a']),
                                     ('practice_and_local_id', ['practice-a','practice-b','practice-a'])]:
            tests = data[name]['writes']
            self.assertEqual([(t['practice'], t['call']) for t in tests], rows)
            self.assertEqual([t['saved_owner'] for t in tests], owner_sequence)
            self.assertEqual([t['correct_owner'] for t in tests],
                             [t['saved_owner'] == t['practice'] for t in tests])
            self.assertEqual(data[name]['distinct_saved'], sum(t['http'] == 201 for t in tests))
        retries = data['retry_after_acceptance']
        self.assertEqual([(r['practice'], r['call']) for r in retries],rows)
        self.assertTrue(all(r['http'] == 200 and r['same_record'] for r in retries))
        self.assertEqual([r['saved_status'] for r in retries], ['requested','accepted','requested'])
        self.assertEqual(data['ambiguous_control'], dict(prior_matches=2,http=412,unchanged_matches=2))

    def test_different_input_and_server_build_stop_before_start(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(replay, 'HERE',Path(tmp)), \
                patch.object(replay.shutil,'which',return_value='/unused'), \
                patch.object(replay.subprocess,'Popen') as start:
            other = Path(tmp)/'examples/queue_log'
            other.parent.mkdir()
            other.write_text('different')
            with self.assertRaises(ValueError):
                replay.fixture()
            with self.assertRaises(ValueError):
                with replay.temporary_server(other):
                    self.fail('A changed build must not run')
            start.assert_not_called()

    def test_partial_or_mismatched_search_does_not_count(self):
        draft = replay.task('Organization/100','demo-001','local')
        row = dict(draft,id='123')
        for changes in [dict(total=2), dict(link=[dict(relation='next')]),
                        dict(entry=[dict(resource=dict(row,identifier=[]))])]:
            bundle = dict(type='searchset',entry=[dict(resource=row)])
            bundle.update(changes)
            with self.assertRaises(ValueError):
                replay.matches(lambda *args:(200,bundle),draft)

    def test_http_success_without_a_persisted_task_is_inconclusive(self):
        new = replay.task('Organization/100','demo-001','local')
        def missing(*args):
            return (200,None) if args[0] == 'POST' else (200,dict(type='searchset',total=0))
        with self.assertRaises(ValueError):
            replay.submit(missing,new)


if __name__ == '__main__':
    unittest.main()
