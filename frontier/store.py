"""Transactional local experiment registry; one connection per process."""
import sqlite3
import json
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
 id TEXT PRIMARY KEY, config TEXT NOT NULL, state TEXT NOT NULL,
 created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS results (
 run_id TEXT NOT NULL REFERENCES runs(id), case_id TEXT NOT NULL,
 category TEXT NOT NULL, policy TEXT NOT NULL, correct INTEGER NOT NULL,
 answer TEXT NOT NULL, latency_ms REAL NOT NULL, input_tokens INTEGER,
 output_tokens INTEGER, error TEXT,
 PRIMARY KEY(run_id, case_id, policy));
CREATE TABLE IF NOT EXISTS approvals (
 id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id),
 policy TEXT NOT NULL, reviewer TEXT NOT NULL, note TEXT NOT NULL,
 created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
"""

@contextmanager
def connect(path):
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)
        with db:
            yield db
    finally:
        db.close()

def create_run(db, run_id, config):
    with db:
        db.execute("INSERT INTO runs(id,config,state) VALUES(?,?,'running')",
                   (run_id, json.dumps(config, sort_keys=True)))

def record(db, run_id, case_id, category, policy, correct, answer,
           latency_ms, input_tokens, output_tokens, error):
    with db:
        db.execute("INSERT INTO results VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (run_id, case_id, category, policy, int(correct), answer,
                    latency_ms, input_tokens, output_tokens, error))

def finish(db, run_id, state):
    with db:
        db.execute("UPDATE runs SET state=? WHERE id=?", (state, run_id))

def approve(db, run_id, policy, reviewer, note):
    row = db.execute("SELECT state,config FROM runs WHERE id=?", (run_id,)).fetchone()
    if not row or row["state"] != "complete":
        raise ValueError("approval requires a completed run")
    if policy not in json.loads(row["config"])["policies"]:
        raise ValueError("policy was not evaluated")
    if not reviewer.strip() or not note.strip():
        raise ValueError("reviewer and justification required")
    with db:
        return db.execute("INSERT INTO approvals(run_id,policy,reviewer,note) VALUES(?,?,?,?)",
                          (run_id, policy, reviewer, note)).lastrowid
