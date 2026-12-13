"""Check recorded deltas and receipts without access to the original nodes."""
import json
import re
import sys
from pathlib import Path
from coder import verify


def require(ok, label):
    if not ok:
        raise ValueError(label)


def audit(d):
    require(d["before"] == d["restored"], "Cancellation changed balances")
    cancel = d["cancellation"]
    require((cancel["invoice"], cancel["payer"], cancel["released"]) ==
            ("Cancelled", "Failed", 1000), "Cancellation incomplete")
    expected = {}
    require(len(d["attempts"]) == 3, "Missing attempt")
    for i, a in enumerate(d["attempts"]):
        report = verify(a["expression"])
        require(all(a[k] == v for k, v in report.items())
                and bool(report["failed"]) == (i < 2), "Wrong verification")
        expected[a["model"]] = 2
        expected[a["tests"]] = 3
    require(d["attempts"][0]["tests"] == d["attempts"][1]["tests"] and
            d["attempts"][0]["expression"] == d["attempts"][1]["expression"],
            "Expected one reused report")
    require(len(expected) == len(d["receipts"]) == 5 and cancel["hash"] not in expected,
            "Missing or duplicate operation")
    for r in d["receipts"]:
        require(re.fullmatch("0x[0-9a-f]{64}", r["hash"]) and
                expected.pop(r["hash"], None) == r["provider"] and
                (r["invoice"], r["payer"], r["fee"], r["amount"]) ==
                ("Paid", "Success", 0, 1000), "Invalid payment")
    require(len({c["outpoint"]["tx_hash"] for c in d["before"]}) == 2 and
            len({c["genesis"] for c in d["before"]}) == 1, "Funding mismatch")
    for stage, n in [("paused", 3), ("after", 5)]:
        require(len(d[stage]) == len(d["before"]) == 2, "Missing channel")
        for provider, c in enumerate(d["before"], 2):
            paid = sum(r["amount"] for r in d["receipts"][:n] if r["provider"] == provider)
            require(c["provider"] == provider and c["payer"] >= paid and
                    d[stage][provider-2] == dict(c, payer=c["payer"]-paid,
                                                receiver=c["receiver"]+paid),
                    "Channel movement differs from receipts")
    return "Five matching receipts, 5,000 shannons transferred, one cancelled hold."


if __name__ == "__main__":
    print(audit(json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else
                                "evidence/settlement.json").read_text())))
