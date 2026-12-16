"""Private, single-operator service for metered JSON validation. No wallet RPC."""
import hashlib
import hmac
from http import HTTPStatus
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3

from sdk.retrytoll import Task, Stopped


def connect(path):
    conn = sqlite3.connect(path, timeout=5, isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn


def read_json(env):
    if env.get("CONTENT_TYPE", "").split(";")[0].strip() != "application/json":
        raise ValueError()
    size = int(env.get("CONTENT_LENGTH") or "0")
    if not 0 < size <= 32768:
        raise ValueError()
    data = json.loads(env["wsgi.input"].read(size).decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError()
    return data


def validate_policy(policy):
    kind = "cases" if "cases" in policy else "fields"
    if set(policy) != {"cap", "price", "max_calls", "review_after", kind}:
        raise ValueError()
    for field, maximum in (("cap", 1000000), ("price", 1000000),
                           ("max_calls", 100), ("review_after", 100)):
        value = policy[field]
        if type(value) is not int or not 1 <= value <= maximum:
            raise ValueError()
    if kind == "cases":
        cases = policy["cases"]
        if not isinstance(cases, list) or not 1 <= len(cases) <= 200:
            raise ValueError()
        for row in cases:
            if (not isinstance(row, list) or len(row) != 3
                    or any(type(i) is not int for i in row)):
                raise ValueError()
            n, p, expected = row
            if not (0 <= expected <= n <= 10**9 and 0 <= p <= 100):
                raise ValueError()
            # No supported rounding rule can produce a price outside this interval.
            raw = n * (100 - p)
            if not raw // 100 <= expected <= (raw + 99) // 100:
                raise ValueError("Expected price outside the possible rounding range")
        if len({tuple(row[:2]) for row in cases}) != len(cases):
            raise ValueError()
        return
    fields = policy["fields"]
    if not isinstance(fields, list) or not 1 <= len(fields) <= 40:
        raise ValueError()
    if not all(isinstance(f, str) and 1 <= len(f.strip()) <= 100 for f in fields):
        raise ValueError()
    if len(set(fields)) != len(fields):
        raise ValueError()


def validate(text, fields):
    def reject(_):
        raise ValueError()
    try:
        obj = json.loads(text, parse_constant=reject)
    except (ValueError, RecursionError):
        return {"valid": False, "reason": "invalid_json"}
    if not isinstance(obj, dict):
        return {"valid": False, "reason": "expected_object"}
    missing = [k for k in fields if obj.get(k) is None or
               (isinstance(obj[k], str) and not obj[k].strip())]
    return {"valid": not missing, "missing": missing}


OFFSETS = {"down": 0, "up": 99, "nearest": 50}


def checkout(mode, cases):
    """Run a bounded integer formula. No source evaluation or arbitrary execution."""
    offset = OFFSETS[mode]
    failed = sum((n * (100-p) + offset) // 100 != expected
                 for n, p, expected in cases)
    return dict(valid=failed == 0, failed=failed, total=len(cases))


def preview(data):
    """Replay a bounded JSON example without touching private tasks or the disk ledger."""
    if set(data) != {"policy", "responses", "approved_through"}:
        raise ValueError()
    policy, rows, through = data["policy"], data["responses"], data["approved_through"]
    if (not isinstance(policy, dict) or "fields" not in policy
            or not isinstance(rows, list) or not 1 <= len(rows) <= 100
            or not all(isinstance(row, str) for row in rows)
            or type(through) is not int or not 0 <= through <= len(rows)):
        raise ValueError()
    validate_policy(policy)
    calls = []
    status = "No more responses"
    with Task(":memory:", "preview", cap=policy["cap"], max_calls=policy["max_calls"],
              review_after=policy["review_after"], unit="simulated credits") as job:
        for i, raw in enumerate(rows):
            approved = policy["review_after"] <= i < through
            try:
                result = job.call(str(i), "json-fields-v1", raw, policy["price"],
                                  lambda value: validate(value, policy["fields"]), approved=approved)
            except Stopped as exc:
                status = {"Budget exceeded": "Budget reached", "Call limit reached": "Check limit reached",
                          "Operator approval required": "Awaiting approval"}[str(exc)]
                break
            missing = len(result.get("missing", []))
            label = "Valid" if result["valid"] else (
                f"{missing} missing or empty field(s)" if missing else
                "Invalid JSON" if result["reason"] == "invalid_json" else "Expected a JSON object")
            calls.append(dict(result=label, cost=policy["price"], approved=approved))
            if result["valid"]:
                status = "Passed"
                break
        report = job.report()
        return dict(status=status, spent=report["spent"], calls=calls, unit=report["unit"])


class Service:
    unit = "simulated credits"

    def check_mode(self, task, mode, policy):
        return checkout(mode, policy["cases"])

    def __init__(self, path, token):
        if not re.fullmatch(r"[A-Za-z0-9_-]{43,128}", token):
            raise RuntimeError("Configure a strong RETRYTOLL_OPERATOR_TOKEN")
        self.path, self.token = path, token
        with self.connection() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS policies(
                task TEXT PRIMARY KEY, policy TEXT, agent_digest TEXT)""")

            db.execute("""CREATE TABLE IF NOT EXISTS pilot_counts(
                role TEXT, overrun TEXT, intent TEXT, responses INTEGER,
                PRIMARY KEY(role,overrun,intent))""")

    def feedback(self, data):
        # At most 36 counters. Never store request bodies or free text.
        choices = {"role": ("agency","developer","other"), "overrun": ("yes","no","unknown"),
                   "intent": ("current","trial","paid","unsure")}
        if data.keys() != choices.keys() or any(data[k] not in v for k,v in choices.items()):
            raise ValueError()
        with self.connection() as db:
            db.execute("""INSERT INTO pilot_counts VALUES(:role,:overrun,:intent,1)
                          ON CONFLICT(role,overrun,intent) DO UPDATE SET responses=responses+1""", data)
        return 201, {"recorded": True}

    def connection(self):
        from contextlib import closing
        return closing(connect(self.path))

    def route(self, env):
        method, path = env["REQUEST_METHOD"], env["PATH_INFO"]
        if (method, path) == ("GET", "/health"):
            with self.connection() as db:
                db.execute("SELECT task FROM policies LIMIT 1")
            return 200, {"status": "ok", "mode": self.unit.replace(" ", "_")}
        if (method, path) == ("POST", "/v1/preview"):
            return 200, preview(read_json(env))
        if (method, path) == ("POST", "/v1/feedback"):
            return self.feedback(read_json(env))
        auth = env.get("HTTP_AUTHORIZATION", "")
        if not auth.startswith("Bearer ") or not auth[7:].isascii() or not auth[7:]:
            return 401, {"error": "Unauthorized"}
        key = auth[7:]
        operator = hmac.compare_digest(key, self.token)
        if (method, path) == ("GET", "/v1/operator/feedback"):
            if not operator:
                return 403, {"error": "Operator required"}
            with self.connection() as db:
                return 200, {"counts": [dict(row) for row in db.execute(
                    "SELECT * FROM pilot_counts ORDER BY role,overrun,intent")]}
        if (method, path) == ("POST", "/v1/tasks"):
            if not operator:
                return 403, {"error": "Operator required"}
            policy = read_json(env)
            validate_policy(policy)
            task, access = secrets.token_hex(16), secrets.token_urlsafe(32)
            with self.connection() as db:
                db.execute("INSERT INTO policies VALUES(?,?,?)",
                           (task, json.dumps(policy), hashlib.sha256(access.encode()).hexdigest()))
            return 201, dict(task=task, agent_token=access, policy=policy)
        match = re.fullmatch(r"/v1/tasks/([0-9a-f]{32})/(check|approve|reject|report)", path)
        if not match:
            return 404, {"error": "Unknown route"}
        task, action = match.groups()
        if method != ("GET" if action == "report" else "POST"):
            return 405, {"error": "Wrong method"}
        with self.connection() as db:
            row = db.execute("SELECT * FROM policies WHERE task=?", (task,)).fetchone()
        if row is None or not (operator or hmac.compare_digest(
                hashlib.sha256(key.encode()).hexdigest(), row["agent_digest"])):
            return 403, {"error": "Access denied"}
        if action in ("approve","reject") and not operator:
            return 403, {"error": "Operator required"}
        policy = json.loads(row["policy"])
        with Task(self.path, task, cap=policy["cap"], max_calls=policy["max_calls"],
                  review_after=policy["review_after"], unit=self.unit) as job:
            if action == "report":
                return 200, job.report()
            request = read_json(env)
            if action == "reject":
                if set(request) != {"operation","digest"} or not all(
                        isinstance(value,str) for value in request.values()):
                    raise ValueError()
                try:
                    job.reject(request["operation"],request["digest"])
                except Stopped as exc:
                    return 409, dict(error=str(exc), report=job.report())
                return 200, job.report()
            if (set(request) != {"operation", "candidate"}
                    or not isinstance(request["candidate"], str)
                    or not isinstance(request["operation"], str)
                    or not re.fullmatch("[a-zA-Z0-9_.-]{1,80}", request["operation"])):
                raise ValueError()
            operation, candidate = request["operation"], request["candidate"]
            if "cases" in policy:
                candidate = candidate.strip()
                if candidate not in OFFSETS or operation != candidate:
                    raise ValueError()
                tool = "checkout-v1"
                def run(mode):
                    return self.check_mode(task, mode, policy)
            else:
                tool = "json-fields-v1"
                def run(raw):
                    return validate(raw, policy["fields"])
            try:
                outcome = job.call(operation, tool, candidate, policy["price"], run,
                                   approved=action == "approve", require_request=True)
            except Stopped as exc:
                return 409, dict(error=str(exc), report=job.report())
            return 200, dict(result=outcome, report=job.report())

    def __call__(self, env, respond):
        try:
            status, body = self.route(env)
        except (TypeError, ValueError, RecursionError):
            status, body = 400, {"error": "Invalid JSON, request size or policy"}
        except sqlite3.Error:
            status, body = 503, {"error": "Ledger unavailable. Check the report before retrying."}
        raw = json.dumps(body).encode()
        respond(f"{status} {HTTPStatus(status).phrase}", [
            ("Content-Type", "application/json"), ("Cache-Control", "no-store"),
            ("Content-Length", str(len(raw))), ("X-Content-Type-Options", "nosniff")])
        return [raw]


def create_app():
    os.umask(0o077)
    root = os.environ.get("RAILWAY_VOLUME_MOUNT_PATH") or os.environ.get("RETRYTOLL_DATA_DIR")
    if not root or not Path(root).is_dir():
        raise RuntimeError("Mount a persistent data directory before starting the API")
    return Service(Path(root) / "retrytoll.sqlite", os.environ.get("RETRYTOLL_OPERATOR_TOKEN", ""))
