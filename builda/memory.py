"""SQLite receipts and durable progress for experiments."""

from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from uuid import uuid4



def code_fingerprint() -> str:
    digest = sha256()
    for path in sorted(Path(__file__).parent.glob("*.py")):
        digest.update(path.name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def initialize(connection: sqlite3.Connection) -> None:
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, receipt TEXT NOT NULL)")
    connection.execute(
        """CREATE TABLE IF NOT EXISTS attempts (
           run_id TEXT NOT NULL REFERENCES runs(id),
           ordinal INTEGER NOT NULL, receipt TEXT NOT NULL,
           PRIMARY KEY (run_id, ordinal))"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS experiment_journal (
           id TEXT PRIMARY KEY, state TEXT NOT NULL, metadata TEXT NOT NULL,
           started_at TEXT NOT NULL, updated_at TEXT NOT NULL, error_type TEXT)"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS journal_attempts (
           run_id TEXT NOT NULL REFERENCES experiment_journal(id),
           ordinal INTEGER NOT NULL, receipt TEXT NOT NULL,
           PRIMARY KEY (run_id, ordinal))"""
    )


class ExperimentJournal:
    def __init__(self, path: Path, metadata: dict):
        self.path = path
        self.metadata = metadata
        self.id = str(uuid4())

    def __enter__(self):
        self.connection = sqlite3.connect(self.path, timeout=10)
        try:
            with self.connection:
                initialize(self.connection)
                now = timestamp()
                self.connection.execute(
                    "INSERT INTO experiment_journal VALUES (?, ?, ?, ?, ?, ?)",
                    (self.id, "unfinished", json.dumps(self.metadata, allow_nan=False), now, now, None),
                )
        except BaseException:
            self.connection.close()
            raise
        return self

    def record_trial(self, ordinal: int, receipt: dict) -> None:
        with self.connection:
            self.connection.execute(
                """INSERT INTO journal_attempts VALUES (?, ?, ?)
                   ON CONFLICT(run_id, ordinal) DO UPDATE SET receipt=excluded.receipt""",
                (self.id, ordinal, json.dumps(receipt, allow_nan=False)),
            )
            self.connection.execute(
                "UPDATE experiment_journal SET updated_at=? WHERE id=?", (timestamp(), self.id)
            )

    def __exit__(self, error_type, error, traceback):
        try:
            if error_type is not None:
                state = "interrupted" if issubclass(error_type, (KeyboardInterrupt, SystemExit)) else "failed"
                with self.connection:
                    self.connection.execute(
                        """UPDATE experiment_journal SET state=?, error_type=?, updated_at=?
                           WHERE id=? AND state='unfinished'""",
                        (state, error_type.__name__, timestamp(), self.id),
                    )
        finally:
            self.connection.close()


def save_receipt(path: Path, result: dict, attempts: list[dict]) -> None:
    with closing(sqlite3.connect(path, timeout=10)) as connection, connection:
        initialize(connection)
        connection.execute(
            "INSERT INTO runs VALUES (?, ?)", (result["id"], json.dumps(result, allow_nan=False)),
        )
        connection.executemany(
            "INSERT INTO attempts VALUES (?, ?, ?)",
            ((result["id"], ordinal, json.dumps(attempt, allow_nan=False))
             for ordinal, attempt in enumerate(attempts)),
        )
        connection.execute(
            "UPDATE experiment_journal SET state='completed', updated_at=? WHERE id=?",
            (timestamp(), result["id"]),
        )


def inspect_experiment(path: Path, identifier: str) -> dict:
    """Read a journal or legacy receipt without creating a missing database."""
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as connection:
        connection.execute("BEGIN")
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        row = None
        if "experiment_journal" in tables:
            row = connection.execute(
                "SELECT state, metadata, started_at, updated_at, error_type FROM experiment_journal WHERE id=?",
                (identifier,),
            ).fetchone()
        if row:
            trials = connection.execute(
                "SELECT ordinal, receipt FROM journal_attempts WHERE run_id=? ORDER BY ordinal", (identifier,),
            ).fetchall()
            result = {
                "id": identifier, "state": row[0], "metadata": json.loads(row[1]),
                "started_at": row[2], "updated_at": row[3], "error_type": row[4],
                "attempts": [{"ordinal": ordinal, **json.loads(receipt)} for ordinal, receipt in trials],
            }
        else:
            result = {"id": identifier, "state": "legacy", "attempts": []}
        receipt = None
        if "runs" in tables:
            receipt = connection.execute("SELECT receipt FROM runs WHERE id=?", (identifier,)).fetchone()
        if not row and not receipt:
            raise ValueError("Experiment identifier not found.")
        if receipt:
            result["receipt"] = json.loads(receipt[0])
            if not row and "attempts" in tables:
                legacy = connection.execute(
                    "SELECT ordinal, receipt FROM attempts WHERE run_id=? ORDER BY ordinal", (identifier,),
                ).fetchall()
                result["attempts"] = [
                    {"ordinal": ordinal, **json.loads(attempt)} for ordinal, attempt in legacy
                ]
        return result


def list_experiments(path: Path, limit: int = 20) -> list[dict]:
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("History limit must be between 1 and 100.")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as connection:
        connection.execute("BEGIN")
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        result = []
        if "experiment_journal" in tables:
            rows = connection.execute(
                "SELECT id, state, started_at, metadata FROM experiment_journal ORDER BY started_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            result = [
                {"id": identifier, "state": state, "started_at": started, "metadata": json.loads(metadata)}
                for identifier, state, started, metadata in rows
            ]
        if len(result) < limit and "runs" in tables:
            query = "SELECT id, receipt FROM runs"
            if "experiment_journal" in tables:
                query += " WHERE id NOT IN (SELECT id FROM experiment_journal)"
            rows = connection.execute(query + " ORDER BY rowid DESC LIMIT ?", (limit - len(result),)).fetchall()
            result.extend({"id": identifier, "state": "legacy", "metadata": json.loads(receipt)}
                          for identifier, receipt in rows)
        return result
