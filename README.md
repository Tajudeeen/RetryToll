# RetryToll | Budgeted checkout repair
[Review and recovery](OPERATIONS.md) · [Deployment guide](DEPLOY.md) · [Private API client](api/client.py)

[Try the replay](https://retrytoll.vercel.app) · [Watch the project demo](https://www.youtube.com/watch?v=GMDUIVMwXaE) · [Judge walkthrough](SUBMISSION.md)
[Benchmark results and limits](benchmark/README.md) · [Try the private checkout workflow](PROJECTS.md#fiber-checkout)
[Check your own checkout formula](PROPOSALS.md) · [Replay Fiber receipts and download the fix](https://retrytoll.vercel.app/projects/#verify) · [Scripted MCP run with three private Fiber payments](evidence/proposals.json)

**[Review a $500 client job](https://retrytoll.vercel.app/projects/#sample)**. Two deployment attempts timed out. See how a third attempt would affect the remaining budget, or stop and inspect the logs. The sample is fictional. The [local project ledger and optional OpenRouter adapter](PROJECTS.md) track USD. The new [Fiber checkout](PROJECTS.md#fiber-checkout) attaches a recorded replay or local devnet receipts to the selected task in a separate unit.


RetryToll helps freelancers and small agencies decide when to stop paying for coding agent retries on fixed-price jobs.

**Test a repair.** [Run your own price tests](https://retrytoll.vercel.app/trial/) and try stopping after two failures. Compare the result with an automatic runner. Then [inspect the agent payments](https://retrytoll.vercel.app/payments/#agent-proof). The browser uses simulated credits. In a separate [reproducible LangGraph and MCP experiment](AGENT.md), the same search settled three verifier invoices through a private Fiber channel funded on CKB. Run `python -m api.fiber_audit` to check the capture offline.

A human review can skip a useless check or miss a working fix. The [comparison](AGENT.md#measure-the-tradeoff) shows both outcomes. The buyer and provider in the lab share one operator. The [pilot plan](PILOT.md) describes what remains to be tested with customers.

## Two minutes to test the decision

1. Open [a repair that can succeed](https://retrytoll.vercel.app/trial/#review). Run the checks, save the review, refresh and resume. Stop to see the missed fix. Run again and approve to download the Python patch.
2. Try [an impossible price](https://retrytoll.vercel.app/trial/#no-match). Inspect the conflicting row. The range check blocks this run before the first purchase.
3. [Check the separate Fiber recording](https://retrytoll.vercel.app/payments/). Compare both channel balances before and after settlement and use the mismatch test. The receipts belong to the recorded lab job. Your local run creates no invoice.

## Verify the build

Run `python -m unittest`, `python -m api.fiber_audit` and `python audit.py` from the repository root. The [recovery test](evidence/agent-recovery.json) cancelled one invalid delivery, restored a second interrupted purchase and ended with zero held. A [separate HTTP verifier run](evidence/http-agent-fiber.json) matched three agent calls with three paid invoices. One developer operated both services.

The browser source is in [web](web), the policy implementation in [sdk](sdk), the agent gateway in [api](api), checks in [tests](tests) and network captures in [evidence](evidence). The root Python programs run the private experiments and build the static site.

## Choose a workflow

| Path | What runs | How costs work |
| --- | --- | --- |
| [Client projects](PROJECTS.md) | Track USD by task and inspect a recorded or imported Fiber verification | USD and dev shannons are separate. The browser sends no payment. |
| [Custom tasks](https://retrytoll.vercel.app/tasks/) | Check JSON locally or choose Railway server for an in-memory preview on Vercel | Simulated credits. Set the price, cap, review point and call count. |
| [Repair workspace](https://retrytoll.vercel.app/workspace/) | Replay a recorded Qwen checkout repair | Saved receipt hashes and simulated charges |
| [Python SDK](sdk/README.md) | Wrap a fixed-price callback in a local SQLite policy gate | Accounts for the declared charge. The callback controls any real billing. |
| [HTTP verifier](PROVIDER.md) | A second process quotes and checks a received Fiber invoice before running tests | Fresh private development payments using the checkout coordinator |

The custom task sample has two incomplete tickets. Select **Check responses**, review the cost and approve the third check. Try a budget of 199 with a price of 100 to stop after one. Use a non-sensitive name. Only summaries are saved locally, including the task name. Report exports exclude the candidate text. Closing a tab ends pending custom checks.

## Try the workspace

On the [homepage](https://retrytoll.vercel.app/), try pausing or approving the example. Open the [workspace](https://retrytoll.vercel.app/workspace/) and choose **Full run**. When two fixes fail, check the amount available and approve or leave the job paused. **Run history** reopens stored assignments. **Payments** opens the full earlier capture on the hosted page. **Compare costs** includes reviewer time and uses only the amounts you enter. See the [pilot protocol](PILOT.md) for what constitutes a fair comparison.

## Latest provider run

[Recorded model proposals](evidence/http-provider.json) were paired with fresh invoices and two authenticated HTTP quotes. See the [service log](evidence/http-provider.log) and [reproduction instructions](PROVIDER.md). Run `python audit.py evidence/http-provider.json`. This tests a separately running provider interface. The buyer and service still share a lab operator.

## Separate verifier process

The live checkout path launches [verifier.py](verifier.py) for a new test report. Its JSON request contains the expression, suite ID and payment hash. The worker checks the verifier node for a received 1,000-shannon invoice and computes the 1,111 cases with integer division and remainder. The buyer validates the returned hash, suite, quote and expression digest and cross-checks the report with the Decimal oracle before settlement. Duplicate expressions reuse the existing result.

Run `python audit.py evidence/provider-run.json` for the newer [separate-process experiment](evidence/provider-run.json). The hosted replay retains the earlier capture and its hashes. Both experiments use the same local operator. The digest binds the response to a request, without authenticating an outside seller. The worker shares a host, parser and accessible lab RPCs with the coordinator. Rechecking every case duplicates computation, which limits the financial benefit. No third-party provider, remote deployment or production isolation is implied.

## Follow the money

Open [Payments](https://retrytoll.vercel.app/payments/) from the workspace. Compare the interrupted hold, approval and completed repair. Expand either provider to match its off-chain receipts with the balance changes on a channel funded on CKB. [Download the capture](evidence/settlement.json) or run `python audit.py` to check it offline.

| Recorded checkpoint | Model received | Verifier received | Payer spent |
| --- | ---: | ---: | ---: |
| Interrupted verifier hold, then cancelled | 0 | 0 | 0 |
| Two unsuccessful repairs | 2,000 | 1,000 | 3,000 |
| Guided repair approved and verified | 3,000 | 2,000 | 5,000 |

Figures are cumulative changes in dev shannons from the start of this run. The channels had prior activity. Each funding cell holds 600 dev CKB, including reserves. This capacity is separate from the available balance and the assignment cap. Each payment updates channel balances without spending the funding cell. No channel close was tested.

Before a new live purchase, [funding.py](funding.py) compares both nodes' chain hashes with the local CKB genesis and checks the direct channel, liquidity and mirrored balances. It looks up the committed transaction and live native funding output. A failed check prevents invoice creation. The node views are snapshots. Channel state can change after inspection, so the coordinator still reserves the quote before dispatch.

**What Fiber adds.** The verifier can see a received hold before running tests. A delivered report earns a separately settled payment even if the formula fails. A crash before delivery can instead end with a cancelled invoice and a failed payer transfer. The agency can reconcile what each provider earned even when a task spans multiple attempts. A single owner could keep an internal ledger more simply. All nodes here are local and the coordinator is trusted. Participation by independent providers remains a hypothesis.

### Reproduce the capture

After the [lab setup below](#reproduce-in-an-isolated-disposable-linux-x86-64-environment) and [model setup](MODEL.md), run the following from this directory with LAB exported and no other lab running.

```bash
bash dev.sh bash local_agent.sh --settlement
python audit.py settlement.json
```

For recorded model proposals with fresh devnet payments, use `bash dev.sh bash -ec 'python channels.py && python settlement.py'` instead. Both exercises stop a child after a hold arrives, recover it and automatically decline then approve the repair. A new run produces new hashes. The hosted inspector uses the newer Qwen capture. The earlier video, local Python replay and original comparison use the earlier experiment. The latest demo covers Projects, checkout tests and recorded agent payments.

The offline audit reruns the oracle and checks five receipt records, cancellation and channel deltas for consistency. It cannot authenticate a private chain. The original RPCs are only available while running a lab.

### Recover a stranded hold

Stop the worker first. For a known undelivered job on the same running disposable lab, use `python recover_hold.py PATH_TO_JOB.sqlite PAYMENT_HASH`. This deliberately cancels a received hold. The command refuses saved work, quote mismatches and unrecognized states. It unlocks the reservation only after the provider confirms cancellation or expiry and the payer confirms failure. A cancelled operation cannot be reused. Start a new assignment for new work. If either side is uncertain, keep the database and investigate.

## What approval changes

Run `python compare.py` to check the [recorded repair against two automatic policies](JUDGING.md). Reusing one report saved 1,000 dev shannons. Both the cached runner and the approved run finished at 5,000. Pausing at 3,000 let the operator decide whether to spend the last 2,000 needed for this fix.

## Browser workspace

Run `python workspace.py` from this directory and open http://127.0.0.1:8765 on the same machine. This starts **recorded replay** with no external dependencies beyond Python 3.11+. It reuses saved model responses and historical payment hashes, runs the arithmetic checks locally and simulates charges.

For **live private devnet** mode, stop replay, complete the lab and model downloads below and in [MODEL.md](MODEL.md), then run `bash dev.sh bash local_agent.sh --web` in that environment. Open the same address once the server announces readiness. Keep it on loopback. This single-user tool has no remote authentication or public deployment configuration.

1. Start the bundled checkout exercise with 6,000 dev shannons. Watch the attempts and the reserved and settled amounts.
2. Choose Keep paused after two failures. Reopen the assignment from history to approve a guided repair. With 2,000 the runner stops at the cap instead.
3. Inspect the individual payment hashes and download the JSON report. Successful repairs also include a patch.
4. Keep the ignored .jobs directory with the matching lab. A restart allows recovery of interrupted work. Ambiguous transfers can remain blocked. Use a new workspace for a different chain.

Optional browser check with Playwright and Chromium installed: run `python smoke.py` while the server is up. Set CHROMIUM to a custom browser binary if needed. The test starts two jobs, approves a retry and verifies both downloads, persistence and the cap. In live mode it uses disposable devnet funds. Model variation can change the observed flow.

## Run the local coding model
See [the Qwen experiment](MODEL.md) for the operator approval flow, measured results and verified Fiber receipts. The benchmark below remains a separate scripted control.

## Findings
Run `python bench.py` and `python -m unittest -v` with Python 3.11+ and no packages. The local replay rewrites replay.json. Rows show baseline, intervention, and simulated operator override. Costs are modeled shannons, with a fixed 1,000 per operation, two operations per round and zero direct routing fees. Patches are scripted, evaluated against six checkout cases using an independent Decimal oracle. The runner never accepts arbitrary code.

The persistent case went from 6,000 to 4,000 before intervention. In the late case exactly the same prefix preceded a valid repair. Pausing blocked that success until an override, so the rule cannot justify automatic termination. There was no saving after resuming the persistent run. In practice prompt for review and show the changed inputs. The separate Qwen comparison above isolates the effect of caching. No human trials or real billing savings.

## Real private devnet run
paid.log and live.json record six direct payments over two channels for the changing-failure case. checkout.patch is the resulting patch. invoices.log is a separate settle/cancel smoke check. Payment hashes are private devnet references, invisible on public explorers. Each node is local and controlled by the experimenter. Both services run inside the coordinator, with separate provider nodes for receipts. Work validation relies on that trusted coordinator. No model API, external supplier, hosted demo or public testnet is involved.

## Reproduce in an isolated disposable Linux x86-64 environment
Use bash, Python, curl and tar. The official dev fixtures have public keys and known passwords. Never use real assets. Keep ports local. Use a fresh extracted directory per run. The script starts the chain and three nodes and mines blocks. Run from the extracted project root.

```bash
export LAB=$(mktemp -d)
set -eo pipefail
curl -fsSL https://codeload.github.com/nervosnetwork/fiber/tar.gz/refs/tags/v0.10.1 | tar xz -C "$LAB"
curl -fsSL https://github.com/nervosnetwork/fiber/releases/download/v0.10.1/fnn_v0.10.1-x86_64-linux-portable.tar.gz -o "$LAB/fnn.gz"
echo "a60206ba5f7056ba939cb889c9468f9892f9279c4e735ff3cdd555a692586bd7  $LAB/fnn.gz" | sha256sum -c -
tar xzf "$LAB/fnn.gz" -C "$LAB"
curl -fsSL https://github.com/nervosnetwork/ckb/releases/download/v0.210.0/ckb_v0.210.0_x86_64-unknown-linux-gnu-portable.tar.gz | tar xz -C "$LAB"
bash dev.sh bash run.sh
```

Setup uses fixed funding waits. Inspect chain.log and 1.log–3.log in the extracted Fiber tests directory if indexing lags. Rebuild a disposable lab for a clean run. Never blindly replay a payment after timeout.

## Review an interrupted assignment
Run the following in the same shell after setup. Preserve the job database and use the same devnet for restarts.

```bash
LAB="$LAB" bash dev.sh bash -c 'python channels.py && python review.py --cap 4000'
```

The scripted agent repeats a bad rounding fix. The second evaluation reuses the first pair of receipts. Enter n to keep the partial patch. Repeat the command and enter y to approve the final repair. The approval is saved before dispatch. Inspect review.json and review.patch. For the automated equivalent substitute bash verify_review.sh for python review.py --cap 4000 in a clean directory without review.sqlite.

## Recovery and limits
The live checkout path stores a hash and reservation before the first payment request, then saves the provider output before settlement. After a crash, replay queries the original invoice and payer. Only a matching paid invoice and successful zero-fee transfer release the saved work. The recovery_demo.py test exits the child process after settlement but before the local receipt update, resumes, then replays the job. See recovery.log. The separate payment.py smoke test is intentionally outside the assignment budget.

Serial execution only. An interrupted request before settlement may leave an unresolved hold or an unsent reservation. The coordinator blocks new spending until reconciliation. New jobs can settle a saved delivery after a restart. Missing settlement material or a missing invoice still requires investigation. See the [recovery guide](OPERATIONS.md). Never delete a job database to bypass this safeguard. The demo uses fixed operation IDs for the bundled fixture only. Separate projects require separate databases. No public funds, production wallets or external repositories.

The original replay counts repeated purchases for comparison. Live mode caches identical work, so the replay's modeled savings do not measure additional live savings from pausing. Historical paid.log and live.json describe the first devnet run.
