"""Operator-owned checkout verifier for local expressions and stdio MCP."""
import argparse
import ast
from contextlib import closing
import fcntl
import hashlib
import json
from pathlib import Path
import re

from coder import formula, verify
from sdk.retrytoll import ConfirmedCancellation, Stopped, Task


def purchase(folder, key, expression):
    from coordinator import Cancelled, Coordinator
    job = Coordinator(folder / "fiber.sqlite", 3000)
    with closing(job.db):
        try:
            payment, result = job.verification(key, expression)
        except Cancelled as exc:
            raise ConfirmedCancellation() from exc
        except Exception as exc:
            raise Stopped("Payment uncertain. Stop and inspect the original ledgers.") from exc
    return dict(result, payment=payment)


def check(folder, expression, *, devnet=False, approve=False):
    # Validate the original syntax before normalizing parentheses and spacing.
    formula(expression)
    expr = ast.unparse(ast.parse(expression.strip(), mode="eval"))
    formula(expr)
    key = hashlib.sha256(expr.encode()).hexdigest()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    unit = "dev shannons" if devnet else "simulated credits"
    dispatched = False

    def run(value):
        nonlocal dispatched
        dispatched = True
        return purchase(folder, key, value) if devnet else verify(value)

    # Serialize the success check with dispatch across CLI and MCP processes.
    with (folder / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with Task(folder / "agent.sqlite", "checkout", cap=3000, max_calls=3,
                  review_after=2, unit=unit) as gate:
            before = gate.report()
            if any(c.get("failed") == 0 for c in before["calls"]) and not any(
                    c["operation"] == key for c in before["calls"]):
                raise Stopped("A fix has already passed")
            try:
                result = gate.call(key, "checkout-v1", expr, 1000, run,
                                   approved=approve, require_request=True)
                response = dict(status="checked" if dispatched else "cached", **result)
            except Stopped as exc:
                response = dict(status="stopped", reason=str(exc))
            report = gate.report()
            return dict(response, expression=expr, unit=unit, spent=report["spent"],
                        available=report["available"], held=report["held"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job", required=True)
    parser.add_argument("--devnet", action="store_true")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--serve", action="store_true")
    mode.add_argument("--check")
    mode.add_argument("--approve")
    args = parser.parse_args()
    if not re.fullmatch("[a-zA-Z0-9_-]{1,64}", args.job):
        parser.error("Use a short job ID with letters, numbers, underscores or hyphens")
    folder = Path(".jobs/proposals") / args.job
    if args.serve:
        from mcp.server.fastmcp import FastMCP
        server = FastMCP("RetryToll")

        @server.tool()
        def check_checkout(expression: str) -> dict[str, object]:
            """Test discounted cents n with p percent off, rounding final half cents up.
            Use integers, n, p, + - * // and parentheses. Each distinct report costs
            1000 of 3000 units. Stop when passed or paused. Examples show n,p,expected,actual.
            """
            return check(folder, expression, devnet=args.devnet)

        server.run(transport="stdio")
    else:
        try:
            approved = args.approve is not None
            result = check(folder, args.approve if approved else args.check,
                           devnet=args.devnet, approve=approved)
        except (ValueError, Stopped) as exc:
            parser.error(str(exc))
        print(json.dumps(result, indent=2))
        if result["status"] == "stopped":
            raise SystemExit(2)


if __name__ == "__main__":
    main()
