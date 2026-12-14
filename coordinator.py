"""One serial Fiber payer per job. Never resubmit an ambiguous transfer."""

import hashlib
import json
import secrets
import os
from ledger import Ledger
from payment import wait
from rpc import rpc


class Blocked(RuntimeError):
    pass


class Cancelled(Blocked):
    """Terminal cancellation with confirmed payer failure."""


class Coordinator(Ledger):
    def __init__(self, path, cap):
        super().__init__(path, cap)
        if str(path) != ":memory:":
            os.chmod(path, 0o600)
        self.db.execute("PRAGMA secure_delete=ON")
        self.db.execute("""CREATE TABLE IF NOT EXISTS settlement_keys(
            hash TEXT PRIMARY KEY, preimage BLOB NOT NULL, output_digest TEXT NOT NULL)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS payments(
            key TEXT PRIMARY KEY, provider INTEGER, hash TEXT UNIQUE, output TEXT)""")

    def _finish(self, key, h, state):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if not self.resolve(key, state):
                raise Blocked("Payment has already changed state")
            self.db.execute("DELETE FROM settlement_keys WHERE hash=?", (h,))
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def reconcile(self, key):
        i, h, output, amount, state = self.db.execute(
            "SELECT provider,hash,output,amount,state FROM payments JOIN ops USING(key) WHERE key=?",
            (key,)).fetchone()
        if state == "paid":
            return h, json.loads(output)
        if state == "cancelled":
            raise Cancelled("Payment already cancelled")
        invoice = rpc(i, "get_invoice", payment_hash=h)
        payer = rpc(1, "get_payment", payment_hash=h)
        if "invoice" in invoice and int(invoice["invoice"]["amount"],16) != amount:
            raise Blocked("Invoice amount mismatch")
        if invoice["status"] == "Received" and output is not None:
            saved = self.db.execute("SELECT preimage,output_digest FROM settlement_keys WHERE hash=?",
                                    (h,)).fetchone()
            if (not saved or "invoice" not in invoice or payer["status"] != "Inflight"
                    or "0x"+hashlib.sha256(saved[0]).hexdigest()!=h
                    or hashlib.sha256(output.encode()).hexdigest()!=saved[1]):
                raise Blocked("Cannot confirm original settlement. Check the original invoice.")
            rpc(i,"settle_invoice",payment_hash=h,payment_preimage="0x"+saved[0].hex())
            wait(1,"get_payment",h,"Success")
            invoice = rpc(i,"get_invoice",payment_hash=h)
            payer = rpc(1,"get_payment",payment_hash=h)
        if invoice["status"] == "Paid" and payer["status"] == "Success" and output is not None:
            if int(payer["fee"], 16) != 0:
                raise Blocked("Unexpected fee, review required")
            result = json.loads(output)
            self._finish(key, h, "paid")
            return h, result
        if invoice["status"] in ("Cancelled", "Expired") and payer["status"] == "Failed":
            self._finish(key, h, "cancelled")
            raise Cancelled("Cancelled, reservation released. Use a new attempt ID.")
        raise Blocked(f"{h} unresolved. No further spending allowed.")

    def verification(self, key, expression):
        from coder import verify
        from verifier import invoke

        endpoint = os.getenv("RETRYTOLL_VERIFIER")
        client = None
        if endpoint and not self.db.execute(
                "SELECT 1 FROM payments WHERE key=?", (key,)).fetchone():
            from provider import Client, secret
            client = Client(endpoint, secret())
            quote = client.quote(expression)

        def delivered(h):
            result = (client.verify(quote, h, expression) if client
                      else invoke(h, expression))
            # Full local cross-check for this small pilot, before releasing the hold.
            if result != verify(expression):
                raise ValueError("Verifier disagreed with the checkout oracle")
            return result

        return self.purchase_once(key, 3, delivered, pass_hash=True)

    def purchase_once(self, key, provider, work, amount=1000, *, pass_hash=False):
        # Atomically bind the reservation to a hash before payment dispatch.
        secret = secrets.token_bytes(32)
        h = "0x" + hashlib.sha256(secret).hexdigest()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            prior = self.db.execute(
                """SELECT provider,hash,output,state,amount
                FROM payments JOIN ops USING(key) WHERE key=?""",
                (key,),
            ).fetchone()
            if not prior:
                from funding import inspect_channel
                inspect_channel(provider, amount)
                if not self.reserve(key, amount):
                    raise Blocked("Budget unavailable or payment outstanding")
                self.resolve(key, "unknown")
                self.db.execute(
                    "INSERT INTO payments VALUES(?,?,?,NULL)", (key, provider, h)
                )
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

        if prior:
            i, old, output, state, price = prior
            if (provider, amount) != (i, price) or state == "cancelled":
                raise Blocked("Invalid reuse of operation ID")
            if state == "paid":
                return old, json.loads(output)
            return self.reconcile(key)

        invoice = rpc(
            provider,
            "new_invoice",
            amount=hex(amount),
            currency="Fibd",
            description="RetryToll dev assignment",
            expiry="0xe10",
            final_expiry_delta="0xdbba00",
            hash_algorithm="sha256",
            payment_hash=h,
        )
        rpc(1, "send_payment", invoice=invoice["invoice_address"], max_fee_amount="0x0")
        wait(provider, "get_invoice", h, "Received")
        try:
            output = work(h) if pass_hash else work()
            if output is None:
                raise ValueError("Invalid delivery")
            raw = json.dumps(output, allow_nan=False)
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute("UPDATE payments SET output=? WHERE key=?", (raw, key))
            self.db.execute("INSERT INTO settlement_keys VALUES(?,?,?)",
                            (h, secret, hashlib.sha256(raw.encode()).hexdigest()))
            self.db.commit()
        except Exception:
            self.db.rollback()
            rpc(provider, "cancel_invoice", payment_hash=h)
            wait(1, "get_payment", h, "Failed")
            return self.reconcile(key)
        rpc(
            provider,
            "settle_invoice",
            payment_hash=h,
            payment_preimage="0x" + secret.hex(),
        )
        wait(1, "get_payment", h, "Success")
        return self.reconcile(key)
