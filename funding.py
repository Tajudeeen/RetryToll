"""Cross-check direct Fiber channels against the local CKB dev chain."""
import time
import json
from urllib.request import Request, urlopen

from coordinator import Blocked
from rpc import rpc


def ckb(method, *params):
    body = json.dumps(dict(id=1, jsonrpc="2.0", method=method, params=params))
    req = Request("http://127.0.0.1:8114", body.encode(),
                  {"Content-Type": "application/json"})
    with urlopen(req, timeout=10) as response:
        return json.load(response)["result"]


def inspect_channel(provider, amount):
    # Terminal payment status can precede channel commitment convergence.
    for attempt in range(21):
        try:
            return read_channel(provider, amount)
        except Converging:
            if attempt == 20:
                raise
            time.sleep(0.1)


class Converging(Blocked):
    pass


def read_channel(provider, amount):
    genesis = ckb("get_block_hash", "0x0")
    payer, seller = [rpc(i, "node_info") for i in (1, provider)]
    if not genesis or genesis != payer["chain_hash"] or genesis != seller["chain_hash"]:
        raise Blocked("Fiber and CKB chain mismatch")

    def direct(node, peer):
        channels = rpc(node, "list_channels", pubkey=peer["pubkey"])["channels"]
        ready = [c for c in channels if c["state"]["state_name"] == "ChannelReady"
                 and c["enabled"] and c["funding_udt_type_script"] is None]
        if len(ready) != 1:
            raise Blocked("Expected exactly one ready CKB channel")
        c = ready[0]
        # Fiber retains acknowledged removals until later commitments.
        if (int(c["offered_tlc_balance"], 16) or int(c["received_tlc_balance"], 16)
                or any(t["status"] not in ({"Inbound": "RemoveAckConfirmed"},
                                           {"Outbound": "RemoveAckConfirmed"})
                       for t in c["pending_tlcs"])):
            raise Converging("Expected one idle direct CKB channel")
        return ready[0]

    a, b = direct(1, seller), direct(provider, payer)
    if any(a[k] != b[k] for k in ("channel_outpoint", "channel_id")) or (
        a["local_balance"], a["remote_balance"]
    ) != (b["remote_balance"], b["local_balance"]):
        raise Converging("Channel views disagree")
    balance = int(a["local_balance"], 16)
    if balance < amount:
        raise Blocked("Insufficient outbound liquidity")
    raw = bytes.fromhex(a["channel_outpoint"][2:])
    if len(raw) != 36:
        raise Blocked("Bad funding outpoint")
    tx = "0x" + raw[:32].hex()
    point = dict(tx_hash=tx, index=hex(int.from_bytes(raw[32:], "little")))
    status = ckb("get_transaction", tx)["tx_status"]
    cell = ckb("get_live_cell", point, False)
    if (status["status"] != "committed" or cell["status"] != "live"
            or status["block_hash"] != cell["block_hash"]
            or cell["cell"]["output"]["type"] is not None):
        raise Blocked("No committed live native CKB funding cell")
    return dict(genesis=genesis, channel=a["channel_id"], provider=provider,
                outpoint=point, block=status["block_hash"],
                height=int(status["block_number"], 16),
                capacity=int(cell["cell"]["output"]["capacity"], 16),
                payer=balance, receiver=int(b["local_balance"], 16))
