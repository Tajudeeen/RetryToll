from rpc import *

for i, peer in enumerate(
    [
        "QmSRcPqUn4aQrKHXyCDjGn2qBVf43tWBDS2Wj9QDUZXtZp",
        "QmaFDJb9CkMrXy7nhTWBY5y9mvuykre3EzzRsCJUAVXprZ",
    ],
    2,
):
    key = rpc(i, "node_info")["pubkey"]
    if not any(p["pubkey"] == key for p in rpc(1, "list_peers")["peers"]):
        rpc(1, "connect_peer", address=f"/ip4/127.0.0.1/tcp/834{i+3}/p2p/{peer}")
        time.sleep(1)
    if not rpc(1, "list_channels", pubkey=key)["channels"]:
        print(rpc(1, "open_channel", pubkey=key, funding_amount=hex(500 * 10**8)))
        time.sleep(12)
for attempt in range(60):
    ready = {
        p["pubkey"]
        for p in rpc(1, "list_channels", limit="0x10")["channels"]
        if p["state"]["state_name"] == "ChannelReady"
    }
    if all(rpc(i, "node_info")["pubkey"] in ready for i in [2, 3]):
        break
    time.sleep(1)
else:
    raise RuntimeError("Channels not ready")
