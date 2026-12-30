"""No PBX, private logs or outbound calls. The only input is a fictional exercise."""
from pathlib import Path
import unittest

if __package__:
    from .queue_events import audit, candidates
else:
    from queue_events import audit, candidates

LOG = Path(__file__).parent / "examples" / "queue_log"
ENTER = "1798610400|demo-001|practice-a|NONE|ENTERQUEUE|||2"
ABANDON = "1798610417|demo-001|practice-a|NONE|ABANDON|1|2|17"
ANSWER = [
    "1798610408|demo-001|practice-a|PJSIP/desk-a|CONNECT|8|bridge-001|3",
    "1798610420|demo-001|practice-a|PJSIP/desk-a|COMPLETECALLER|8|12|2",
]
EXPECTED = [
    {"practice": "practice-a", "call": "demo-001"},
    {"practice": "practice-b", "call": "demo-001"},
    {"practice": "practice-a", "call": "demo-003"},
]


class QueueEvents(unittest.TestCase):
    def held(self, rows):
        result = audit(iter(rows))
        self.assertEqual((result["candidates"], result["held"], result["answered"]), ([], 1, 0))

    def test_two_sites_opaque_output_and_replayed_pair(self):
        with LOG.open() as stream:
            self.assertEqual(audit(stream), dict(candidates=EXPECTED, held=0, answered=1, duplicate_rows=2))
        rows = LOG.read_text().splitlines()
        self.assertEqual(candidates(rows + rows), EXPECTED)
        self.assertEqual(candidates([]), [])

    def test_optional_empty_name_and_windows_lines(self):
        self.assertEqual(candidates([ENTER+"|\r\n", ABANDON+"\r\n"]), EXPECTED[:1])
        self.assertEqual(candidates([ENTER, ABANDON, ABANDON]), EXPECTED[:1])

    def test_late_conflicts_suppress_only_the_matching_site(self):
        rows = LOG.read_text().splitlines()
        result = audit(rows + ANSWER)
        self.assertEqual(result["candidates"], EXPECTED[1:])
        self.assertEqual(result["held"], 1)

    def test_completed_calls_are_answered_not_candidates(self):
        for reason in ("COMPLETECALLER", "COMPLETEAGENT"):
            result = audit([ENTER, ANSWER[0], ANSWER[1].replace("COMPLETECALLER", reason)])
            self.assertEqual(result, dict(candidates=[], answered=1, held=0, duplicate_rows=0))

    def test_transfers_timeout_and_unsupported_events_hold(self):
        for extra in ("EXITWITHTIMEOUT|1|2|17", "TRANSFER|desk|local|8|9|2",
                      "BLINDTRANSFER|desk|local|8|9|2", "ATTENDEDTRANSFER|APP|desk|8|9|2",
                      "RINGNOANSWER|300", "EXITEMPTY|1|2|17", "NEW_EVENT|ignored"):
            row = "1798610417|demo-001|practice-a|NONE|" + extra
            with self.subTest(event=extra):
                self.held([ENTER, row])
                self.held([ENTER, ABANDON, row])

    def test_conflicting_or_partial_history(self):
        for sequence in ([ENTER], [ABANDON], [ABANDON, ENTER], [ENTER, ANSWER[0]], [ENTER, ANSWER[1]],
                         [ENTER, ABANDON, ANSWER[0]], [ENTER, ABANDON, ENTER.replace("400|","401|")],
                         [ENTER, ABANDON, ABANDON.replace("|1|2|", "|2|2|")],
                         [ENTER, ABANDON, "1798610418|demo-001|practice-a"],
                         [ENTER, ABANDON.replace("NONE", "PJSIP/desk-a")]):
            self.held(sequence)

    def test_bad_positions_wait_fields_and_times(self):
        for tail in ("1|2|16", "0|2|17", "3|2|17", "1|1|17", "1|2|+17", "1|2|17|", "1|2", "1|2| 17"):
            self.held([ENTER, ABANDON.replace("1|2|17", tail)])
        self.held([ENTER, ABANDON.replace("417|","399|")])
        self.held([ENTER, ABANDON.replace("417|","4x7|")])

    def test_no_caller_fields_or_invalid_identifiers(self):
        marker = "private-marker"
        for start in (ENTER+"|"+marker, ENTER.replace("|||", "||"+marker+"|"),
                      ENTER.replace("|||", "|"+marker+"||")):
            self.held([start, ABANDON])
            self.assertNotIn(marker, repr(audit([start, ABANDON])))
        for bad in (marker, ENTER.replace("demo-001",marker), ABANDON.replace("practice-a",marker),
                    ENTER+"x"*256, ENTER.replace("demo-001", "NONE")):
            with self.assertRaises(ValueError) as err:
                candidates([ENTER, ABANDON, bad])
            self.assertNotIn(marker, str(err.exception))


if __name__ == "__main__":
    unittest.main()
