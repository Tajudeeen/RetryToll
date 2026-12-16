# Try one checkout repair

A maintenance lead owns the acceptance tests. The agent tries three integer rounding rules in order. Down and up can run automatically. The lead reviews the nearest-cent proposal if the first two rules fail and the remaining budget covers it. A test report costs the quoted amount even when it rules out a candidate.

## Run a private pilot

Use a clean Linux environment with Python 3.12. From the repository root run the following.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r api/agent_requirements.txt
python -m api.pilot --out run.json
```

Type `approve` or `reject` when prompted, or press Enter to stop. Use the [reviewer terminal](OPERATIONS.md) for a persistent job. This starts a temporary loopback API, creates a scoped task, launches LangGraph and calls an MCP server over standard input and output. A new agent process replays the task after approval. Each mode is its own operation ID. A completed operation returns its previous result. The temporary database is removed on exit. Use a new output filename each time.

[New run](https://retrytoll.vercel.app/trial/) lets you edit prices, run the same decision locally and download cases.json. Pass that file with `--cases cases.json` and set `--cap 300`. Expand **Run with LangGraph and MCP** to inspect run.json. Browser checks run in JavaScript. The Python runner uses a deterministic graph with no LLM or API subscription. Both use simulated credits.

Each row is [price in cents, integer discount percent, expected cents]. Use 1–200 unique pairs. Rows stay in the reviewer service in the API path. The task token can retrieve aggregate failures and ledger entries. Use separate machines or operating system identities for untrusted agents. Same-user local processes do not provide security isolation.

## Connect an MCP host

Start the [private API](DEPLOY.md). In a trusted operator shell with the service URL and reviewer credential configured, create one task.

```bash
umask 077
printf '%s' '{"cap":300,"price":100,"max_calls":3,"review_after":2,"cases":[[109,10,98],[105,10,95]]}' | python api/client.py create > task-secret.json
```

In a separate agent environment, set RETRYTOLL_URL, RETRYTOLL_TASK and RETRYTOLL_AGENT_TOKEN from the task response using a secret manager. Configure the MCP client to start the virtual environment's Python interpreter with arguments `-m api.bridge` from the repository root. Never pass reviewer credentials or secret files to the agent. Run `python -m api.runner` for the included client. The only tools are task_budget and check_checkout. This governs purchases through this gateway only. An agent with unrelated billing credentials can spend elsewhere.

The reviewer can approve one exact proposal using the task ID in the trusted shell.

```bash
printf nearest | python api/client.py approve --task "$RETRYTOLL_TASK" --operation nearest
```

## Measure the tradeoff

Run `python trial_bench.py` for the original comparison without prechecks. The browser and new API task creation now reject out-of-range expected prices before a purchase. See the [frozen comparison](benchmark/README.md). Both policies search the same rules using the same quote, cap and cache. The numbers below are simulated credits.

| Test | Automatic | Stop at review | Approve |
| --- | --- | --- | --- |
| Down works | 100 pass | 100 pass | 100 pass |
| Up works | 200 pass | 200 pass | 200 pass |
| Nearest works | 300 pass | 200 paused | 300 pass |
| No match | 300 fail | 200 paused | 300 fail |
| Cap of 299, nearest needed | 200 blocked | 200 blocked | 200 blocked |
| Cap of 99 | 0 blocked | 0 blocked | 0 blocked |

Two jobs can reach review with the same spending history and differ on the next check. Declining saves 100 in the no-match fixture and loses a fix in the nearest-cent fixture. Approving always matches the automatic runner on spend. Review time is additional. The fixtures give no estimate of the frequency of either outcome. See the [customer study](PILOT.md) for how to measure that on real work.

## Reproduce the Fiber experiment

[Inspect the checkpoint viewer](https://retrytoll.vercel.app/payments/#agent-proof) or [read the capture](evidence/agent-fiber.json). The same LangGraph search and MCP interface run against a private service subclass with a fixed 1,111-case half-up suite. The service ignores custom test selection and permits one assignment. This is a separate exercise from the browser, the simulated pilot and the five-payment Qwen recording.

Follow the [isolated devnet setup](README.md#reproduce-in-an-isolated-disposable-linux-x86-64-environment) through extraction of the CKB binary. Install the agent dependencies as above. Use a fresh project checkout and a new disposable LAB directory. Run these commands in place of the final run.sh command.

```bash
bash dev.sh bash -ec 'python channels.py && python -m api.fiber_trial --scripted'
python -c 'import json; from api.fiber_audit import audit; print(audit(json.load(open(".jobs/fiber-trial/capture.json"))))'
```

Omit `--scripted` for an interactive reviewer decision. The harness uses a fresh .jobs/fiber-trial directory and refuses to overwrite it. Keep it for investigation if a payment times out. Never rerun blindly. `python -m api.fiber_audit` checks the committed capture offline.

1. The payer checks the funding cell and the channel balance before creating a hold. The verifier process checks its received invoice. The trusted coordinator cross-checks its report before settlement.
2. Down fails 500 cases. Up fails 383. Their reports cost 2,000 dev shannons together. The API pauses on the third proposal. The harness deliberately attempts approval with the agent credential and gets HTTP 403.
3. A scripted reviewer approves nearest-cent rounding for another 1,000. All cases pass. Restarting the runner with the same task reuses three results. The CKB funding outpoint stays unchanged. The verifier gains exactly 3,000 dev shannons and the payer loses the same amount.

The developer operated every node. The replay proves internal consistency only. No independent supplier, public chain settlement, commercial savings or autonomous model reasoning is claimed. The lab RPCs use public development fixtures. Never put this service on a public network or use real funds. The default Railway image excludes the lab.
