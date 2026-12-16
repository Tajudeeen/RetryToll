# Release evidence · 16 December 2026

Use the [updated demo](https://www.youtube.com/watch?v=GMDUIVMwXaE) and [Projects](https://retrytoll.vercel.app/projects/#sample). The original review below is historical.

| Judging criterion | Current evidence | Limit |
|---|---|---|
| Functional completeness | [Browser to devnet and back](PROJECTS.md#end-to-end-evidence) | Fixed checkout suite |
| User flow and experience | [Mobile and desktop paths](smoke_projects.py) | Local files for devnet |
| Fiber and CKB relevance | [Five project payments](evidence/project-fiber.json) | Private chain, one operator |
| Technical soundness | [Reconciliation and retry tests](tests/test_project_fiber.py) | Unsigned local reports |
| User friendliness | [Wallet-free sample](https://retrytoll.vercel.app/projects/#sample) | Independent usability study pending |
| Market viability | [Target users and pilot](PILOT.md) | No paid adoption documented |
| Documentation quality | [Setup and recovery](PROJECTS.md) | Requires local Linux for private nodes |
| Practical usefulness | [Matched costs and missed fixes](benchmark/README.md) | Synthetic cases only |
| Further development | [Pilot milestones](SUBMISSION.md) | Independent verifier still needed |

# RetryToll mock judging · 13 December 2026

**Verdict.** Worth submitting as a working experiment. The hardest question is why an agency would pay for RetryToll when its runner can already cap spending and reuse results. This run shows a decision the operator can make. It offers no evidence yet that customers value that decision enough to switch.

## Follow-up after the review

The [new capture](evidence/settlement.json) addresses the technical part of the Fiber and CKB objection below. Before purchase the coordinator checks a committed, live CKB funding output. Five Fiber payments match the balance changes at both endpoints. An interrupted hold was cancelled without a debit. Run `python audit.py`. This improves technical evidence while independent supplier adoption and buyer demand remain open. The table preserves the original review.

## Entry checks

The [announcement](https://talk.nervos.org/t/show-me-the-use-case-fiber-network-product-hackathon-announcement/11371) allows a hosted interface with video of local Fiber functionality. The [public replay](https://retrytoll.sharpcucumber512.chatgpt.site) worked through approval and completion. The [recording](https://retrytoll.sharpcucumber512.chatgpt.site/demo.mp4) shows private devnet execution. Keep both accessible alongside the source. The hosted browser simulates purchases. All three nodes belong to the builder.

Confirm registration, team details and original work eligibility in [CKBoost](https://ckboost.netlify.app/campaign/0x279c0e333974713deec12ddb210bb787ae07ae54b884cbc141d26fe9f03ca450). Review the [draft](SUBMISSION.md) and file before the deadline. Neither registration nor submission has been verified.

## What did the operator actually save?

Run `python compare.py` and `python -m unittest` with Python 3.11+. Hold the three [recorded proposals](evidence/repaired.json), guided strategy, verification suite, 6,000 cap and 1,000 per purchase fixed. Both automatic policies require room for a full round before starting. Prices are in dev shannons with zero route fees.

| Policy | Spend | Outcome |
| --- | ---: | --- |
| Automatic, pay for every check | 6,000 | Passed |
| Automatic, reuse identical checks | 5,000 | Passed |
| RetryToll, leave paused | 3,000 | Unfinished |
| RetryToll, approve and finish | 5,000 | Passed |

Caching accounts for the entire 1,000 difference. Approval leaves the final 2,000 undecided. Stopping also gives up the successful repair in this example. The guided template supplies the formula structure and the model chooses the rounding offset. Approval itself did not improve the formula.

The first two rows are modeled alternatives. The last two replay successive states of one local run. The comparison reruns the verifier and checks the saved reports, [patch](evidence/repair.patch) and five unique hashes against the [payment log](evidence/payments.log). This checks internal consistency only. It cannot independently authenticate a private node or predict how a different model would behave.

## Review against the published criteria

The announcement lists no numerical weights. These are internal assessments.

| Criterion | Assessment | What a judge can check |
| --- | --- | --- |
| Functional completeness | Strong within scope | Start, pause, resume and download one checkout repair. Other tasks are unsupported. |
| User flow and experience | Strong | At 6,000 inspect three receipts before approving. The fifth closes the job with 1,000 left. |
| Relevance to Fiber and CKB | Partial | The video shows two separately paid services. The cap and reuse work locally even without Fiber. Independent settlement demand is untested. |
| Technical soundness | Promising | [Boundary tests](tests/test_limits.py) and [restart evidence](recovery.log) cover tight caps and recovery after settlement. An ambiguous earlier hold can still block work. |
| User friendliness | Mixed | No wallet needed to try it. Ask a new operator to explain why a failed check was paid and how much approval authorizes. |
| Market viability | Weak | No paying buyer or independent supplier. Market estimates and pricing are hypotheses. |
| Documentation quality | Strong | [Setup](README.md) and [model notes](MODEL.md) separate scripted, replay and live runs. Fresh setup by another developer remains unverified. |
| Practical usefulness | Mixed | A lead can withhold the next purchase. The same stop can delay a legitimate fix. |
| Potential for further development | Promising | The next test needs one agency workflow and one separately operated service. |

## What would change the verdict, in priority order?

1. **Buyer demand.** Ask five agency leads for a recent failed job they paid for. With consent, compare redacted traces against their existing cached runner. Record spend at equal completion, review minutes, missed repairs and voluntary second jobs. A paid pilot would support pricing. If nobody returns or the review costs more than it saves, narrow the use case.
2. **Fiber demand.** Have an independent verifier quote, deliver and receive payment on its own test node. Compare reconciliation time and failed payments with ordinary consolidated billing. If both services always belong to the agency, justify why an internal ledger would be insufficient.
3. **Recovery.** Interrupt a hold before delivery and test reconciliation with the same payment hash. Require one final charge or a confirmed cancellation before releasing the reservation. Keep unresolved jobs blocked.
