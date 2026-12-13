"""Local policy gate. Only wrap tools with a known maximum charge per call."""
from contextlib import contextmanager
import hashlib
import json
import sqlite3
import time


class Stopped(RuntimeError):
    """The tool was not dispatched."""


def _integer(n):
    if type(n) is not int or not 0 < n <= 2**53 - 1:
        raise ValueError("Use a positive integer in the smallest billing unit")
    return n


def _label(s):
    if not isinstance(s, str) or not s.strip() or len(s) > 150:
        raise ValueError("Use a nonempty label up to 150 characters")
    return s


def _json(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


class Task:
    """One connection per worker. Operators, not agents, own approval decisions."""

    def __init__(self, path, name, *, cap, max_calls, review_after, unit="shannons"):
        self.name = _label(name)
        policy = (_integer(cap), _integer(max_calls), _integer(review_after), _label(unit))
        self.db = sqlite3.connect(path, timeout=10, isolation_level=None)
        try:
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS rt_tasks(
                  task TEXT PRIMARY KEY, cap INTEGER, maximum INTEGER,
                  threshold INTEGER, unit TEXT);
                CREATE TABLE IF NOT EXISTS rt_calls(
                  task TEXT, operation TEXT, tool TEXT, digest TEXT, cost INTEGER,
                  decision TEXT, state TEXT, started INTEGER, elapsed_ms INTEGER,
                  output TEXT, PRIMARY KEY(task,operation));
            """)
            with self._write():
                self.db.execute("INSERT OR IGNORE INTO rt_tasks VALUES (?,?,?,?,?)",
                                (self.name, *policy))
                if self._policy() != policy:
                    raise ValueError("Existing task has a different policy")
        except BaseException:
            self.db.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.db.close()

    @contextmanager
    def _write(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def _policy(self):
        return self.db.execute("SELECT cap,maximum,threshold,unit FROM rt_tasks WHERE task=?",
                               (self.name,)).fetchone()

    def call(self, operation, tool, payload, cost, run, *, approved=False):
        """Bind an idempotency key to the tool, JSON input and fixed quote."""
        _label(operation)
        _label(tool)
        _integer(cost)
        encoded = _json(payload)
        digest = hashlib.sha256(encoded.encode()).hexdigest()
        with self._write():
            cap, maximum, threshold, _ = self._policy()
            prior = self.db.execute("""SELECT tool,digest,cost,state,output FROM rt_calls
                WHERE task=? AND operation=?""", (self.name, operation)).fetchone()
            if prior:
                if prior[:3] != (tool, digest, cost):
                    raise Stopped("Operation changed")
                if prior[3] != "completed":
                    raise Stopped("Operation already dispatched, no automatic retry")
                return json.loads(prior[4])
            count, committed, pending = self.db.execute("""SELECT count(*),
                coalesce(sum(CASE WHEN state='void' THEN 0 ELSE cost END),0),
                count(*) FILTER (WHERE state='held') FROM rt_calls WHERE task=?""",
                (self.name,)).fetchone()
            if pending:
                raise Stopped("Reconcile the outstanding operation first")
            if count >= maximum:
                raise Stopped("Call limit reached")
            if cost > cap - committed:
                raise Stopped("Budget exceeded")
            if count >= threshold and approved is not True:
                raise Stopped("Operator approval required")
            self.db.execute("""INSERT INTO rt_calls VALUES(?,?,?,?,?,?,'held',?,NULL,NULL)""",
                (self.name, operation, tool, digest, cost,
                 "approved" if count >= threshold else "automatic", int(time.time())))
        start = time.monotonic_ns()
        # A timeout or crash may follow a real charge. Keep the full quote held.
        result = _json(run(json.loads(encoded)))
        elapsed = (time.monotonic_ns() - start) // 1_000_000
        with self._write():
            if not self.db.execute("""UPDATE rt_calls SET state='completed',output=?,
                    elapsed_ms=? WHERE task=? AND operation=? AND state='held'""",
                    (result, elapsed, self.name, operation)).rowcount:
                raise Stopped("Reservation changed during execution")
        return json.loads(result)

    def reconcile(self, operation, *, charged):
        """Offline operator action only, after confirming the bill and stopping workers."""
        if type(charged) is not bool:
            raise ValueError("Confirm whether the operation was charged")
        with self._write():
            if not self.db.execute("""UPDATE rt_calls SET state=?
                    WHERE task=? AND operation=? AND state='held'""",
                    ("charged" if charged else "void", self.name, operation)).rowcount:
                raise Stopped("No outstanding reservation")

    def report(self):
        cap, maximum, threshold, unit = self._policy()
        names = "operation tool digest cost decision state started elapsed_ms".split()
        calls = [dict(zip(names, row)) for row in self.db.execute(
            "SELECT " + ",".join(names) + " FROM rt_calls WHERE task=? ORDER BY rowid",
            (self.name,))]
        spent = sum(c["cost"] for c in calls if c["state"] in ("completed", "charged"))
        held = sum(c["cost"] for c in calls if c["state"] == "held")
        return dict(task=self.name, unit=unit, cap=cap, max_calls=maximum,
                    review_after=threshold, spent=spent, held=held,
                    available=cap-spent-held, calls=calls)
