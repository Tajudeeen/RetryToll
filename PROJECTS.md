# Deciding whether to pay for another attempt

[Open the sample project](https://retrytoll.vercel.app/projects/#sample). A freelancer quoted $500 for a store. Their other costs are $200. They set aside $50 for AI and have spent $32. The last two deployment attempts both timed out and cost $7 together.

Try **Stop here**, then **Reset sample** and **Simulate approval**. Spending another $4.50 leaves $13.50 for the rest of the project. Neither path tells you whether the repair would succeed. The example is fictional.

## Use your own figures

1. Choose **New project**. Enter an alias, the fixed fee, expected costs including labour, and your AI budget in USD.
2. Add a task. Allocate the amount you are willing to spend on it. Use **Log charge** for each past attempt. Keep client details out of the result field.
3. Choose **Plan next call**. Enter the model and your estimate. If either budget is too small, approval is disabled. Stopping here records no new cost. For a call made elsewhere, log the actual cost once you know it.
4. Export a JSON report for your records. Amounts are integer millionths of a dollar. Profit here is the fee less entered non-AI costs and recorded AI charges. It excludes unentered costs and future work.

Projects live in local browser storage on this device. Clearing site data loses them. Reports are for review only. Avoid shared browsers and keep one tab open for edits.

## Optional OpenRouter call

Use Python 3.10+ from the repository root. Choose **Approve & download** on your own project to reserve the estimate. Save the file as `allowance.json`. Review its model and estimate. Create `request.json` with non-sensitive text.

```json
{"messages":[{"role":"user","content":"List two possible causes of a deployment timeout."}],"max_tokens":80}
```

Preview offline with no key or payment.

```sh
python -m api.project_call allowance.json < request.json
```

Only continue if you accept the provider's charges. Set OPENROUTER_API_KEY privately in your local environment. The following command sends the prompt to OpenRouter and may incur charges even if the response is lost.

```sh
python -m api.project_call allowance.json --send < request.json > response.json
```

Choose **Import receipt** for the file printed by the command under `~/.retrytoll/`. The response stays separate. The receipt contains identifiers, model, estimate and reported cost rounded up to the nearest millionth of a dollar. Check your result before marking the task complete.

If interrupted, recover the saved receipt without another request.

```sh
python -m api.project_call allowance.json --recover > receipt.json
```

If no receipt is available, check the provider's billing record before reconciling manually. Leave the reservation open while uncertain. Only enter zero after confirming no charge. Discard unused allowance copies.

## Limits

The browser checks estimates. A charge can exceed the estimate and the ledger records that overrun. Calls outside the adapter are invisible until entered. The adapter limits output tokens and claims the operation in local SQLite before dispatch. This prevents an automatic second attempt with the same ID on that database. Files are editable and unsigned. Copies on other computers, deleted databases or altered IDs bypass this safeguard. Never hand an agent unrestricted access to your key or rely on this as a provider billing cap.

This workflow does not route OpenRouter payments through Fiber. The [separate Fiber experiment](AGENT.md) demonstrates conditional payments to a verifier using private CKB development funds. There is no exchange rate between the two demos.

## Fiber checkout

[Open Projects](https://retrytoll.vercel.app/projects/#sample). Under **Checkout verification**, choose **Replay two reports**. A verifier received 2,000 dev shannons for two failed rounding rules. Inspect either payment hash and the CKB funding cell. Stop the replay or replay approval. The full recorded run spent 3,000 and passed all 1,111 tests. The stopped branch uses the first two records. No browser button makes a transfer.

### Run your own local verification

1. Create a project and add a checkout task. **Create devnet request** exports three random identifiers, the format and the fixed 3,000 dev shannon cap. Save it as `fiber-request.json` in the repository root. The fixture verifies checkout rounding only, regardless of the task label. It cannot execute a client's repository.
2. Follow the [isolated Linux lab setup](README.md#reproduce-in-an-isolated-disposable-linux-x86-64-environment) through CKB extraction. Keep the same LAB variable. Use disposable nodes with development funds only. Use these commands instead of the final run.sh command.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r api/agent_requirements.txt
python -m api.project_fiber fiber-request.json
bash dev.sh bash -ec 'python channels.py && python -m api.project_fiber fiber-request.json --devnet'
```

3. The last command pays for the first two reports. At the terminal, enter `approve` to purchase the final report or `reject` to stop. Blank input also ends this disposable run without a third purchase. The CLI checks invoice status, payer status, distinct payment hashes, fixed test results, channel balance changes and CKB funding identity before producing a receipt.
4. Choose **Import Fiber receipt** on that same task and select the printed fiber-receipt.json. Use **Export report** to keep both ledgers. No exchange rate is assumed. The USD profit calculation excludes devnet units.

The browser checks file structure, task binding, prices, outcomes and duplicates. Local files are unsigned. They cannot establish independent settlement to a third party. A single operator controls this lab. Keep `.jobs/project-fiber/<operation>/` for investigation. The operation directory is claimed before any dispatch, so repeating the same file on this checkout fails. Copying a request to another machine bypasses that local protection. If interrupted, inspect the original ledgers and use [lab recovery](AGENT.md) before attempting more work. Never issue a replacement just because a response went missing.

### End-to-end evidence

On 16 December 2026, Chromium opened the locally exported Projects page. The test created one fictional project and two task requests. The private CLI used Fiber 0.10.1 and CKB 0.210.0. The browser imported each receipt and downloaded the resulting project report. The test compared every payment to the local audit and checked that USD spending stayed zero. Both decisions were scripted through the operator terminal. The agent's own approval requests returned 403.

| Task | Reports paid | Dev shannons | Final outcome |
|---|---:|---:|---|
| Approve | 3 | 3,000 | All 1,111 tests passed |
| Reject | 2 | 2,000 | No passing repair delivered |

The two tasks used distinct payment hashes on the same channel. [Inspect both captures](evidence/project-fiber.json). Run `python -m unittest tests.test_project_fiber` offline to check the receipts and continuity of balances. This exercise demonstrates execution by one lab operator. It does not measure customer benefit.

To repeat the browser test after isolated setup, install Playwright in the same Python environment, set CHROMIUM to your Chromium executable, and use a fresh development lab. This spends 5,000 dev shannons when both test paths finish.

```sh
python -m pip install playwright
python export_demo.py dist
bash dev.sh bash -ec 'python channels.py && python smoke_project_devnet.py --devnet'
```
