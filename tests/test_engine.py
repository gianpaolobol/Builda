import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from builda.contracts import Case, Problem
from builda.evolution import run
from builda.program import Program
from builda.problems import load_problem


class EngineTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / "results.sqlite"

    def test_program_schema_and_bounds(self):
        program = Program((10, -5), 3, 1, 0, 12)
        self.assertEqual(program, Program.from_dict(json.loads(json.dumps(program.to_dict()))))
        self.assertAlmostEqual(program.predict((2, 1)), 3)
        for invalid in [float("nan"), float("inf"), 10**1000, "2", True]:
            with self.subTest(invalid=str(invalid)[:10]), self.assertRaises(ValueError):
                program.predict((invalid, 1))
        with self.assertRaises(ValueError):
            Program.from_dict({**program.to_dict(), "weights": [True, 0]})
        with self.assertRaises(ValueError):
            Program.from_dict({**program.to_dict(), "script": "invalid"})

    def test_search_replays_on_both_tasks_and_records_lineage(self):
        for task in ("calibration", "terrain"):
            with self.subTest(task=task):
                problem = load_problem(task)
                first = run(problem, seed=11, budget=256, database=self.database)
                second = run(problem, seed=11, budget=256, database=self.database)
                ignored = {"id", "elapsed_seconds"}
                self.assertEqual(
                    {key: val for key, val in first.items() if key not in ignored},
                    {key: val for key, val in second.items() if key not in ignored},
                )
                self.assertTrue(first["accepted"])
                with sqlite3.connect(self.database) as conn:
                    rows = conn.execute(
                        "SELECT receipt FROM attempts WHERE run_id=? ORDER BY ordinal", (first["id"],)
                    ).fetchall()
                    self.assertEqual(len(rows), 256)
                    trials = [json.loads(row[0]) for row in rows]
                    baseline = Program.from_dict(first["baseline"])
                    seen = {baseline.fingerprint}
                    for trial in trials:
                        self.assertTrue(set(trial["parents"]).issubset(seen))
                        if trial["status"] == "scored":
                            self.assertNotIn(trial["fingerprint"], seen)
                            seen.add(trial["fingerprint"])
                        else:
                            self.assertIn(trial["fingerprint"], seen)
                    self.assertEqual(len(seen), first["evaluations"])

    def test_holdout_labels_cannot_change_selected_program(self):
        problem = load_problem("calibration")
        development, validation, holdout = problem.splits
        replaced = tuple(Case(row.features, -row.target) for row in holdout)
        changed = Problem(problem.name, problem.feature_count, problem.baseline,
                          (development, validation, replaced), problem.minimum_gain)
        options = {"seed": 11, "budget": 80, "database": self.database}
        self.assertEqual(run(problem, **options)["champion_sha256"],
                         run(changed, **options)["champion_sha256"])

    def test_storage_errors_are_reported(self):
        with patch("builda.evolution.save_receipt", side_effect=OSError("write failed")):
            with self.assertRaisesRegex(OSError, "write failed"):
                run(load_problem("calibration"), seed=11, budget=1, database=self.database)
