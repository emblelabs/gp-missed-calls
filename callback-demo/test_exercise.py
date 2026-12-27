import sqlite3
import unittest

from exercise import sample, snapshot


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.db = sample()
        self.addCleanup(self.db.close)

    def test_equal_attempt_counts_can_hide_different_results(self):
        for scenario, tried, reached in [("retry", 2, 0), ("no_reply", 3, 0), ("acknowledged", 3, 3)]:
            with self.subTest(scenario=scenario):
                s = snapshot(self.db, scenario, 15)
                self.assertEqual((s["requests"], s["attempts"], s["tried"], s["reached"]),
                                 (3, 3, tried, reached))
        retry = snapshot(self.db, "retry", 15)
        self.assertEqual(retry["untouched"], ["REQ-C"])
        self.assertEqual(retry["unconfirmed"], ["REQ-A", "REQ-B"])

    def test_attempt_and_acknowledgement_have_separate_cutoffs(self):
        for minute, attempts, tried, reached in [(15, 3, 2, 0), (16, 4, 3, 0), (17, 4, 3, 1)]:
            s = snapshot(self.db, "retry", minute)
            self.assertEqual((s["attempts"], s["tried"], s["reached"]), (attempts, tried, reached))
        self.assertEqual(snapshot(self.db, "retry", 16)["unconfirmed"], ["REQ-A", "REQ-B", "REQ-C"])
        self.assertEqual(snapshot(self.db, "retry", 17)["unconfirmed"], ["REQ-A", "REQ-B"])

    def test_ignore_future_requests_and_calls_before_the_request(self):
        self.db.execute("INSERT INTO attempts VALUES ('retry', 'TRY-X', 'REQ-C', 0, 1)")
        self.assertEqual(snapshot(self.db, "retry", 1)["untouched"], ["REQ-A", "REQ-B"])
        self.assertEqual(snapshot(self.db, "retry", 2)["attempts"], 0)

    def test_distinct_acknowledged_calls_on_one_request_count_once(self):
        self.db.execute("INSERT INTO attempts VALUES ('acknowledged', 'TRY-X', 'REQ-A', 6, 7)")
        s = snapshot(self.db, "acknowledged", 8)
        self.assertEqual((s["attempts"], s["tried"], s["reached"]), (3, 2, 1))

    def test_same_attempt_cannot_be_recorded_twice(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO attempts VALUES ('retry', 'TRY-1', 'REQ-A', 4, NULL)")
