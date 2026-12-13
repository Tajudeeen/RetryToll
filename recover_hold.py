"""Cancel a received, undelivered hold only after stopping the job worker."""
import argparse
import sqlite3
from pathlib import Path

from coordinator import Blocked
from payment import wait
from rpc import rpc


def recover(db, payment_hash):
    db.execute("BEGIN IMMEDIATE")
    try:
        row = db.execute("""SELECT provider, state, output, amount FROM payments
            JOIN ops USING(key) WHERE hash=?""", (payment_hash,)).fetchone()
        if not row or row[1] != "unknown" or row[2] is not None:
            raise Blocked("Expected an unresolved hold without a saved delivery")
        provider, _, _, amount = row
        params = dict(payment_hash=payment_hash)
        invoice = rpc(provider, "get_invoice", **params)
        if int(invoice["invoice"]["amount"], 16) != amount:
            raise Blocked("Quote mismatch")
        if invoice["status"] == "Received":
            rpc(provider, "cancel_invoice", **params)
        elif invoice["status"] not in ("Cancelled", "Expired"):
            raise Blocked("No confirmed hold or cancellation")
        payer = wait(1, "get_payment", payment_hash, "Failed")
        status = rpc(provider, "get_invoice", **params)["status"]
        if status not in ("Cancelled", "Expired") or payer["status"] != "Failed":
            raise Blocked("Awaiting both confirmations")
        db.execute("""UPDATE ops SET state='cancelled' WHERE key=(
            SELECT key FROM payments WHERE hash=?)""", (payment_hash,))
        db.commit()
        return dict(hash=payment_hash, invoice=status, payer=payer["status"],
                    released=amount)
    except BaseException:
        db.rollback()
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("payment_hash")
    args = parser.parse_args()
    print(recover(sqlite3.connect(args.database.resolve().as_uri() + "?mode=rw",
                                  uri=True), args.payment_hash))
