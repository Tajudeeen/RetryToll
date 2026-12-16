"""Disposable, loopback-only private Fibd lab. Never enable in the public API."""
from contextlib import closing
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
from wsgiref.simple_server import make_server

from api.service import OFFSETS, Service
from api.client import request
from coordinator import Coordinator, Cancelled, Blocked
from sdk.retrytoll import ConfirmedCancellation, Stopped, Task
from funding import inspect_channel
from rpc import rpc


class LabService(Service):
    unit = "dev shannons"

    def check_mode(self, task, mode, policy):
        if policy != POLICY or task != self.authorized:
            raise RuntimeError("Not the lab assignment")
        expression = f"(n*(100-p)+{OFFSETS[mode]})//100"
        job = Coordinator(self.path.parent / "fiber.sqlite", 3000)
        with closing(job.db):
            job.db.execute("CREATE TABLE IF NOT EXISTS binding(id INTEGER PRIMARY KEY, task TEXT)")
            job.db.execute("INSERT OR IGNORE INTO binding VALUES(1,?)",(task,))
            if job.db.execute("SELECT task FROM binding WHERE id=1").fetchone() != (task,):
                raise Blocked("Wrong payment ledger")
            try:
                payment, result = job.verification(mode, expression)
            except Cancelled as exc:
                raise ConfirmedCancellation() from exc
            except Exception as exc:
                raise Stopped("Unconfirmed payment. Stop the worker and run the lab recovery command.") from exc
        return dict(valid=result["failed"] == 0, failed=result["failed"],
                    total=result["total"], payment=payment)


# Run the lab's fixed 1,111-case suite, never user-supplied code or prices.
POLICY = dict(cap=3000, price=1000, max_calls=3, review_after=2,
              cases=[[109,10,98],[105,10,95]])  # Two control rows for the fixed suite.


def recover_trial(folder):
    """Offline only. Reconcile a single stopped lab job using its original payment."""
    import sqlite3
    agent = folder/"agent.sqlite"
    fiber = folder/"fiber.sqlite"
    if not agent.is_file() or not fiber.is_file():
        raise Blocked("Need both original ledger files")
    with closing(sqlite3.connect(agent)) as db:
        [(task, raw)] = db.execute("SELECT task,policy FROM policies").fetchall()
        if json.loads(raw) != POLICY:
            raise Blocked("Unexpected lab policy")
    with Task(agent,task,cap=3000,max_calls=3,review_after=2,unit=LabService.unit) as gate:
        held = [c for c in gate.report()["calls"] if c["state"]=="held"]
        if not held:
            return gate.report()
        [call] = held
        mode = call["operation"]
        if mode not in OFFSETS or call["tool"]!="checkout-v1" or call["cost"]!=1000:
            raise Blocked("Unexpected reservation")
        job = Coordinator(fiber,3000)
        with closing(job.db):
            if job.db.execute("SELECT task FROM binding WHERE id=1").fetchone() != (task,):
                raise Blocked("Wrong payment ledger")
            row = job.db.execute("""SELECT provider,amount,hash,output,state FROM payments
                        JOIN ops USING(key) WHERE key=?""",(mode,)).fetchone()
            if not row or row[:2] != (3,1000):
                raise Blocked("No matching payment. Inspect the original ledgers.")
            if row[3] is None and row[4]=="unknown":
                from recover_hold import recover
                recover(job.db,row[2])
            try:
                h,result = job.reconcile(mode)
            except Cancelled:
                gate.reconcile(mode,charged=False)
            else:
                gate.reconcile(mode,charged=True,output=dict(valid=result["failed"]==0,
                    failed=result["failed"],total=result["total"],payment=h))
        return gate.report()


def exercise(folder, scripted=False, record_stop=False):
    operator = secrets.token_hex(32)
    app = LabService(folder / "agent.sqlite", operator)
    with make_server("127.0.0.1", 0, app) as server:
        url = f"http://127.0.0.1:{server.server_port}"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        status, data = request(url, operator, "/v1/tasks", POLICY)
        if status != 201:
            raise RuntimeError("Task creation failed")
        app.authorized = data["task"]
        path = "/v1/tasks/"+app.authorized+"/"
        env = {k: os.environ[k] for k in ("PATH", "PYTHONPATH") if k in os.environ}
        env.update(RETRYTOLL_TASK=app.authorized, RETRYTOLL_AGENT_TOKEN=data["agent_token"],
                   RETRYTOLL_URL=url, HOME=str(folder/"agent-home"))

        def run():
            return json.loads(subprocess.check_output([sys.executable, "-m", "api.runner"],
                                                      env=env, timeout=120))

        before = inspect_channel(3,3000)
        first = run()
        paused = inspect_channel(3,1000)
        if (first.get("error") != "Operator approval required" or first["mode"] != "nearest"
                or first["report"]["spent"] != 2000 or before["payer"]-paused["payer"] != 2000):
            raise RuntimeError("Pause failed")
        proposal = dict(operation="nearest",candidate="nearest")
        if request(url,data["agent_token"],path+"approve",proposal)[0]!=403:
            raise RuntimeError("Agent permissions failed")
        stopped = False
        if not scripted:
            from api.reviewer import decide
            if not decide(url,operator,app.authorized):
                if not record_stop:
                    server.shutdown()
                    return None
                stopped = True
                final = None
                after = inspect_channel(3,0)
        if not stopped:
            status, reviewed = request(url,operator,path+"approve",proposal) if scripted else request(
                url,data["agent_token"],path+"check",proposal)
            if status != 200 or not reviewed["result"]["valid"]:
                raise RuntimeError("Review failed")
            final = run()
            after = inspect_channel(3,0)
            if final["result"] != reviewed["result"] or final["report"] != reviewed["report"]:
                raise RuntimeError("Restart changed the ledger")
        server.shutdown()
    receipts = []
    job = Coordinator(folder/"fiber.sqlite",3000)
    with closing(job.db):
        for mode,h,raw in job.db.execute("SELECT key,hash,output FROM payments ORDER BY rowid"):
            invoice = rpc(3,"get_invoice",payment_hash=h)
            payer = rpc(1,"get_payment",payment_hash=h)
            receipts.append(dict(mode=mode,hash=h,invoice=invoice["status"],payer=payer["status"],
                                 amount=int(invoice["invoice"]["amount"],16),fee=int(payer["fee"],16),
                                 failed=json.loads(raw)["failed"]))
    return dict(before=before,paused=paused,after=after,receipts=receipts,stopped=stopped,
                review=first,completion=final,agent_approval_status=403)


if __name__ == "__main__":
    from api.fiber_audit import audit
    os.umask(0o077)
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--scripted", action="store_true")
    parser.add_argument("--recover", action="store_true")
    parser.add_argument("--folder",type=Path,default=Path(".jobs")/"fiber-trial")
    options=parser.parse_args()
    folder = options.folder
    if options.recover:
        print(json.dumps(recover_trial(folder),indent=2))
        sys.exit(0)
    folder.mkdir(parents=True, exist_ok=False)
    data = exercise(folder,options.scripted)
    if data is None:
        print("No approval recorded. No third purchase.")
        sys.exit(0)
    (folder/"capture.json").write_text(json.dumps(data,indent=2)+"\n")
    print(audit(data))
