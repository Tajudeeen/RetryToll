# Local model experiment

A small agency operator delegates one checkout rounding fix under a 6,000-shannon cap. One quote buys a syntactically valid arithmetic expression and another buys its test report. Each costs 1,000 dev shannons. A wrong answer still incurs both charges when those services delivered correctly. These prices are experimental and do not measure actual inference costs.

## Observed December 13
[Attempt history](evidence/paused.json) · [Completed repair](evidence/repaired.json) · [Payment checks](evidence/payments.log)

Qwen2.5-Coder-0.5B-Instruct Q4_K_M produced the same incorrect expression twice, including after feedback. It ignored the input price and failed 1,000 of 1,111 checks. The second attempt used the same syntax tree, so the verifier receipt was reused. The operator declined at 3,000 and approved later. The guided retry supplied the formula structure and restricted the model to an offset between 0 and 99. It chose 50. All 11 prices crossed with all 101 integer discount rates passed. A third process reopened the same result without new purchases.

This was one controlled experiment. We explored the guided prompt before the recorded run, including an unrestricted invalid output and a three-digit answer of 500. The final grammar encodes the offset range. This is assisted synthesis, not evidence of autonomous general coding performance. The policy pauses after two unsuccessful attempts, even if their outputs differ. Both providers run locally. The test hashes refer to a disposable private chain. No outside provider accepts these payments.

## Reproduce
Complete the README lab setup on Linux x86-64. Keep LAB exported. Install unzip if necessary. Download the engine and model once.

```bash
set -eo pipefail
curl -fsSL https://github.com/ggml-org/llama.cpp/releases/download/b6000/llama-b6000-bin-ubuntu-x64.zip -o "$LAB/ll.zip"
echo "66244356dd242ae3a2510929ec4a840db65a3f9e7ad712918dbf02a266badfa5  $LAB/ll.zip" | sha256sum -c -
unzip -oq "$LAB/ll.zip" -d "$LAB"
curl -fsSL https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct-GGUF/resolve/main/qwen2.5-coder-0.5b-instruct-q4_k_m.gguf -o "$LAB/q.gguf"
echo "1d9614638d18024d0fbb36575a15f1302a3adf044df10345688ec4f6e1c4ff32  $LAB/q.gguf" | sha256sum -c -
bash dev.sh bash local_agent.sh --cap 6000
```

If prompted, enter n and inspect agent.json. Repeat the final command with the same database and approve with y. Inspect agent.patch after success. Output varies by inference environment. The model gets only the bounded fixture prompt. The verifier interprets whitelisted arithmetic without executing model code. Invalid output triggers cancellation and halts this job. Preserve the database on errors. Use a separate fresh checkout and lab for a new assignment. Do not change the model or test suite mid-job.
