"""One private fixed-suite Fiber verification run per local project request."""
import argparse
import json
import os
from pathlib import Path
import uuid

from api.fiber_audit import audit, check_balance, check_calls, require

ROOT = Path(".jobs/project-fiber")


def validate(request):
    if (not isinstance(request, dict) or set(request) != {"format","project","task","operation","cap"}
            or request["format"] != "retrytoll-fiber-1" or type(request["cap"]) is not int
            or request["cap"] != 3000):
        raise ValueError("Expected a fixed 3,000 dev shannon checkout request")
    for field in ("project","task","operation"):
        value = request[field]
        if not isinstance(value,str) or str(uuid.UUID(value)) != value:
            raise ValueError("Invalid request identifier")


def receipt(request, capture):
    validate(request)
    stopped = capture.get("stopped") is True
    if stopped:
        report = capture["review"]["report"]
        require(capture["agent_approval_status"] == 403)
        check_calls(report,2,2000)
        check_balance(capture["before"],capture["paused"],2000)
        require(capture["after"] == capture["paused"])
        require(len(capture["receipts"]) == 2)
        for call, entry in zip(report["calls"],capture["receipts"]):
            require(entry == dict(mode=call["operation"],hash=call["payment"],amount=1000,
                                  fee=0,invoice="Paid",payer="Success",failed=call["failed"]))
    else:
        audit(capture)
    payments = capture["receipts"]
    require(len({p["hash"] for p in payments}) == len(payments))
    return dict(request=request, payments=payments, funding=capture["before"]["outpoint"],
                channel=capture["before"]["channel"], state="stopped" if stopped else "passed")


def run(request, root, exercise):
    validate(request)
    folder = root/request["operation"]
    # Claim the operation before any payment. Never reopen a failed job automatically.
    folder.mkdir(mode=0o700,parents=True,exist_ok=False)
    (folder/"request.json").write_text(json.dumps(request))
    capture = exercise(folder, scripted=False, record_stop=True)
    (folder/"capture.json").write_text(json.dumps(capture,indent=2))
    result = receipt(request,capture)
    path = folder/"fiber-receipt.json"
    path.write_text(json.dumps(result,indent=2))
    return path


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request",type=Path)
    parser.add_argument("--devnet",action="store_true",help="Spend private development funds")
    options = parser.parse_args()
    request = json.loads(options.request.read_text())
    validate(request)
    if options.devnet:
        from api.fiber_trial import exercise
        print("Fixed checkout suite only. First two reports cost 2,000 dev shannons.")
        print("Import this file into Projects:",run(request,ROOT,exercise))
    else:
        print("Offline preview. Cap 3,000 dev shannons. Operator review after two reports.")
