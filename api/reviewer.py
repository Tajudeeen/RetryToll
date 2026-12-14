"""Trusted reviewer terminal. Keep this process separate from the agent."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
from api.client import request


def decide(url, operator, task, candidate_path=None):
    if not re.fullmatch("[a-f0-9]{32}",task):
        raise ValueError("Expected an existing task ID")
    path = "/v1/tasks/"+task+"/"
    status, report = request(url,operator,path+"report")
    if status != 200:
        raise RuntimeError("Cannot read this task")
    print(f"Task {task} · {report['unit']} · {report['spent']} spent · "
          f"{report['available']} available · {report['held']} reserved")
    for c in report["calls"]:
        result = f" · {c['failed']} of {c['total']} failed" if "failed" in c else ""
        print(f"{c['operation']} · {c['state']} · {c['cost']}{result}")
    pending = [r for r in report["reviews"] if r["status"]=="pending"]
    if not pending:
        print("No review pending.")
        return False
    [proposal] = pending
    operation = proposal["operation"]
    print(f"Requested {operation} · {proposal['tool']} · {proposal['cost']} "
          f"{report['unit']} · {report['available']-proposal['cost']} left if approved")
    print("Request digest",proposal["digest"])
    if proposal["tool"]=="checkout-v1":
        candidate = operation
    else:
        candidate = candidate_path.read_bytes().decode() if candidate_path else None
    if candidate is not None:
        digest = hashlib.sha256(json.dumps(candidate).encode()).hexdigest()
        if digest != proposal["digest"]:
            raise ValueError("Candidate differs from the queued request")
    answer = input("Type approve or reject. Enter leaves the request pending > ").strip()
    if answer == "approve":
        if candidate is None:
            raise ValueError("Review the exact input and supply --candidate FILE")
        body = dict(operation=operation,candidate=candidate)
    elif answer == "reject":
        body = dict(operation=operation,digest=proposal["digest"])
    else:
        print("Left pending.")
        return None
    status, data = request(url,operator,path+answer,body)
    if status != 200:
        raise RuntimeError(data.get("error","Check the ledger before retrying"))
    print("Request approved." if answer=="approve" else "Request rejected.")
    return answer=="approve"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--task",required=True)
    parser.add_argument("--candidate",type=Path)
    args = parser.parse_args()
    decide(os.environ["RETRYTOLL_URL"],os.environ["RETRYTOLL_OPERATOR_TOKEN"],
           args.task,args.candidate)
