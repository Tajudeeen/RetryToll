# RetryToll | Budgeted checkout repair
[Try the replay](https://retrytoll.sharpcucumber512.chatgpt.site) · [Watch the live devnet recording](https://retrytoll.sharpcucumber512.chatgpt.site/demo.mp4) · [Judge walkthrough](SUBMISSION.md)

A local experiment for an agency deciding whether to pay for the next coding attempt. Read SPEC.md for the frozen product and evaluation rules.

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
The live checkout path stores a hash and reservation before RPC, then saves the provider output before settlement. After a crash, replay queries the original invoice and payer. Only a matching paid invoice and successful zero-fee transfer release the saved work. The recovery_demo.py test exits the child process after settlement but before the local receipt update, resumes, then replays the job. See recovery.log. The separate payment.py smoke test is intentionally outside the assignment budget.

Serial execution only. An interrupted request before settlement may leave an unresolved hold or an unsent reservation. The coordinator blocks new spending until reconciliation. It cannot restore a lost preimage or automatically repair a missing invoice. Never delete a job database to bypass this safeguard. The demo uses fixed operation IDs for the bundled fixture only. Separate projects require separate databases. No public funds, production wallets or external repositories.

The original replay counts repeated purchases for comparison. Live mode caches identical work, so the replay's modeled savings do not measure additional live savings from pausing. Historical paid.log and live.json describe the first devnet run.
