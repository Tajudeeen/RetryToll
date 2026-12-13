#!/bin/bash
set -euo pipefail
# Run from a fresh project directory under dev.sh.
test ! -f review.sqlite
printf 'n\n' | python review.py
python -c 'import json; r=json.load(open("review.json")); assert r["status"]=="paused" and r["spent"]==2000'
printf 'y\n' | python review.py
before=$(sha256sum review.json)
python review.py </dev/null
test "$before" = "$(sha256sum review.json)"
python - <<'PY'
import json, sqlite3
from rpc import rpc
r=json.load(open("review.json"))
assert r["status"]=="passed" and r["spent"]==4000
rows=sqlite3.connect("review.sqlite").execute(
    "SELECT provider,hash FROM payments JOIN ops USING(key) WHERE state='paid'"
).fetchall()
assert len(rows)==4
for i,h in rows:
    assert rpc(i,'get_invoice',payment_hash=h)['status']=='Paid'
    assert rpc(1,'get_payment',payment_hash=h)['status']=='Success'
    print('Verified',i,h)
PY
