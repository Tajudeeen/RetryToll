# Verifier service pilot

The payer and model remain in the development lab. A separately running HTTP verifier offers a fixed 1,000-shannon quote and checks its own node before delivering a test report. The test operator controls all processes. No outside merchant, public RPC or mainnet funds are involved.

## Reproduce

Follow the [isolated Linux setup](README.md#reproduce-in-an-isolated-disposable-linux-x86-64-environment) through extraction of the CKB binary. With LAB exported and the lab stopped, run these from the repo root.

```bash
bash dev.sh bash provider_run.sh
python audit.py settlement.json
```

This launches the service on loopback, generates a temporary key and uses recorded model proposals. Each invoice and balance change is fresh. A new run produces different hashes. The [capture](evidence/http-provider.json) and [service log](evidence/http-provider.log) show two quotes and two verifier purchases, three model purchases and a separate interrupted hold exercise. The second identical expression reuses the existing report. The local audit checks consistency, not provenance.

## Connect another instance

In the isolated lab, set RETRYTOLL_SECRET to the same random 32-byte hex secret in both processes using a local secret manager. Set RETRYTOLL_PORT on the service, then run `python provider.py`. Configure RETRYTOLL_VERIFIER on the buyer as a trusted HTTPS origin or a loopback HTTP origin such as `http://127.0.0.1:8793`. Run the local checkout with the buyer environment. Leaving the variable unset selects the subprocess verifier. The server listens on loopback. The service must see the configured verifier node 3, and the payer still needs trusted access to that node for the lab coordinator. Do not expose Fiber RPCs. Changing the HTTP address alone does not create independent node custody.

## What the buyer verifies

1. A signed request carries a timestamp and random nonce. The service rejects stale or reused requests. The response echoes the nonce and is authenticated with the shared key.
2. The buyer checks the quote's suite, expression digest, price, development currency, expiry and verifier node identity. A changed price or unavailable quote stops before a payment. HMAC authenticates peers that know the same secret. It cannot establish a public proof of authorship.
3. The payer checks the live CKB funding output and mirrored channel state. The service requires a received invoice for the expected amount before testing. It accepts each quote ID and payment hash at most once per service database.
4. The buyer checks the delivery and independently reruns the oracle before settlement. Invalid delivery triggers cancellation. If settlement is unclear, further spending stays blocked until reconciled.

A production pilot would require separate operator identities, independent invoicing and node administration, explicit network trust, rate limiting, key rotation and an agreement on who arbitrates invalid work. Both nodes and the service are currently controlled by one builder. The SDK and hosted custom checker are separate experiments with no automatic billing.

## Test the LangGraph integration

Run `bash dev.sh bash provider_run.sh --agent --scripted --folder .jobs/http-agent` with the [agent dependencies](AGENT.md) installed in a fresh disposable lab. Remove `--scripted` for a reviewer prompt. The [capture](evidence/http-agent-fiber.json) and [request log](evidence/http-agent.log) show three quotes, three deliveries and the two approval decisions. The supplied adapter checks a fixed suite against a buyer-side oracle. A separate process demonstrates interoperability. It does not establish independent node ownership or commercial demand.

For a third-party evaluation, agree on the test suite, quote and dispute process first. Keep each operator's credentials private. Record provider-side receipts separately, compare the payment hashes and amounts on both sides, and time the reconciliation. The current lab still needs trusted access to the verifier node. Do not expose its administrative RPC. Report any trial as supervised until the operators actually control separate infrastructure.
