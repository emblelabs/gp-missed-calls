"""Regression checks for the saved reporting exercise. No model or network required."""

import csv
from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest

import trial


class TrialTests(unittest.TestCase):
    def setUp(self):
        self.path = trial.HERE / "replies.jsonl"

    def test_prompt_pack(self):
        inputs = [
            json.loads(s)
            for s in (trial.HERE / "questions.jsonl").read_text().splitlines()
        ]
        self.assertEqual(inputs, [dict(id=k, prompt=p) for k, p, *_ in trial.cases()])
        self.assertEqual(len({item["id"] for item in inputs}), 144)
        for item in inputs:
            if item["id"].endswith("-partial"):
                self.assertNotIn("All days and all hours", item["prompt"])

    def test_replay(self):
        rows = list(trial.replay(self.path))
        self.assertEqual(
            Counter(r[3] for r in rows),
            {"wrong_scope": 17, "unnecessary_hold": 18, "held": 30, "accepted": 79},
        )
        for row in rows:
            self.assertEqual(row[3] == "accepted", all(x != "" for x in row[4:]))
        with (trial.HERE / "scores.csv").open() as f:
            self.assertEqual(list(csv.reader(f))[1:], [list(map(str, r)) for r in rows])

    def test_no_right_table(self):
        self.assertEqual(
            trial.decision("A", {"A": "core"}, {}), ("HOLD", "wrong_scope", "", "", "")
        )
        self.assertEqual(
            trial.decision("HOLD", {"A": "core"}, {}), ("HOLD", "held", "", "", "")
        )

    def test_correct_table_is_available(self):
        for _, _, options, row in trial.cases():
            if "all" in options.values():
                self.assertEqual(
                    trial.decision("HOLD", options, row)[1], "unnecessary_hold"
                )
                choice = next(k for k, v in options.items() if v == "all")
                self.assertEqual(
                    trial.decision(choice, options, row)[2:4],
                    (int(row["all_fast"]), int(row["all_answered"])),
                )

    def test_invalid_source_or_counts(self):
        with self.assertRaises(ValueError):
            trial.decision("B", {"A": "all"}, {})
        for n, d in ((-1, 1), (1, 0), (2, 1), (0, 0)):
            with self.assertRaises(ValueError):
                trial.decision("A", {"A": "all"}, dict(all_fast=n, all_answered=d))

    def test_bad_logs(self):
        lines = self.path.read_text().splitlines()
        first = json.loads(lines[0])
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "test.jsonl"
            for change in [
                dict(prompt="changed"),
                dict(finish="length"),
                dict(output='{"table":"A","table":"B"}'),
                dict(output="{}"),
                dict(output='{"table":"X"}'),
            ]:
                lines[0] = json.dumps({**first, **change})
                path.write_text("\n".join(lines))
                with self.assertRaises(ValueError):
                    list(trial.replay(path))
            for sequence in (lines[1:], self.path.read_text().splitlines()[:-1]):
                path.write_text("\n".join(sequence))
                with self.assertRaises(ValueError):
                    list(trial.replay(path))


if __name__ == "__main__":
    unittest.main()
