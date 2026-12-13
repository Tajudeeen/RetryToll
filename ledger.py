"""SQLite reservations. One budget per assignment database."""

import sqlite3


class Ledger:
    def __init__(self, path, cap):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS budget (id INTEGER PRIMARY KEY,cap INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS ops (key TEXT PRIMARY KEY,amount INTEGER NOT NULL,state TEXT NOT NULL);
        """)
        if type(cap) != int or cap < 0:
            raise ValueError()
        self.db.execute("INSERT OR IGNORE INTO budget VALUES(1,?)", (cap,))
        if self.db.execute("SELECT cap FROM budget").fetchone()[0] != cap:
            raise ValueError("cap mismatch")

    def reserve(self, key, cost):
        if type(cost) != int or cost <= 0 or not key:
            raise ValueError()
        return (
            self.db.execute(
                """INSERT OR IGNORE INTO ops SELECT ?,?,'pending'
        WHERE ? <= (SELECT cap FROM budget) - (SELECT COALESCE(SUM(amount),0) FROM ops WHERE state!='cancelled')
        AND NOT EXISTS(SELECT 1 FROM ops WHERE state='unknown')""",
                (key, cost, cost),
            ).rowcount
            == 1
        )

    def resolve(self, key, state):
        if state not in ("unknown", "paid", "cancelled"):
            raise ValueError()
        return (
            self.db.execute(
                "UPDATE ops SET state=? WHERE key=? AND state IN ('pending','unknown')",
                (state, key),
            ).rowcount
            == 1
        )
