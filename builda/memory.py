"""Atomic experiment receipts in a local SQLite database."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3


def save_receipt(path: Path, result: dict, attempts: list[dict]) -> None:
    with closing(sqlite3.connect(path, timeout=10)) as connection, connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute(
            "CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, receipt TEXT NOT NULL)"
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS attempts (
               run_id TEXT NOT NULL REFERENCES runs(id),
               ordinal INTEGER NOT NULL, receipt TEXT NOT NULL,
               PRIMARY KEY (run_id, ordinal))"""
        )
        connection.execute(
            "INSERT INTO runs VALUES (?, ?)",
            (result["id"], json.dumps(result, allow_nan=False)),
        )
        connection.executemany(
            "INSERT INTO attempts VALUES (?, ?, ?)",
            (
                (result["id"], ordinal, json.dumps(attempt, allow_nan=False))
                for ordinal, attempt in enumerate(attempts)
            ),
        )
