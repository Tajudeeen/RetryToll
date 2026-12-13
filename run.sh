#!/bin/bash
set -eu
set -o pipefail
python channels.py
python payment.py | tee invoices.log
grep -q 'Cancelled Failed' invoices.log
python bench.py --devnet | tee paid.log
test "$(grep -c 'Paid Success' paid.log)" = 6
