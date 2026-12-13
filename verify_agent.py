"""Check local receipts against both sides of each live devnet payment."""

import json
import sqlite3
from rpc import rpc

result = json.load(open("agent.json"))
db = sqlite3.connect("file:agent.sqlite?mode=ro", uri=True)
rows = db.execute(
    "SELECT provider,hash,amount FROM payments JOIN ops USING(key) WHERE state='paid'"
).fetchall()
assert {h for _, h, _ in rows} == {
    r[k] for r in result["attempts"] for k in ("model", "tests")
}
assert sum(n for _, _, n in rows) == result["paid"]
for provider, h, n in rows:
    invoice = rpc(provider, "get_invoice", payment_hash=h)
    p = rpc(1, "get_payment", payment_hash=h)
    assert invoice["status"] == "Paid" and p["status"] == "Success"
    assert int(p["fee"], 16) == 0 and int(invoice["invoice"]["amount"], 16) == n
    print(provider, h, n, "Paid / Success")
