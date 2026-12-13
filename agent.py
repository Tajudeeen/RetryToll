"""A three-attempt, local-only coding assignment on the disposable Fiber lab."""

import argparse
import ast
import difflib
import hashlib
import json
from pathlib import Path

from coder import BASE, guided_prompt, prompt, propose, verify
from coordinator import Coordinator


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def repair(job, ask=input, generate=propose, progress=None):
    db = job.db
    db.execute("CREATE TABLE IF NOT EXISTS approvals (id TEXT PRIMARY KEY)")
    history = []
    current = BASE
    report = verify(BASE)

    def finish(status):
        (paid,) = db.execute(
            "SELECT coalesce(sum(amount),0) FROM ops WHERE state='paid'"
        ).fetchone()
        return dict(status=status, paid=paid, attempts=history)

    for attempt in range(3):
        guided = attempt == 2
        request = guided_prompt() if guided else prompt(current, report, attempt)
        key = "qwen-v1:" + digest(request)
        exists = db.execute("SELECT 1 FROM payments WHERE key=?", (key,)).fetchone()
        if not exists:
            (remaining,) = db.execute("""SELECT cap - (SELECT coalesce(sum(amount),0)
                FROM ops WHERE state!='cancelled') FROM budget""").fetchone()
            if remaining < 2000:
                return finish("budget")
            if (
                guided
                and not db.execute(
                    "SELECT 1 FROM approvals WHERE id=?", (key,)
                ).fetchone()
            ):
                print("Two unsuccessful repairs. Last expression:", current)
                print(
                    "Failed checks:", report["failed"], "Examples:", report["examples"]
                )
                print("Paid so far:", finish("paused")["paid"], "Remaining:", remaining)
                if (
                    ask(
                        "Allow a guided rounding repair for up to 2000 shannons? [y/N] "
                    )
                    .strip()
                    .lower()
                    != "y"
                ):
                    return finish("paused")
                db.execute("INSERT OR IGNORE INTO approvals VALUES(?)", (key,))

        def candidate():
            raw = generate(request)
            if guided and (not raw.isascii() or not raw.isdigit() or len(raw) > 2):
                raise ValueError("Expected a rounding offset from 0 to 99")
            expr = f"(n*(100-p)+{int(raw)})//100" if guided else raw
            from coder import formula

            formula(expr)
            return {"raw": raw, "expression": expr}

        model_hash, result = job.purchase_once(key, 2, candidate)
        current = result["expression"]
        check_key = "oracle-v1:" + digest(ast.dump(ast.parse(current, mode="eval")))
        check_hash, report = job.purchase_once(check_key, 3, lambda: verify(current))
        history.append(
            dict(
                strategy=["initial", "feedback", "guided offset"][attempt],
                model=model_hash,
                tests=check_hash,
                **result,
                **report,
            )
        )
        if progress:
            progress(history)
        if not report["failed"]:
            return finish("passed")
    return finish("failed")


def patch(expr):
    def lines(body):
        return ["def checkout(n,p):\n", "    return " + body + "\n"]

    return "".join(
        difflib.unified_diff(lines(BASE), lines(expr), "a/checkout.py", "b/checkout.py")
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cap", type=int, default=6000)
    args = parser.parse_args()
    job = Coordinator("agent.sqlite", args.cap)
    result = repair(job)
    Path("agent.json").write_text(json.dumps(result, indent=2) + "\n")
    if result["status"] == "passed":
        Path("agent.patch").write_text(patch(result["attempts"][-1]["expression"]))
    print(result["status"], result["paid"], "dev shannons")
