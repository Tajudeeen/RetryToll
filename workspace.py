"""Loopback-only operator console. One active job per lab."""

import argparse, json, sqlite3, threading, time, uuid
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from agent import repair, patch
from coordinator import Coordinator
from ledger import Ledger

ROOT = Path(__file__).resolve().parent
LOCK = threading.Lock()
ACTIVE = set()
recording = json.loads((ROOT / "evidence/repaired.json").read_text())["attempts"]


class Replay(Ledger):
    def __init__(self, path, cap):
        super().__init__(path, cap)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS payments(key TEXT PRIMARY KEY,provider INTEGER,hash TEXT,output TEXT)"
        )

    def verification(self, key, expression):
        from coder import verify
        return self.purchase_once(key, 3, lambda: verify(expression))

    def purchase_once(self, key, provider, work):
        row = self.db.execute(
            "SELECT hash,output FROM payments WHERE key=?", (key,)
        ).fetchone()
        if row:
            return row[0], json.loads(row[1])
        time.sleep(0.45)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if not self.reserve(key, 1000):
                raise ValueError("cap")
            item = recording[
                sum(
                    1
                    for _ in self.db.execute("SELECT 1 FROM payments WHERE provider=2")
                )
                - (provider == 3)
            ]
            result = (
                {"raw": item["raw"], "expression": item["expression"]}
                if provider == 2
                else work()
            )
            h = item["model" if provider == 2 else "tests"]
            self.db.execute(
                "INSERT INTO payments VALUES(?,?,?,?)",
                (key, provider, h, json.dumps(result)),
            )
            self.resolve(key, "paid")
            self.db.commit()
            return h, result
        except Exception:
            self.db.rollback()
            raise


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(path)


def state(path):
    d = json.loads(path.read_text())
    with sqlite3.connect(path.with_suffix(".sqlite")) as db:
        db.row_factory = sqlite3.Row
        d["receipts"] = [
            dict(r)
            for r in db.execute(
                "SELECT provider,hash,amount,state FROM payments JOIN ops USING(key) ORDER BY ops.rowid"
            )
        ]
    d["paid"] = sum(r["amount"] for r in d["receipts"] if r["state"] == "paid")
    d["held"] = sum(
        r["amount"] for r in d["receipts"] if r["state"] in ("pending", "unknown")
    )
    if d["status"] == "running" and d["id"] not in ACTIVE:
        d["status"] = "interrupted"
    if d["status"] in ("interrupted","blocked") and any(
            r["state"]=="cancelled" for r in d["receipts"]):
        d["status"]="cancelled"
    if d["status"] == "passed":
        d["patch"] = patch(d["attempts"][-1]["expression"])
    return d


def worker(path, d, approve):
    try:
        job = engine(path.with_suffix(".sqlite"), d["cap"])

        def progress(history):
            d["attempts"] = history
            save(path, d)

        d.update(repair(job, ask=lambda _: "y" if approve else "n", progress=progress))
    except Exception as exc:
        print("Assignment stopped:", type(exc).__name__, flush=True)
        d["status"] = "blocked"
    finally:
        with LOCK:
            save(path, d)
            ACTIVE.clear()


def start(params):
    with LOCK:
        if ACTIVE:
            raise ValueError("An assignment is running.")
        if params.get("action") == "new":
            cap = params.get("cap")
            if type(cap) != int or not 2000 <= cap <= 6000:
                raise ValueError("Choose 2,000 to 6,000 shannons.")
            d = dict(
                id=uuid.uuid4().hex[:12],
                cap=cap,
                created=time.time(),
                attempts=[],
                mode=mode,
            )
            path = folder / (d["id"] + ".json")
            engine(path.with_suffix(".sqlite"), cap).db.close()
            approve = False
        else:
            path = next(
                (p for p in folder.glob("*.json") if p.stem == params.get("id")), None
            )
            if not path:
                raise ValueError("Unknown assignment.")
            d = json.loads(path.read_text())
            approve = params.get("action") == "approve"
            if approve and d["status"] != "paused":
                raise ValueError("No pending approval.")
            if not approve and (
                params.get("action") != "recover"
                or d["status"] not in ["blocked", "running"]
            ):
                raise ValueError("Cannot recover.")
        d["status"] = "running"
        save(path, d)
        ACTIVE.add(d["id"])
        threading.Thread(target=worker, args=(path, d, approve), daemon=True).start()
        return dict(id=d["id"])


class Console(BaseHTTPRequestHandler):
    def reply(self, data, status=200, mime=None):
        html = isinstance(data, bytes)
        body = data if html else json.dumps(data).encode()
        self.send_response(status)
        self.send_header(
            "Content-Type",
            (mime or ("text/html" if html else "application/json")) + "; charset=utf-8",
        )
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != host:
            return self.send_error(403)
        if self.path == "/":
            page = (ROOT / "web/landing.html").read_text()
            if mode == "devnet":
                page = page.replace("The workspace replays a recorded repair.",
                                    "Example only · Workspace runs local devnet payments")
            return self.reply(page.encode())
        if self.path in ("/workspace/", "/workspace"):
            return self.reply((ROOT / "web/console.html").read_bytes())
        if self.path in ("/projects/", "/projects"):
            from pages import projects
            return self.reply(projects().encode())
        if self.path in ("/trial/", "/trial"):
            from pages import trial
            return self.reply(trial().encode())
        if self.path in ("/tasks/", "/tasks"):
            from pages import lab
            return self.reply(lab().encode())
        if self.path in ("/payments/", "/payments"):
            from pages import payments
            return self.reply(payments().encode())
        if self.path == "/retrytoll.svg":
            return self.reply((ROOT / "web/retrytoll.svg").read_bytes(), mime="image/svg+xml")
        if self.path == "/settlement.json":
            return self.reply((ROOT / "evidence/settlement.json").read_bytes(), mime="application/json")
        if self.path != "/jobs":
            return self.send_error(404)
        with LOCK:
            jobs = sorted(
                (state(p) for p in folder.glob("*.json")), key=lambda d: -d["created"]
            )
        self.reply(dict(mode=mode, jobs=jobs))

    def do_POST(self):
        if (
            self.path != "/jobs"
            or self.headers.get("Host") != host
            or self.headers.get("Origin") != "http://" + host
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.send_error(403)
        try:
            n = int(self.headers["Content-Length"])
            if not 0 < n < 1024:
                raise ValueError("Invalid request")
            params = json.loads(self.rfile.read(n))
            if not isinstance(params, dict):
                raise ValueError("Expected object")
            self.reply(start(params))
        except (ValueError, TypeError) as e:
            self.reply(dict(error=str(e)), 400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    live = parser.parse_args().live
    mode = "devnet" if live else "replay"
    engine = Coordinator if live else Replay
    folder = ROOT / ".jobs" / mode
    folder.mkdir(parents=True, exist_ok=True)
    host = "127.0.0.1:8765"
    print("Open http://" + host, flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), Console).serve_forever()
