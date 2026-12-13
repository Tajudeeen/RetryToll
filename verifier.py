"""Standalone lab verifier. Read one JSON request on stdin and write one report."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from coder import formula
from rpc import rpc

SUITE = "checkout-half-up-v1"
PRICE = 1000


def report(expression):
    candidate = formula(expression)
    failures = []
    count = 0
    for n in (101, 1234, 99, 450, 15, 345, 0, 1, 50, 9999, 1000001):
        for p in range(101):
            whole, fraction = divmod(n * (100 - p), 100)
            expected = whole + int(fraction >= 50)
            actual = candidate(n, p)
            count += 1
            if expected != actual:
                failures.append([n, p, expected, actual])
    return dict(total=count, failed=len(failures), examples=failures[:3])


def serve(request):
    h = request["hash"]
    received = rpc(3, "get_invoice", payment_hash=h)
    if (received["status"] != "Received" or
            int(received["invoice"]["amount"], 16) != PRICE or
            request["suite"] != SUITE):
        raise ValueError("No matching verifier hold")
    return dict(hash=h, suite=SUITE, amount=PRICE, status="Received",
                digest=hashlib.sha256(request["expression"].encode()).hexdigest(),
                result=report(request["expression"]))


def invoke(h, expression):
    request = dict(hash=h, suite=SUITE, expression=expression)
    raw = subprocess.run([sys.executable, str(Path(__file__).resolve())],
                         input=json.dumps(request), text=True,
                         stdout=subprocess.PIPE, timeout=12, check=True)
    response = json.loads(raw.stdout)
    result = response.pop("result")
    if response != dict(hash=h, suite=SUITE, amount=PRICE, status="Received",
                        digest=hashlib.sha256(expression.encode()).hexdigest()):
        raise ValueError("Mismatched verifier response")
    return result


if __name__ == "__main__":
    print(json.dumps(serve(json.load(sys.stdin))))
