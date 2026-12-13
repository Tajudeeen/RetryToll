"""Replay a fixed sequence of proposals. No RPC, model calls or new payments."""
import ast
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from agent import patch as make_patch, repair
from coder import verify
from workspace import Replay, recording

EVIDENCE = Path(__file__).parent / "evidence"


def automatic(attempts, cache, cap=6000):
    paid, seen = 0, {}
    for attempt in attempts:
        if paid + 2000 > cap:
            return "budget", paid
        paid += 1000
        expr = attempt["expression"]
        key = ast.dump(ast.parse(expr, mode="eval"))
        if not cache or key not in seen:
            seen[key] = verify(expr)
            paid += 1000
        if not seen[key]["failed"]:
            return "passed", paid
    return "failed", paid


def check_log(rows, lines):
    hashes = [row[1] for row in rows]
    expected = [f"{node} {h} {amount} {state.title()} / Success"
                for node, h, amount, state in rows]
    if (expected != lines or len(set(hashes)) != len(hashes)
            or any(not re.fullmatch(r"0x[0-9a-f]{64}", h) for h in hashes)):
        raise ValueError("Payment records disagree or contain invalid hashes")


@patch("workspace.time.sleep")
@patch("builtins.print")
def compare(*_):
    results = {"automatic": automatic(recording, False),
               "automatic with cache": automatic(recording, True)}
    with TemporaryDirectory() as directory:
        job = Replay(Path(directory) / "comparison.sqlite", 6000)
        try:
            for name, answer in [("paused", "n"), ("repaired", "y")]:
                report = repair(job, ask=lambda _: answer)
                if report != json.loads((EVIDENCE / f"{name}.json").read_text()):
                    raise ValueError(f"Replay differs from {name} evidence")
                results[name] = report["status"], report["paid"]
            rows = job.db.execute("""SELECT provider,hash,amount,state
                FROM payments JOIN ops USING(key) ORDER BY ops.rowid""").fetchall()
            check_log(rows, (EVIDENCE / "payments.log").read_text().splitlines())
            if make_patch(report["attempts"][-1]["expression"]) != (
                    EVIDENCE / "repair.patch").read_text():
                raise ValueError("Patch differs from replay")
        finally:
            job.db.close()
    return results


if __name__ == "__main__":
    for policy, (status, paid) in compare().items():
        print(f"{policy:24} {status:8} {paid} shannons")
