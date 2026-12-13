#!/bin/bash
# Run inside dev.sh. Use a dedicated devnet and working directory.
set -euo pipefail
: "${LAB:?Set LAB to the development directory}"
python channels.py
"$LAB/build/bin/llama-server" -m "$LAB/q.gguf" --host 127.0.0.1 --port 8089 -c 2048 -t 4 >"$LAB/model.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for _ in {1..60}; do
    kill -0 "$pid"
    if curl -fs http://127.0.0.1:8089/health >/dev/null; then
        if [[ "${1:-}" == "--settlement" ]]; then python settlement.py --model; exit 0; fi
        if [[ "${1:-}" == "--web" ]]; then python workspace.py --live; exit 0; fi
        python agent.py "$@"
        python verify_agent.py
        exit 0
    fi
    sleep 1
done
echo "Model failed to start. Inspect $LAB/model.log" >&2
exit 1
