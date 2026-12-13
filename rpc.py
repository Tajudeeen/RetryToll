import urllib.request as u, json, time


def rpc(i, m, **p):
    req = u.Request(
        "http://127.0.0.1:4171" + str(i),
        json.dumps(
            dict(id=1, jsonrpc="2.0", method=m, params=[p] if p else [])
        ).encode(),
        {"Content-Type": "application/json"},
    )
    r = json.load(u.urlopen(req, timeout=10))
    if "error" in r:
        raise RuntimeError(r["error"])
    return r["result"]
