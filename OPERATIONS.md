# Reviewing and recovering a job

## Which mode am I using?

| Where | What changes | Who controls the decision |
| --- | --- | --- |
| [Workspace](https://retrytoll.sharpcucumber512.chatgpt.site/workspace/) | Recorded repairs and browser history | Visitor |
| [New run](https://retrytoll.sharpcucumber512.chatgpt.site/trial/) | New tests with simulated credits | Visitor |
| [Private API](DEPLOY.md) | SQLite policy and simulated charges | Reviewer with an operator token |
| [Fiber lab](AGENT.md) | Private CKB-funded channels, a Fiber ledger and an agent ledger | Local reviewer or explicit scripted test |

The public pages never receive operator credentials. The [payment viewer](https://retrytoll.sharpcucumber512.chatgpt.site/payments/#recovery) shows previous network runs.

## Review a pending request

Keep the operator token on a trusted machine outside the agent environment. Use the same HTTPS service origin as the agent. In the repository root, run the following with RETRYTOLL_OPERATOR_TOKEN, RETRYTOLL_URL and RETRYTOLL_TASK configured.

```bash
python -m api.reviewer --task "$RETRYTOLL_TASK"
```

Check previous failures, available funds, the proposed operation and its price. Type **approve** to dispatch exactly that proposal, **reject** to close that operation, or press Enter to leave it pending on the persistent API. JSON checks require the original input file for approval. Supply it with `--candidate FILE`. Whitespace matters. The server stores its digest rather than the submitted JSON. After a decision, restart the agent on the same task. Completed calls return cached results.

An approval cannot raise the cap or buy a replacement input. A rejected operation stays closed. A new operation needs a separate review once the automatic allowance is used. Agent credentials cannot approve or reject. The short-lived pilot deletes its temporary database when the process exits.

## Recover a private Fiber trial

Stop the assignment worker. Keep the original chain and node data, the two databases, and the same job directory. Never share the SQLite files. New payment records temporarily retain settlement material alongside saved delivery data in the restricted local database. Use an isolated machine and protected storage. Terminal reconciliation deletes the active recovery entry. Backups may still contain private data.

With the original lab running, use this command, substituting the original folder when necessary.

```bash
python -m api.fiber_trial --recover --folder .jobs/fiber-trial
```

If the nodes have stopped, restart the same LAB with `bash dev.sh python -m api.fiber_trial --recover --folder .jobs/fiber-trial`. Do not initialise a replacement chain. The tool checks the original task binding and reservation. It reconciles the recorded operation. It never submits a new purchase.

| Observed state | Action |
| --- | --- |
| Undelivered received hold | Cancel the original invoice and confirm payer failure before releasing the reservation. |
| Saved delivery with a received hold | Check the original hash, amount, saved output and payment state. Resume settlement only with matching recovery material. |
| Paid invoice and successful payer | Restore the saved result and charge once. |
| Cancelled or expired invoice with confirmed failure | Release the agent reservation. The attempt remains closed and consumes its call slot. |
| Missing invoice, conflicting state, missing material or mismatched databases | Keep the reservation blocked. Inspect both node records before taking any further action. |

Older databases may lack task bindings or recovery material. This procedure cannot recreate those records. The workspace's separate Qwen repair uses its own database. Use **Reconcile and resume** there. For an undelivered Qwen hold, use the [manual cancellation procedure](README.md#recover-a-stranded-hold). A cancelled repair is closed and its previous purchases still count.

## Repeat the recovery test

In a fresh disposable lab with the agent dependencies installed, run the following once from the project root.

```bash
bash dev.sh bash -ec 'python channels.py && python -m api.lab_recovery'
python -m api.fiber_audit
```

The first command injects an invalid report and an interruption just before settlement. It checks both ledgers, restarts reconciliation twice and verifies exactly one net transfer. The second command checks the three committed captures offline. These records are internal consistency evidence. They cannot authenticate a remote party or establish a customer saving.
