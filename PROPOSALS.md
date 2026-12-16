# Check a coding agent's checkout fix

A developer quoting a fixed price for an online store needs to correct a one-cent rounding error. A tool can deliver a valid test report even when the proposed fix fails. RetryToll lets the developer decide when the next report is worth buying.

[Try the browser replay](https://retrytoll.vercel.app/projects/#verify). Replay two reports, approve the third, change the item price and download the example Python fix. This page uses the original saved project receipts. The separate MCP run below accepts your own formulas locally.

## Try it without funds

Use Python 3.11+ on Linux or WSL in the repository root. Every command uses the same job folder. Change the job ID for a fresh exercise.

```sh
python -m api.proposals --job shop --check 'n*(100-p)//100'
python -m api.proposals --job shop --check '(n * (100 - p)) // 100'
python -m api.proposals --job shop --check 'n-n*p//100'
python -m api.proposals --job shop --check '(n*(100-p)+50)//100'
```

The fourth command pauses with exit code 2. Inspect the pending expression and the remaining 1,000 simulated credits. To stop, leave it paused. To authorize this exact formula from the operator terminal, run

```sh
python -m api.proposals --job shop --approve '(n*(100-p)+50)//100'
```

Use whole cents `n`, whole percent off `p`, integer constants, parentheses and `+ - * //`. Floor division requires a positive constant divisor. The checker interprets a restricted arithmetic tree. It never executes submitted Python files. Reports include up to three examples in the order price, discount, expected cents, actual cents. Passing this finite suite does not guarantee correctness on every input.

## Connect an MCP client

Install `python -m pip install -r api/agent_requirements.txt` in a virtual environment. Set the client's stdio command to that environment's Python executable, working directory to the repo root and arguments to `["-m","api.proposals","--job","agent-shop","--serve"]`. Ask the agent to use `check_checkout` to repair final-price rounding and stop on approval requests. Use the same job ID and working directory for operator approval.

The tool accepts only an expression. The host sets the job, budget and payment mode. Keep the host, filesystem, shell and approval command inaccessible to the agent. A process with access to the operator's account could bypass this boundary. Only calls routed through this tool count. Model bills and the browser's USD ledger are separate.

## What the private run demonstrated

[Inspect the captured results and payment hashes](evidence/proposals.json). A scripted MCP client exercised a separate local HTTP verifier on a private CKB and Fiber network. The test driver scripted the operator command too.

| Request | Result | Cumulative dev shannons |
| --- | --- | ---: |
| Round down | 500 failures | 1,000 |
| Repeat with different spacing | Cached | 1,000 |
| Round up | 383 failures | 2,000 |
| Round to nearest | Paused for approval | 2,000 |
| Operator approved | 0 failures in 1,111 cases | 3,000 |
| Fetch the result again | Cached | 3,000 |

Charging every one of the five report deliveries at the same price would cost 5,000 dev shannons. This is an arithmetic comparison for this script. A cache alone could avoid duplicate purchases. The extra protection here is the approval before buying the third distinct report. Fiber settles each purchase against delivery of a checked report. The buyer cross-checks every result locally, which duplicates computation in this small demonstration.

Run `python smoke_proposals.py` for simulation. For private payments follow the [disposable lab setup](README.md#reproduce-in-an-isolated-disposable-linux-x86-64-environment) through CKB extraction, activate the environment with agent dependencies and run `bash dev.sh bash provider_run.sh --proposals`. Each run creates a fresh job under `.jobs/proposals/` and prints the report path. Keep the ledgers private. If payment is uncertain, stop and inspect both ledgers before attempting further work.

These are development funds. Both parties ran on one machine. This demonstrates the protocol and approval flow. It provides no evidence of independent merchant adoption, customer savings or a live model choosing the formulas.
