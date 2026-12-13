#!/bin/bash
set -eu
set -o pipefail
python channels.py
python payment.py | tee invoices.log
grep -q 'Cancelled Failed' invoices.log
python bench.py --devnet | tee paid.log
python -c 'import json; r=json.load(open("live.json")); assert r["spent"]==6000 and len({e[str(i)] for e in r["events"] for i in [2,3]})==6'
python recovery_demo.py
