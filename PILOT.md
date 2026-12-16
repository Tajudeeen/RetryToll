# Testing the case for RetryToll

**Current evidence.** A separate verifier process accepted work after checking a received hold on node 3. Five transfers and one cancelled hold reconciled in a [fresh private run](evidence/provider-run.json). The node operator and the buyer are still the same developer. There are no external customer results.

## A ten-minute session with an agency lead

Ask for the last paid coding task that retried unexpectedly. How did the lead notice, what was the final outcome, which charges could they refuse, and who absorbed the cost? Record an amount only if they can tie it to a bill. Ask permission to use sanitized totals. Leave code, keys, payment hashes and client names out of the interview.

Have the lead run the 6,000 replay without coaching. At the pause, ask what was delivered, why three payments cover two attempts, how much is still at risk and whether they would approve the offset strategy. Record the decision before showing the final result. Repeat with a 2,000 cap. Note any point where they expect a real charge or miss the stop.

## Compare matched outcomes

Use **Compare costs** with one currency and the same completed fix and acceptance checks. Keep caching and hard caps in both runners. Subtract the reviewed run and added review time from baseline spend. A 20-unit baseline, 12-unit reviewed run and five minutes at 60 units/hour leave 3 units saved. This arithmetic example is illustrative. The form stays on the device. Count unfinished tasks separately, including the cost of completing them later.

| Anonymous task | Both passed? | Baseline | Reviewed | Minutes | Hourly cost | Net | Returned for another job? |
| --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | |

After five conversations, report the full denominator and every failed completion. A paid second job is stronger evidence than a positive comment. If review costs erase the benefit, ask whether the approval record alone justifies the workflow. If nobody chooses a second job, reconsider the buyer and pricing before expanding.

## Test the provider assumption separately

Ask an outside verifier operator how it currently quotes, handles failed delivery and reconciles invoices. Would it use a received hold before starting work? Compare settlement delays and unpaid jobs with its current arrangement. A partner trial requires a separate trust boundary, a mutually agreed quote, authenticated requests and independently controlled nodes. The current local worker is a prototype. Never expose its lab RPCs or reuse its fixture keys.

## Collect paired results without uploading client work

Open **Compare costs** on [New run](https://retrytoll.vercel.app/trial/). For each job choose which runs passed the same acceptance tests, enter the amounts in one currency and select **Add to pilot**. Record every pair. Use **Undo latest entry** for corrections. Save the report before refreshing. Entries are self-reported and stay in memory until reload. The export contains financial amounts. Obtain consent before sharing even if the customer is unnamed.

The report excludes incomplete pairs from net savings and shows missed and recovered fixes separately. Report costs of delayed or unfinished work alongside that figure. Subtract the workspace subscription and any additional channel or support costs before claiming a return on investment. Never extrapolate these examples to a monthly estimate without actual job volume.

## Optional feedback after a trial

Someone who finishes or stops a checkout trial on the production Vercel site can choose to send three categorical responses. The server increments one of 36 counters. No task rows, budget, code, names or free text belong in the request. A count measures a submission. Duplicate responses, selection bias and automated traffic are possible. Do not treat these counts as distinct people, observed adoption, paid demand or proof of product-market fit.

With the trusted Railway origin and operator credential configured in a private terminal as described in [deployment](DEPLOY.md), run `python -m api.client feedback`. Keep this credential out of the browser. For each reporting period record the before and after counts, include negative answers and disclose any test submissions. Never mix these counts with observed interview results.

### Invitation draft

I’m testing a tool for developers who pay for automated checks on fixed-price jobs. Have you had a coding agent retry something you already paid for? Could I watch you [try a short example](https://retrytoll.vercel.app/trial/#review) and hear how you would handle it in your usual workflow? No wallet or client files needed. I’d like to understand where the tool gets in your way, too.

### Interview record

Use one anonymous row per consenting participant. Ask permission separately before quoting anyone. Record the decision before showing the comparison.

| Session | Role | Last incident and usual alternative | Correctly identified cost and next action? | Stopped or approved? | Friction | Second job actually tried? |
| --- | --- | --- | --- | --- | --- | --- |

No interview data has been entered. Leave unknown values blank.

## Fieldwork status, 16 December 2026

One informal reviewer could not identify the intended customer. This prompted the fixed-price project view. The reviewer did not report an amount lost or agree to pay. The Railway HTTP logs available for 13 December 06:10 to 16 December 05:30 UTC showed zero successful POST requests to /v1/feedback with status 201. This is a bounded log observation. It cannot establish how many people used the interface. No interviews or revenue are claimed.

The opt-in questions now appear after a decision on the [sample project](https://retrytoll.vercel.app/projects/#sample) as well as the checkout trial. Both feed the same aggregate counters. An answer about a second job is a stated intention. Enter actual follow-up work separately in the interview table above. No automatic survey submissions are permitted in release tests.
