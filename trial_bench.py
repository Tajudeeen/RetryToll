"""Compare the same cached search with and without human intervention."""
from api.service import checkout, OFFSETS
from sdk.retrytoll import Task, Stopped

REVIEW = [[109,10,98], [105,10,95]]
SCENARIOS = [
    ("First rule", [[101,50,50]], 300),
    ("Second rule", [[101,50,51]], 300),
    ("Third rule", REVIEW, 300),
    ("No match", [[101,50,49]], 300),
    ("Below threshold", REVIEW, 299),
    ("At threshold", REVIEW, 300),
    ("No purchase", REVIEW, 99),
]


def run(cases, cap, policy):
    with Task(":memory:", "checkout", cap=cap, max_calls=3, unit="simulated credits",
              review_after=3 if policy=="automatic" else 2) as task:
        status = "no match"
        for mode in OFFSETS:
            def attempt(approved):
                return task.call(mode, "checkout-v1", mode, 100,
                                 lambda m: checkout(m, cases), approved=approved)
            try:
                result = attempt(False)
            except Stopped as exc:
                if str(exc) == "Budget exceeded":
                    status = "cap"
                    break
                if str(exc) != "Operator approval required":
                    raise
                if policy == "stop":
                    status = "paused"
                    break
                result = attempt(True)
            if result["valid"]:
                status = "passed"
                break
        return task.report()["spent"], status


if __name__ == "__main__":
    print("Case | Automatic | Stop | Approve")
    for name, cases, cap in SCENARIOS:
        print(name, *[f"{cost} {state}" for cost, state in
                      (run(cases,cap,p) for p in ("automatic","stop","approve"))], sep=" | ")
