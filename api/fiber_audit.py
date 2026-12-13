"""Check a captured LangGraph run independently of the local RPC processes."""
import json
from pathlib import Path
import re
from coder import verify
from api.service import OFFSETS


def audit(d):
    def require(check):
        if not check:
            raise ValueError("Inconsistent Fiber trial")
    start = d["before"]
    require(start["provider"] == 3 and d["agent_approval_status"] == 403)
    require(all(re.fullmatch("0x[0-9a-f]{64}", value) for value in
                [start["channel"], start["genesis"], start["block"], start["outpoint"]["tx_hash"]]))
    require(start["payer"]>=3000 and start["receiver"]>=0 and
            start["capacity"]>=start["payer"]+start["receiver"])
    require(d["review"]["report"]["calls"]==d["completion"]["report"]["calls"][:2])
    require(d["review"]["mode"]==d["completion"]["mode"]=="nearest")
    require(d["review"]["error"] == "Operator approval required")
    require(d["completion"]["result"]["valid"] is True)
    require(d["review"]["report"]["task"] == d["completion"]["report"]["task"])
    for k,label,count in [("paused","review",2),("after","completion",3)]:
        paid = 1000*count
        require(d[k] == dict(start,payer=start["payer"]-paid,receiver=start["receiver"]+paid))
        r = d[label]["report"]
        require(r["spent"]==paid and r["cap"]==3000 and r["held"]==0 and
                r["unit"]=="dev shannons" and r["available"]==3000-paid)
        require([c["operation"] for c in r["calls"]]==list(OFFSETS)[:count])
        require([c["decision"] for c in r["calls"]]==["automatic","automatic","approved"][:count])
        require(all(c["cost"]==1000 and c["state"]=="completed" for c in r["calls"]))
    require(len(d["receipts"])==len({r["hash"] for r in d["receipts"]})==3)
    for (mode,offset),r in zip(OFFSETS.items(),d["receipts"]):
        expected = verify(f"(n*(100-p)+{offset})//100")
        require(re.fullmatch("0x[0-9a-f]{64}",r["hash"]))
        require(r==dict(mode=mode,hash=r["hash"],amount=1000,fee=0,invoice="Paid",
                        payer="Success",failed=expected["failed"]))
    require(d["completion"]["result"]==dict(payment=r["hash"],valid=True,failed=0,total=1111))
    return "Three verifier payments matched. Approval at 2,000, completion at 3,000 dev shannons."


if __name__ == "__main__":
    print(audit(json.loads(Path("evidence/agent-fiber.json").read_text())))
