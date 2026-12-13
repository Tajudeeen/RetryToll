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
from coordinator import Coordinator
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
            payment, result = job.verification(mode, expression)
        return dict(valid=result["failed"] == 0, failed=result["failed"],
                    total=result["total"], payment=payment)


# Run the lab's fixed 1,111-case suite, never user-supplied code or prices.
POLICY = dict(cap=3000, price=1000, max_calls=3, review_after=2,
              cases=[[109,10,98],[105,10,95]])  # Two control rows for the fixed suite.


def exercise(folder):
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
        status, reviewed = request(url,operator,path+"approve",proposal)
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
    return dict(before=before,paused=paused,after=after,receipts=receipts,
                review=first,completion=final,agent_approval_status=403)


if __name__ == "__main__":
    from api.fiber_audit import audit
    os.umask(0o077)
    folder = Path(".jobs")/"fiber-trial"
    folder.mkdir(parents=True, exist_ok=False)
    data = exercise(folder)
    (folder/"capture.json").write_text(json.dumps(data,indent=2)+"\n")
    print(audit(data))
