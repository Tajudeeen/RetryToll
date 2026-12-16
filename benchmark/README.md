# What did the approval step change?

On 16 December 2026 we ran five policies over [30 synthetic checkout tasks](tasks.json) using the Python spending gate. [The protocol and cases](https://github.com/Tajudeeen/RetryToll/commit/9dee879f70006c6dd52ce1354c473a915a893941) were frozen before scoring. Each executed check costs 100 simulated credits. These are deterministic stress tests with a deliberately repeated request, no LLM fees and no real customer data.

| Policy | Passed / 30 | Credits | Paid repeats | Reviews | Missed vs cached | Approvals still failing |
|---|---:|---:|---:|---:|---:|---:|
| Uncached | 12 | 7,000 | 20 | 0 | 2 | — |
| Cached | 14 | 5,700 | 0 | 0 | 0 | — |
| Cached + scripted review | 14 | 5,300 | 0 | 12 | 0 | 4 of 8 |
| Cached + automatic range check | 14 | 4,300 | 0 | 0 | 0 | — |
| Always stop at review | 10 | 4,500 | 0 | 12 | 4 | — |

**Run the cheap check first.** The range check rejected impossible prices before paying. Waiting until review wasted 1,000 credits relative to that policy. Uncached retries used 700 extra credits on the 12 successes shared with cached automation. Across the 14 successes shared by cached automation and scripted review, review saved zero. The 400-credit difference came entirely from unsuccessful tasks.

If each review costs r credits, the scripted policy saves 400 − 12r compared with cached automation across the full sample. At an assumed 25 credits per review that leaves 100 credits. Always stopping leaves 900 after the same assumed overhead but misses four fixes. Neither estimate includes the cost of unfinished work. Human review time and actual willingness to pay are unknown.

The 20 development cases and 10 boundary checks share mathematical patterns. No statistical inference about real jobs is justified. The benchmark predates the new browser precheck. It compares isolated policies and does not establish how a human would decide after a precheck.

From the repository root with Python 3.12, run the following. Inspect [all 150 outcomes](results.csv), including failures and caps.

```sh
sha256sum -c benchmark/SHA256SUMS
python checkout_bench.py
git diff --exit-code -- benchmark/results.csv
python -m unittest tests.test_project_fiber
```
