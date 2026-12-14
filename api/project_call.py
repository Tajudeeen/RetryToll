"""Opt-in, single-call OpenRouter adapter for trusted local operators."""
import argparse
from contextlib import closing
from decimal import Decimal, ROUND_CEILING
import http.client
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import uuid


def check(allowance, body):
    if (not isinstance(allowance, dict) or set(allowance) != {
            "format", "project", "task", "operation", "model", "estimate"}
            or allowance["format"] != "retrytoll-call-1"
            or type(allowance["estimate"]) is not int
            or not 1 <= allowance["estimate"] < 10**13
            or not isinstance(allowance["model"], str)
            or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.:-]+", allowance["model"])):
        raise ValueError("Invalid allowance")
    for k in ("project", "task", "operation"):
        val = allowance[k]
        if not isinstance(val, str) or str(uuid.UUID(val)) != val:
            raise ValueError("Invalid identifier")
    if (not isinstance(body, dict) or set(body) != {"messages", "max_tokens"}
            or type(body["max_tokens"]) is not int or not 1 <= body["max_tokens"] <= 4096
            or not isinstance(body["messages"], list) or not 1 <= len(body["messages"]) <= 50):
        raise ValueError("Expected messages and max_tokens")
    for message in body["messages"]:
        if (not isinstance(message, dict) or set(message) != {"role", "content"}
                or message["role"] not in ("system", "user", "assistant")
                or not isinstance(message["content"], str)):
            raise ValueError("Only plain text messages are supported")
    payload = json.dumps(dict(body, model=allowance["model"], stream=False)).encode()
    if len(payload) > 65536:
        raise ValueError("Request too large")
    return payload


def send(payload):
    conn = http.client.HTTPSConnection("openrouter.ai", timeout=90)
    try:
        conn.request("POST", "/api/v1/chat/completions", payload, {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"]})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError("No confirmed response")
        return response.read(4 * 1024 * 1024)
    finally:
        conn.close()


def execute(allowance, body, path, transport=send):
    payload = check(allowance, body)
    operation = allowance["operation"]
    with closing(sqlite3.connect(path, isolation_level=None)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS calls(operation TEXT PRIMARY KEY, receipt TEXT)")
        # Commit before I/O. Losing the response must never unlock an automatic retry.
        try:
            db.execute("INSERT INTO calls(operation) VALUES (?)", (operation,))
        except sqlite3.IntegrityError:
            raise RuntimeError("Already attempted. Check the original charge.") from None
        raw = transport(payload)
        result = json.loads(raw, parse_float=Decimal)
        cost = result["usage"]["cost"]
        if (type(cost) not in (Decimal, int) or not Decimal(cost).is_finite()
                or not 0 <= cost <= 9999999 or not isinstance(result["id"], str)
                or not 1 <= len(result["id"]) <= 160 or result.get("error")
                or not result.get("choices")):
            raise ValueError("No confirmed cost")
        micro = int((Decimal(cost)*1000000).to_integral_value(rounding=ROUND_CEILING))
        receipt = dict(allowance, format="retrytoll-receipt-1", generation=result["id"], cost=micro)
        db.execute("UPDATE calls SET receipt=? WHERE operation=?", (json.dumps(receipt), operation))
        return raw, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("allowance", type=Path)
    parser.add_argument("--send", action="store_true", help="Make one billable request")
    parser.add_argument("--recover", action="store_true", help="Export saved receipt without sending")
    args = parser.parse_args()
    os.umask(0o077)
    directory = Path.home()/".retrytoll"
    directory.mkdir(mode=0o700, exist_ok=True)
    path = directory/"charges.sqlite"
    a = json.loads(args.allowance.read_text())
    if args.recover:
        with closing(sqlite3.connect(path)) as db:
            row = db.execute("SELECT receipt FROM calls WHERE operation=?", (a["operation"],)).fetchone()
        if not row or not row[0]:
            parser.error("No saved receipt. Verify billing directly. Do not retry automatically.")
        print(row[0])
        return
    body = json.loads(sys.stdin.buffer.read(65537))
    check(a, body)
    if not args.send:
        print("Preview only.", a["model"], "Estimated USD", Decimal(a["estimate"])/1000000,
              "Output token limit", body["max_tokens"])
        return
    if not os.environ.get("OPENROUTER_API_KEY"):
        parser.error("Set OPENROUTER_API_KEY locally.")
    try:
        raw, receipt = execute(a, body, path)
    except Exception:
        parser.error("No new confirmed receipt. Use --recover or check billing before reconciling.")
    dest = directory/(a["operation"]+".json")
    dest.write_text(json.dumps(receipt))
    print("Receipt saved to", dest, file=sys.stderr)
    sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
