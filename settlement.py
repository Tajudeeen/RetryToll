"""Isolated devnet exercise. Replay Qwen outputs, settle fresh Fiber invoices."""
import json
import os
import tempfile
from pathlib import Path

from agent import repair
from coordinator import Coordinator
from funding import inspect_channel
from recover_hold import recover
from rpc import rpc

def cancelled(folder):
    path = folder + "/interrupted.sqlite"
    pid = os.fork()
    if pid == 0:
        Coordinator(path, 1000).purchase_once("interrupted", 3, lambda: os._exit(42))
        os._exit(1)
    if os.waitpid(pid, 0)[1] != 42 << 8:
        raise RuntimeError("Expected interruption after Received")
    job = Coordinator(path, 1000)
    h, = job.db.execute("SELECT hash FROM payments").fetchone()
    if job.reserve("premature", 1000):
        raise ValueError("Reservation leaked")
    result = recover(job.db, h)
    if not job.reserve("released", 1000):
        raise ValueError("Reservation still blocked")
    job.db.close()
    return result


def snapshot():
    return [inspect_channel(i, 0) for i in (2, 3)]


def exercise(folder, live_model=False):
    trace = json.loads(Path("evidence/repaired.json").read_text())
    proposals = iter(x["raw"] for x in trace["attempts"])
    from coder import propose
    generate = propose if live_model else lambda _: next(proposals)
    before = snapshot()
    reversal = cancelled(folder)
    restored = snapshot()
    if before != restored:
        raise ValueError("Cancellation moved funds")
    job = Coordinator(folder + "/repair.sqlite", 6000)
    paused = repair(job, lambda _: "n", generate)
    middle = snapshot()
    result = repair(job, lambda _: "y", generate)
    after = snapshot()
    if paused["status"] != "paused" or result["status"] != "passed":
        raise ValueError("Unexpected repair path")
    receipts = []
    for i, h, amount in job.db.execute("""SELECT provider,hash,amount
            FROM payments JOIN ops USING(key) WHERE state='paid' ORDER BY ops.rowid"""):
        invoice = rpc(i, "get_invoice", payment_hash=h)
        payment = rpc(1, "get_payment", payment_hash=h)
        if int(invoice["invoice"]["amount"], 16) != amount:
            raise ValueError("Invoice amount mismatch")
        receipts.append(dict(provider=i, hash=h, amount=amount, invoice=invoice["status"],
                             payer=payment["status"], fee=int(payment["fee"], 16)))
    job.db.close()
    return dict(verifier="authenticated HTTP" if os.getenv("RETRYTOLL_VERIFIER") else "subprocess",
                before=before, restored=restored, paused=middle, after=after, cancellation=reversal,
                model="local Qwen" if live_model else "recorded",
                receipts=receipts, attempts=result["attempts"])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        evidence = exercise(tmp, args.model)
        from audit import audit
        print(audit(evidence))
        Path("settlement.json").write_text(json.dumps(evidence, indent=2) + "\n")
