# RetryToll Python SDK

Use this pilot when you know the maximum charge for one call. It records a fixed price per dispatch. Run the gate inside your trusted application. The agent proposes work and the operator decides whether to approve it. Never give an agent access to the approval flag, reconciliation function, credentials or writable ledger.

## Install and try it

Python 3.11 or later. From a checkout of this repository run the following in a virtual environment. There are no runtime dependencies. This package has not been published to PyPI.

```bash
python -m pip install ./sdk
python sdk/example.py
```

The example uses an isolated Python interpreter to check syntax without executing the proposed program. Use small, trusted snippets only. A successful syntax check says nothing about correctness. Try declining once and approving on a second run. These are modeled credits and the example uses a fresh temporary ledger each time.

## Integrate a fixed-price tool

```python
import json
from retrytoll import Task, Stopped

def validate(payload):
    return {"valid": all(k in payload for k in ("ticket", "priority"))}

with Task("agency.db", "client-42-ticket-19", cap=300, max_calls=3,
          review_after=2, unit="example credits") as task:
    for i, candidate in enumerate([{}, {"ticket": "19"}, {"ticket": "19", "priority": "high"}]):
        args = (f"proposal-{i}", "ticket-check-v1", candidate, 100, validate)
        try:
            outcome = task.call(*args)
        except Stopped as reason:
            if str(reason) != "Operator approval required":
                raise
            if input("Approve 100 more credits? [y/N] ") != "y":
                break
            outcome = task.call(*args, approved=True)
        if outcome["valid"]:
            break
    print(json.dumps(task.report(), indent=2))
```

Replace the callback with a provider you control. Use a fixed quote that includes fees, disable hidden retries, and bind the tool label to the provider, version and billing contract. Each callback receives a JSON copy of the payload. Use string dictionary keys and JSON-compatible return values. A failed check still costs one call when the service returned a report.

## Guarantees and limits

- Use a persistent SQLite file, one connection per worker, a stable task ID and unique operation IDs. The first policy for an ID is immutable. An identical completed operation reuses its result. A changed quote, tool or input under the same key is rejected.
- Calls reserve the full quote before dispatch. An unresolved call blocks that task. Approval never raises the monetary or call limit. After the threshold each extra call needs its own decision.
- A crash, timeout or non-serializable result leaves a hold. Stop the worker, check the provider's invoice, then use `task.reconcile("proposal-0", charged=True)` if billed or `charged=False` only after confirming no charge. If uncertain, keep it held. Both cases consume a call slot and keep that operation ID closed.
- The report omits payloads and cached outputs. It includes tool labels, task names, input digests, decisions and timings. Treat the local SQLite file as sensitive because it retains actual outputs. Protect and dispose of it according to your own data policy.
- This SDK accounts for wrapped operations. It cannot enforce an external vendor's actual bill, sandbox callbacks or control unrelated API keys. It does not send money. The [Fiber checkout experiment](../README.md) has a separate payment coordinator.
