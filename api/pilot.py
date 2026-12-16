"""Loopback-only reviewer harness. All charges use simulated credits."""
import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile

from api import smoke
from api.service import validate_policy


def pilot(cases, cap, review):
    policy = dict(cases=cases, cap=cap, price=100, max_calls=3, review_after=2)
    validate_policy(policy)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        smoke.port = sock.getsockname()[1]
    smoke.base = f"http://127.0.0.1:{smoke.port}"
    smoke.admin = secrets.token_hex(32)
    with tempfile.TemporaryDirectory() as smoke.tmp, smoke.running():
        task = smoke.call("/v1/tasks", smoke.admin, policy, 201)
        env = {k: os.environ[k] for k in ("PATH", "PYTHONPATH", "SYSTEMROOT") if k in os.environ}
        env.update(RETRYTOLL_TASK=task["task"], RETRYTOLL_URL=smoke.base,
                   RETRYTOLL_AGENT_TOKEN=task["agent_token"], HOME=smoke.tmp+"/agent")

        def launch():
            return json.loads(subprocess.check_output([sys.executable, "-m", "api.runner"],
                                                      env=env, timeout=60))
        data = launch()
        if data.get("error") == "Operator approval required":
            from api.reviewer import decide
            if data["mode"] != "nearest":
                raise RuntimeError("Unexpected proposal")
            if review == "ask":
                allowed = decide(smoke.base,smoke.admin,task["task"])
            elif review == "allow":
                smoke.call("/v1/tasks/"+task["task"]+"/approve", smoke.admin,
                           dict(operation="nearest", candidate="nearest"))
                allowed = True
            else:
                allowed = None
            if allowed is False:
                data["report"] = smoke.call("/v1/tasks/"+task["task"]+"/report",smoke.admin)
                data["error"] = "Reviewer rejected this proposal"
            if allowed:
                data = launch()
                if data["report"]["spent"] != 300 or len(data["report"]["calls"]) != 3:
                    raise RuntimeError("Unexpected charge")
        return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", type=Path)
    parser.add_argument("--cap", type=int, default=300)
    parser.add_argument("--review", choices=["ask","allow","stop"], default="ask")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text()) if args.cases else [[109,10,98],[105,10,95]]
    try:
        result = pilot(cases, args.cap, args.review)
    except ValueError as exc:
        parser.error(str(exc) or "Invalid cases or budget")
    raw = json.dumps(result, indent=2)
    if args.out:
        with args.out.open("x") as file:
            file.write(raw+"\n")
    print(raw)
