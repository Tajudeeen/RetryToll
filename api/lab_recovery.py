"""Run two interruption checks against a disposable local devnet only."""
import json
import os
import secrets
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
import sqlite3

from api.fiber_trial import LabService, POLICY, recover_trial
from funding import inspect_channel
from rpc import rpc
from sdk.retrytoll import Task, Stopped


def run(folder):
    folder.mkdir(parents=True,exist_ok=False)
    app = LabService(folder/"agent.sqlite",secrets.token_hex(32))
    app.authorized = task = secrets.token_hex(16)
    with app.connection() as db:
        db.execute("INSERT INTO policies VALUES(?,?,?)",(task,json.dumps(POLICY),"disabled"))
    before = inspect_channel(3,2000)
    def interrupted(node,method,**params):
        if method == "settle_invoice":
            raise TimeoutError("Stop after saving delivery")
        return rpc(node,method,**params)
    with Task(app.path,task,cap=3000,max_calls=3,review_after=2,unit=app.unit) as gate:
        for mode, interruption in [
                ("down",patch("verifier.invoke",side_effect=ValueError("invalid report"))),
                ("up",patch("coordinator.rpc",side_effect=interrupted))]:
            with interruption:
                try:
                    gate.call(mode,"checkout-v1",mode,1000,lambda m: app.check_mode(task,m,POLICY))
                except Stopped:
                    pass
                else:
                    raise RuntimeError("Fault was not triggered")
            report = gate.report()
            if mode=="down":
                if report["held"] or report["available"]!=3000 or inspect_channel(3,1000)!=before:
                    raise RuntimeError("Cancellation did not release both reservations")
            elif report["held"]!=1000:
                raise RuntimeError("Uncertain payment not held")
    result = recover_trial(folder)
    after = inspect_channel(3,0)
    if (result["spent"]!=1000 or result["held"] or result["available"]!=2000 or
            after!=dict(before,payer=before["payer"]-1000,receiver=before["receiver"]+1000)
            or result!=recover_trial(folder)):
        raise RuntimeError("Recovery mismatch")
    with closing(sqlite3.connect(folder/"fiber.sqlite")) as db:
        if db.execute("SELECT count(*) FROM settlement_keys").fetchone()[0]:
            raise RuntimeError("Recovery material retained")
        payments = db.execute("SELECT key,hash,state FROM payments JOIN ops USING(key) ORDER BY payments.rowid").fetchall()
    return dict(before=before,after=after,report=result,payments=payments)


if __name__=="__main__":
    os.umask(0o077)
    if os.getenv("RETRYTOLL_VERIFIER"):
        raise RuntimeError("Use the local verifier for this test")
    print(json.dumps(run(Path(".jobs")/"recovery-check"),indent=2))
