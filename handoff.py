"""Replay synthetic enquiries through a local, staff-only review queue."""
import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from demo import DATA, run

CASES = {case["id"]: case["query"] for case in DATA["questions"]}


def connect(database=":memory:"):
    db = sqlite3.connect(database, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("""
        CREATE TABLE IF NOT EXISTS ticket(
            case_id TEXT PRIMARY KEY,
            reason TEXT NOT NULL,
            source TEXT,
            state TEXT NOT NULL CHECK (state IN ('draft', 'review', 'claimed', 'closed')),
            owner TEXT,
            CHECK ((state IN ('claimed', 'closed')) = (owner IS NOT NULL)),
            CHECK (state != 'draft' OR source IS NOT NULL),
            CHECK (state != 'review' OR source IS NULL)
        )
    """)
    return db


def submit(db, case_id):
    """The fixture ID is also the delivery ID. A retry never overwrites staff work."""
    result = run(CASES[case_id])
    source = result["ranked"][0] if result["ranked"] else None
    with db:
        change = db.execute("""
            INSERT INTO ticket(case_id, state, reason, source) VALUES (?, ?, ?, ?)
            ON CONFLICT(case_id) DO NOTHING
        """, (case_id, result["route"], result["reason"], source))
    return change.rowcount == 1


def claim(db, case_id, owner):
    """Only one worker can win the transition from an unclaimed state."""
    if not owner.strip():
        raise ValueError("worker ID required")
    with db:
        change = db.execute("""
            UPDATE ticket SET state = 'claimed', owner = ?
            WHERE case_id = ? AND state IN ('draft', 'review')
        """, (owner, case_id))
    return change.rowcount == 1


def finish(db, case_id, owner):
    with db:
        change = db.execute("""
            UPDATE ticket SET state = 'closed'
            WHERE case_id = ? AND state = 'claimed' AND owner = ?
        """, (case_id, owner))
    return change.rowcount == 1


def inbox(db):
    """Prioritize unsupported requests and attach only a selected source passage."""
    for row in db.execute("""
        SELECT * FROM ticket WHERE state != 'closed'
        ORDER BY CASE state WHEN 'review' THEN 0 WHEN 'draft' THEN 1 ELSE 2 END, rowid
    """):
        result = dict(row)
        result["draft"] = DATA["docs"].get(row["source"])
        yield result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--db", type=Path, help="optional local SQLite file for replaying deliveries")
    cli.add_argument("cases", nargs="+", choices=list(CASES))
    args = cli.parse_args()
    with closing(connect(args.db or ":memory:")) as db:
        created = sum(submit(db, key) for key in args.cases)
        print(json.dumps({"created": created, "duplicates": len(args.cases) - created,
                          "inbox": list(inbox(db))}, indent=2))


if __name__ == "__main__":
    main()
