#!/bin/bash
# Run inside dev.sh in a disposable lab. No secret or preimage in the capture.
set -euo pipefail
python channels.py
export RETRYTOLL_SECRET="$(python -c 'import secrets;print(secrets.token_hex(32))')"
export RETRYTOLL_PORT=8793 RETRYTOLL_VERIFIER=http://127.0.0.1:8793
python provider.py &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for _ in {1..20};do
  kill -0 "$pid"
  if python -c 'import socket;socket.create_connection(("127.0.0.1",8793),1).close()' 2>/dev/null; then
    if [[ "${1:-}" == "--proposals" ]]; then
      python smoke_proposals.py --devnet
    elif [[ "${1:-}" == "--agent" ]]; then
      shift
      python -m api.fiber_trial "$@"
    else
      python settlement.py
    fi
    exit 0
  fi
  sleep .25
done
exit 1
