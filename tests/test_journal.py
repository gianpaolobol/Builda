from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from builda.evaluator import mean_absolute_error
from builda.evolution import run
from builda.memory import inspect_experiment, list_experiments
from builda.problems import load_problem


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.folder = self.enterContext(TemporaryDirectory())
        self.database = Path(self.folder) / "journal.sqlite"

    def test_evaluator_failure_keeps_completed_and_pending_candidates(self):
        calls = 0

        def evaluator(program, cases):
            nonlocal calls
            calls += 1
            if calls == 3:
                raise RuntimeError("evaluator failed")
            return mean_absolute_error(program, cases)

        with patch("builda.evolution.mean_absolute_error", side_effect=evaluator):
            with self.assertRaises(RuntimeError):
                run(load_problem("calibration"), seed=11, budget=8, database=self.database)
        history = list_experiments(self.database)
        record = inspect_experiment(self.database, history[0]["id"])
        self.assertEqual(record["state"], "failed")
        self.assertEqual(record["error_type"], "RuntimeError")
        self.assertNotIn("receipt", record)
        self.assertEqual(record["attempts"][0]["status"], "scored")
        self.assertEqual(record["attempts"][-1]["status"], "evaluating")

    def test_process_exit_preserves_durable_progress(self):
        script = """
import os
from pathlib import Path
from unittest.mock import patch
from builda.evolution import run
from builda.problems import load_problem
from builda.evaluator import mean_absolute_error
calls = 0
def evaluator(program, cases):
    global calls
    calls += 1
    if calls == 3:
        os._exit(17)
    return mean_absolute_error(program, cases)
with patch("builda.evolution.mean_absolute_error", side_effect=evaluator):
    run(load_problem("calibration"), seed=11, budget=8, database=Path(__import__('sys').argv[1]))
"""
        process = subprocess.run([sys.executable, "-c", script, str(self.database)], timeout=10)
        self.assertEqual(process.returncode, 17)
        record = inspect_experiment(self.database, list_experiments(self.database)[0]["id"])
        self.assertEqual(record["state"], "unfinished")
        self.assertEqual(record["attempts"][0]["status"], "scored")
        self.assertEqual(record["attempts"][-1]["status"], "evaluating")

    def test_completion_and_legacy_database(self):
        result = run(load_problem("calibration"), seed=11, budget=8, database=self.database)
        record = inspect_experiment(self.database, result["id"])
        self.assertEqual(record["state"], "completed")
        self.assertEqual(record["receipt"], result)
        self.assertEqual(len(record["attempts"]), 8)
        with closing(sqlite3.connect(self.database)) as connection, connection:
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
            connection.execute("DROP TABLE journal_attempts")
            connection.execute("DROP TABLE experiment_journal")
        legacy = inspect_experiment(self.database, result["id"])
        self.assertEqual(legacy["state"], "legacy")
        self.assertEqual(len(legacy["attempts"]), 8)
        self.assertEqual(list_experiments(self.database)[0]["id"], result["id"])

    def test_interruption_is_not_promoted_and_missing_read_does_not_create_file(self):
        with patch("builda.evolution.mean_absolute_error", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                run(load_problem("terrain"), seed=11, budget=8, database=self.database)
        record = inspect_experiment(self.database, list_experiments(self.database)[0]["id"])
        self.assertEqual(record["state"], "interrupted")
        self.assertNotIn("receipt", record)
        missing = Path(self.folder) / "missing.sqlite"
        with self.assertRaises(sqlite3.OperationalError):
            list_experiments(missing)
        self.assertFalse(missing.exists())
