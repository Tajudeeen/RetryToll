from rpc import *
import secrets, hashlib


def wait(i, m, h, status):
    for _ in range(100):
        r = rpc(i, m, payment_hash=h)
        if r["status"] == status:
            return r
        time.sleep(0.15)
    raise RuntimeError((status, r))


def purchase(i, work, amount=1000):
    secret = secrets.token_bytes(32)
    h = "0x" + hashlib.sha256(secret).hexdigest()
    invoice = rpc(
        i,
        "new_invoice",
        amount=hex(amount),
        currency="Fibd",
        description="RetryToll dev assignment",
        expiry="0xe10",
        final_expiry_delta="0xdbba00",
        hash_algorithm="sha256",
        payment_hash=h,
    )
    print(json.dumps(dict(provider=i, hash=h, shannons=amount)), flush=True)
    rpc(1, "send_payment", invoice=invoice["invoice_address"], max_fee_amount="0x0")
    wait(i, "get_invoice", h, "Received")
    print("Received", flush=True)
    try:
        valid = work()
    except Exception:
        rpc(i, "cancel_invoice", payment_hash=h)
        raise
    if valid:
        rpc(i, "settle_invoice", payment_hash=h, payment_preimage="0x" + secret.hex())
    else:
        rpc(i, "cancel_invoice", payment_hash=h)
    status = wait(i, "get_invoice", h, "Paid" if valid else "Cancelled")["status"]
    p = wait(1, "get_payment", h, "Success" if valid else "Failed")
    print(status, p["status"], p.get("fee"), flush=True)
    return h


if __name__ == "__main__":
    purchase(2, lambda: True)
    purchase(3, lambda: False)
