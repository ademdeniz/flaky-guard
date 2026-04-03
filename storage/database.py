"""
SQLite storage layer for flaky-guard.

Tables:
  runs    — each ingested JUnit XML file (one per test run)
  results — individual test case outcomes within a run
"""

import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional

DB_PATH = Path(__file__).parent.parent / "flaky_guard.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS runs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                source_file TEXT NOT NULL,
                suite_name  TEXT,
                ingested_at TEXT NOT NULL DEFAULT (datetime('now')),
                total       INTEGER DEFAULT 0,
                passed      INTEGER DEFAULT 0,
                failed      INTEGER DEFAULT 0,
                skipped     INTEGER DEFAULT 0,
                errors      INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS results (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id        INTEGER NOT NULL REFERENCES runs(id),
                test_name     TEXT NOT NULL,
                classname     TEXT,
                status        TEXT NOT NULL CHECK(status IN ('passed','failed','skipped','error')),
                duration_sec  REAL,
                error_message TEXT,
                error_type    TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_results_test_name ON results(test_name);
            CREATE INDEX IF NOT EXISTS idx_results_run_id    ON results(run_id);
        """)


def save_run(source_file: str, suite_name: Optional[str], counts: Dict[str, int]) -> int:
    """Insert a run record and return its id."""
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO runs (source_file, suite_name, total, passed, failed, skipped, errors)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                source_file,
                suite_name,
                counts.get("total", 0),
                counts.get("passed", 0),
                counts.get("failed", 0),
                counts.get("skipped", 0),
                counts.get("errors", 0),
            ),
        )
        return cur.lastrowid


def save_results(run_id: int, results: List[Dict[str, Any]]) -> None:
    with get_conn() as conn:
        conn.executemany(
            """INSERT INTO results (run_id, test_name, classname, status, duration_sec, error_message, error_type)
               VALUES (:run_id, :test_name, :classname, :status, :duration_sec, :error_message, :error_type)""",
            [dict(r, run_id=run_id) for r in results],
        )


def get_all_runs() -> List[Dict]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM runs ORDER BY ingested_at DESC").fetchall()
        return [dict(r) for r in rows]


def get_test_history(test_name: str) -> List[Dict]:
    """Return all results for a given test, ordered oldest first."""
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT r.status, r.duration_sec, r.error_message, r.error_type,
                      rn.ingested_at, rn.source_file
               FROM results r
               JOIN runs rn ON rn.id = r.run_id
               WHERE r.test_name = ?
               ORDER BY rn.ingested_at ASC""",
            (test_name,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_all_test_names() -> List[str]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT DISTINCT test_name FROM results ORDER BY test_name"
        ).fetchall()
        return [r["test_name"] for r in rows]


def get_run_count() -> int:
    with get_conn() as conn:
        return conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0]


def get_result_count() -> int:
    with get_conn() as conn:
        return conn.execute("SELECT COUNT(*) FROM results").fetchone()[0]
