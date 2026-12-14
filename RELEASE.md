# RetryToll release review · 14 December 2026

## Judge path

1. [Home](https://retrytoll.vercel.app/) shows the spending decision. The example uses no wallet.
2. [Workspace](https://retrytoll.vercel.app/workspace/) replays a recorded repair. Use 6,000, keep the job paused, reopen it and approve. Download the patch and report. Compare with the 2,000 stop.
3. [Payments](https://retrytoll.vercel.app/payments/) shows the complete recorded run, regardless of the selected replay cap. Compare the interrupted hold, approval and final balances.
4. [Custom tasks](https://retrytoll.vercel.app/tasks/) checks candidate responses supplied by the visitor. The pricing is simulated. Export a report and search for the task name.
5. [Try a fresh check](https://retrytoll.vercel.app/trial/#review). Save the pending review, reload, resume and compare stopping with approving. The optional survey is for actual participants. Do not send synthetic data to production.
6. The [original recording](https://retrytoll.sharpcucumber512.chatgpt.site/demo.mp4) shows the earlier local checkout and Fiber exercise. The newer HTTP verifier, SDK and custom task form are documented separately.

## Release checks

From the repository root, run `python -m unittest`, `python compare.py`, `python audit.py`, `python audit.py evidence/provider-run.json` and `python audit.py evidence/http-provider.json`. Install and test the [SDK](sdk/README.md) from a fresh directory. For browser checks install Playwright and Chromium. Start `python workspace.py`, then run `python smoke.py`, `python smoke_trial.py` and `python smoke_tasks.py`. Run `python smoke_feedback.py` after exporting to dist to test consent without submitting a response. For the static build, run `python export_demo.py /tmp/retrytoll-site`, serve that directory at the root of an HTTP origin and set RETRYTOLL_URL to the origin before running all three checks. Existing demo.mp4 is a separate published asset.

## Limits and review findings

- The Python SDK reserves a declared price, enforces limits under concurrent workers and requires reconciliation after ambiguous dispatch. It cannot police callbacks outside its ledger. Outputs are retained locally and need appropriate access controls.
- HTTP messages are authenticated with a shared key. A replayed quote or reused invoice is rejected. Remote TLS termination, independent node custody, adversarial provider behavior and real financial use remain outside the tested boundary.
- Local browser checks only establish structure and the presence of required values. They cannot judge whether an agent's response is factually correct. The public site holds no payer keys.
- The browser tests exercise software behavior. They do not establish that buyers understand approval or would pay for it. [Pilot plan](PILOT.md) includes a matched-outcome comparison. No completed external interviews are reported.
- These checks are an internal engineering review. No independent security audit has taken place.

## Filing

[CKBoost](https://ckboost.netlify.app/campaign/0x279c0e333974713deec12ddb210bb787ae07ae54b884cbc141d26fe9f03ca450) lists registration, project details and project submission. The final quest requests a pitch, external video URL, hosted interface with instructions, and current functionality and next steps. The [draft](SUBMISSION.md) follows that order. Confirm the registered wallet, team information and development dates. The organizer asks entrants to edit and review AI-assisted answers. Check that the recorded demo remains acceptable to the entrant before filing. Wallet-specific progress is unverified. No submission was made.
