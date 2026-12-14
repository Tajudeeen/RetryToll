#!/bin/bash
set -eu
project="$PWD"
cd "${LAB:-/tmp}"/fiber-0.10.1/tests
export PATH="$PWD/../../ckb_v0.210.0_x86_64-unknown-linux-gnu-portable:$PWD/../..:$PATH" RAYON_NUM_THREADS=2 TOKIO_WORKER_THREADS=2
dir="$PWD/deploy/node-data"
trap 'jobs -p | xargs -r kill' EXIT
if [ ! -d "$dir" ];then
ckb init -C "$dir" -c dev --force --ba-arg 0xc8328aabcd9b9e8e64fbc566c4385c3bdeb219d7
sed 's|../../deploy/contracts|../../../deploy/contracts|g' nodes/deployer/dev.toml > "$dir/specs/dev.toml"
sed -i 's/"Debug"/"Debug", "IntegrationTest"/' "$dir/ckb.toml"
fi
ckb run -C "$dir" --indexer >chain.log 2>&1 &
sleep 3
(while sleep 0.6;do bash deploy/generate-blocks.sh 1;done) >blocks.log 2>&1 &
for i in 1 2 3;do
if [ ! -e nodes/$i/config.yml ];then
HOME="$dir" ckb-cli wallet transfer --to-address "$(cat nodes/$i/ckb/wallet)" --capacity 100000 --fee-rate 2000 --privkey-path nodes/deployer/ckb/plain_key
sleep 9
cp nodes/deployer/dev.toml nodes/$i/
sed -e "s/41716/4171$i/" -e "/- cch/d;/- dev/d;/- prof/d" -e '/  udt_whitelist:/,/^services:/{ /^services:/!d; }' nodes/deployer/config.yml > nodes/$i/config.yml
fi
FIBER_SECRET_KEY_PASSWORD=password$i fnn --fiber-listening-addr "/ip4/127.0.0.1/tcp/834$((i+3))" -d nodes/$i >$i.log 2>&1 &
sleep 2
done
cd "$project"
python - <<'CHECK'
import time
from rpc import rpc
for i in (1,2,3):
    for attempt in range(60):
        try:
            rpc(i,"node_info")
            break
        except (OSError,RuntimeError):
            time.sleep(.5)
    else:
        raise SystemExit(f"Fiber node {i} did not become ready. Inspect {i}.log")
CHECK
if [ "$#" -gt 0 ]; then "$@"; else wait; fi
