"""Reproduce the v1 benchmark from the repository root. No network or billing."""
import csv
import hashlib
import json
from pathlib import Path
from api.service import checkout, OFFSETS
from sdk.retrytoll import Task, Stopped

ROOT = Path(__file__).parent
POLICIES = ("uncached", "cached", "review", "precheck", "always_stop")


def frozen():
    for line in (ROOT/"benchmark/SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Changed evaluation input: {name}")
    return json.loads((ROOT/"benchmark/tasks.json").read_text())


def possible(rows):
    return all(n*(100-p)//100 <= expected <= (n*(100-p)+99)//100
               for n,p,expected in rows)


def run(rows, cap, policy):
    if policy not in POLICIES:
        raise ValueError("Invalid policy")
    gate = policy in ("review", "always_stop")
    reviews = approved = repeats = 0
    state = "no match"
    with Task(":memory:", "checkout", cap=cap, max_calls=4, review_after=2 if gate else 4,
              unit="simulated credits") as task:
        modes = ["down","down","up","nearest"]
        if policy == "precheck" and not possible(rows):
            modes, state = [], "impossible"
        for index, mode in enumerate(modes):
            key = str(index) if policy == "uncached" else mode

            def check(approved):
                return task.call(key, "checkout-v1", mode, 100, lambda m: checkout(m, rows),
                                 approved=approved, require_request=gate)
            try:
                result = check(False)
            except Stopped as exc:
                if str(exc) == "Budget exceeded":
                    state = "cap"
                    break
                if str(exc) != "Operator approval required":
                    raise
                reviews += 1
                if policy == "always_stop" or not possible(rows):
                    state = "paused"
                    break
                result = check(True)
                approved += 1
            if index == 1 and policy == "uncached":
                repeats += 1
            if result["valid"]:
                state = "passed"
                break
        return dict(state=state, spent=task.report()["spent"], repeats=repeats, reviews=reviews,
                    failed_approvals=int(approved and state!="passed"))


def evaluate():
    records = []
    for case in frozen():
        rows = case["cases"]
        results = {name:run(rows,case["cap"],name) for name in POLICIES}
        actual = next((mode for mode in OFFSETS if checkout(mode,rows)["valid"]),None)
        if actual != case["solution"]:
            raise ValueError(case["id"])
        base = results["cached"]
        for policy, r in results.items():
            matched = base["state"] == r["state"] == "passed"
            records.append(dict(task=case["id"], policy=policy, **r, matched=int(matched),
                                missed=int(base["state"]=="passed" and not matched),
                                matched_savings=base["spent"]-r["spent"] if matched else 0))
    return records


if __name__ == "__main__":
    records = evaluate()
    with (ROOT/"benchmark/results.csv").open("w",newline="") as out:
        writer=csv.DictWriter(out,fieldnames=records[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    for policy in POLICIES:
        results=[r for r in records if r["policy"]==policy]
        print(policy, sum(r["state"]=="passed" for r in results),
              {k:sum(r[k] for r in results) for k in results[0] if isinstance(results[0][k],int)})
