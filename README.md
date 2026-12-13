# RetryToll | December 13 engineering checkpoint
A local experiment for an agency deciding whether to pay for the next coding attempt. Read SPEC.md for the frozen product and evaluation rules.

## Findings
Run `python bench.py` and `python -m unittest -v` with Python 3.11+ and no packages. The local replay rewrites replay.json. Rows show baseline, intervention, and simulated operator override. Costs are modeled shannons, with a fixed 1,000 per operation, two operations per round and zero direct routing fees. Patches are scripted, evaluated against six checkout cases using an independent Decimal oracle. The runner never accepts arbitrary code.

The persistent case went from 6,000 to 4,000 before intervention. In the late case exactly the same prefix preceded a valid repair. Pausing blocked that success until an override, so the rule cannot justify automatic termination. There was no saving after resuming the persistent run. In practice prompt for review and show the changed inputs. Compare against an exact duplicate cache before attributing benefit to progress detection. No human trials or real billing savings.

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

## Limits
The live runner is sequential and checks the whole round before paying. The SQLite reservation tests cover contention, uncertainty, persistence and terminal states separately. Wiring that ledger to every RPC, durable recovery of invoice secrets, replay prevention and real human approval are open release blockers. A timeout stops the script and may leave a held invoice. Do not run as a production wallet.
