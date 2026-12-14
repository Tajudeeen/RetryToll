"""Recompute the checkout results and reconcile private lab captures offline."""
import hashlib
import json
from pathlib import Path
import re

from api.service import OFFSETS
from coder import verify


def require(ok):
    if not ok:
        raise ValueError("Inconsistent Fiber evidence")


def is_hash(value):
    return isinstance(value,str) and re.fullmatch("0x[0-9a-f]{64}",value)


def check_balance(start,end,amount):
    require(start["provider"]==3 and all(is_hash(v) for v in (
        start["genesis"],start["channel"],start["block"],start["outpoint"]["tx_hash"])))
    require(all(type(start[k]) is int and start[k]>=0 for k in ("height","capacity","payer","receiver")))
    require(start["capacity"]>=start["payer"]+start["receiver"] and start["payer"]>=amount)
    require(end==dict(start,payer=start["payer"]-amount,receiver=start["receiver"]+amount))


def check_calls(report, count, paid, recovery=False):
    require(re.fullmatch("[a-f0-9]{32}",report["task"]))
    require(report["max_calls"]==3 and report["review_after"]==2 and report["cap"]==3000)
    require(report["spent"]==paid and report["available"]==3000-paid and report["held"]==0)
    require(report["unit"]=="dev shannons" and len(report["calls"])==count)
    clock = 0
    for i,(mode,call) in enumerate(zip(OFFSETS,report["calls"])):
        require(call["operation"]==mode and call["tool"]=="checkout-v1" and call["cost"]==1000)
        require(call["digest"]==hashlib.sha256(json.dumps(mode).encode()).hexdigest())
        require(type(call["started"]) is int and clock <= call["started"])
        clock = call["started"]
        require(call["decision"]==("automatic" if i<2 else "approved"))
        if recovery and i==0:
            require(call["state"]=="void" and "payment" not in call)
            continue
        require(call["state"]=="completed" and is_hash(call["payment"]))
        if not recovery:
            require(type(call["elapsed_ms"]) is int and call["elapsed_ms"]>=0)
        result=verify(f"(n*(100-p)+{OFFSETS[mode]})//100")
        require(call["total"]==1111 and call["failed"]==result["failed"])


def audit(d):
    try:
        verify_trial(d)
    except (KeyError,IndexError,TypeError) as exc:
        raise ValueError("Malformed Fiber capture") from exc
    return "Three verifier payments matched. Approval at 2,000, completion at 3,000 dev shannons."


def verify_trial(d):
    require(d["agent_approval_status"]==403)
    require(d["review"]["mode"]==d["completion"]["mode"]=="nearest")
    require(d["review"]["error"]=="Operator approval required")
    pending,final=d["review"]["report"],d["completion"]["report"]
    for snapshot,report,count in [("paused",pending,2),("after",final,3)]:
        check_balance(d["before"],d[snapshot],count*1000)
        check_calls(report,count,count*1000)
    calls=final["calls"]
    require(pending["task"]==final["task"] and pending["calls"]==calls[:2])
    require(len(pending["reviews"])==1)
    review=pending["reviews"][0]
    require(review["status"]=="pending" and final["reviews"]==[dict(review,status="approved")])
    require(type(review["requested"]) is int and calls[1]["started"]<=review["requested"]<=calls[2]["started"])
    require(all(review[k]==calls[2][k] for k in ("operation","tool","digest","cost")))
    require(len(d["receipts"])==len({r["hash"] for r in d["receipts"]})==3)
    for call,r in zip(calls,d["receipts"]):
        require(r==dict(mode=call["operation"],hash=call["payment"],amount=1000,fee=0,
                        invoice="Paid",payer="Success",failed=call["failed"]))
    require(d["completion"]["result"]==dict(payment=calls[2]["payment"],valid=True,failed=0,total=1111))


def audit_recovery(d):
    check_balance(d["before"],d["after"],1000)
    check_calls(d["report"],2,1000,recovery=True)
    require(d["report"]["reviews"]==[])
    cancelled,paid=d["payments"]
    require(is_hash(cancelled[1]) and cancelled[1]!=paid[1])
    require(cancelled==["down",cancelled[1],"cancelled"])
    require(paid==["up",d["report"]["calls"][1]["payment"],"paid"])
    return "Cancelled operation released. Recovered delivery charged once. Zero remaining holds."


if __name__=="__main__":
    print(audit(json.loads(Path("evidence/agent-fiber.json").read_text())))
    print(audit(json.loads(Path("evidence/http-agent-fiber.json").read_text())))
    print(audit_recovery(json.loads(Path("evidence/agent-recovery.json").read_text())))
