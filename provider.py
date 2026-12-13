"""Authenticated verifier adapter for a private Fiber lab. No public RPC proxy."""
import hashlib
import hmac
import http.client
import json
import os
import re
import secrets
import sqlite3
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit

from verifier import SUITE, PRICE, serve
from rpc import rpc


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def sign(key, kind, obj):
    return hmac.digest(key, kind.encode() + b":" + encode(obj), "sha256").hex()


def secret():
    key = bytes.fromhex(os.environ["RETRYTOLL_SECRET"])
    if len(key) != 32:
        raise ValueError("Expected a 32-byte shared key")
    return key


def digest(expression):
    return hashlib.sha256(expression.encode()).hexdigest()


class Client:
    def __init__(self, endpoint, key):
        u = urlsplit(endpoint)
        if (not u.hostname or u.username or u.password or u.query or u.fragment
                or u.path not in ("", "/") or (u.scheme != "https" and
                not (u.scheme == "http" and u.hostname == "127.0.0.1"))):
            raise ValueError("Expected a configured HTTPS origin or loopback HTTP")
        self.url, self.key = u, key

    def post(self, path, body):
        nonce = secrets.token_hex(16)
        req = dict(nonce=nonce, timestamp=int(time.time()), body=body)
        cls = http.client.HTTPSConnection if self.url.scheme == "https" else http.client.HTTPConnection
        conn = cls(self.url.hostname, self.url.port, timeout=8)
        try:
            conn.request("POST", path, encode(req), {
                "Content-Type": "application/json", "X-Mac": sign(self.key, path, req)})
            response = conn.getresponse()
            if response.status != 200:
                raise ValueError(f"Provider returned {response.status}")
            data = json.loads(response.read(16384))
            if data["nonce"] != nonce or not hmac.compare_digest(
                    response.getheader("X-Mac", ""), sign(self.key, "reply", data)):
                raise ValueError("Unverified provider reply")
            return data["body"]
        finally:
            conn.close()

    def quote(self, expression):
        q = self.post("/quote", dict(suite=SUITE, digest=digest(expression)))
        if (q["digest"] != digest(expression) or q["suite"] != SUITE
                or type(q["amount"]) is not int or q["amount"] != PRICE
                or q["currency"] != "Fibd" or q["expires"] <= time.time()
                or q["node"] != rpc(3, "node_info")["pubkey"]):
            raise ValueError("Unacceptable verifier quote")
        return q

    def verify(self, q, h, expression):
        response = self.post("/verify", dict(quote=q, hash=h, expression=expression))
        result = response.pop("result")
        if response != dict(hash=h, suite=SUITE, amount=PRICE, status="Received",
                            digest=digest(expression)):
            raise ValueError("Delivery mismatch")
        return result


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        self.connection.settimeout(8)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 4096 or self.path not in ("/quote", "/verify"):
                raise ValueError()
            data = json.loads(self.rfile.read(size))
            key = self.server.key
            if (not hmac.compare_digest(self.headers.get("X-Mac", ""), sign(key,self.path,data))
                    or abs(time.time() - data["timestamp"]) > 30):
                raise ValueError()
            req = data["body"]
            db = self.server.store
            db.execute("DELETE FROM seen WHERE expires < ?", (time.time(),))
            db.execute("INSERT INTO seen VALUES(?,?)", (data["nonce"], int(time.time())+65))
            if self.path == "/quote":
                if req["suite"] != SUITE or not re.fullmatch("[a-f0-9]{64}", req["digest"]):
                    raise ValueError()
                reply = dict(**req, node=rpc(3, "node_info")["pubkey"], amount=PRICE,
                             currency="Fibd", expires=int(time.time())+60, id=secrets.token_hex(16))
                reply["signature"] = sign(key, "quote", reply)
            else:
                q = req["quote"]
                signature = q.pop("signature")
                if (not hmac.compare_digest(signature, sign(key, "quote", q))
                        or q["expires"] <= time.time() or q["amount"] != PRICE
                        or q["node"] != rpc(3, "node_info")["pubkey"]
                        or q["digest"] != digest(req["expression"])
                        or not re.fullmatch("0x[a-f0-9]{64}", req["hash"])):
                    raise ValueError()
                db.execute("INSERT INTO deliveries VALUES(?,?)", (q["id"], req["hash"]))
                reply = serve(dict(suite=SUITE, expression=req["expression"], hash=req["hash"]))
            envelope = dict(nonce=data["nonce"], body=reply)
            payload = encode(envelope)
        except Exception:
            self.send_error(400, "Request rejected")
            return
        self.send_response(200)
        self.send_header("X-Mac", sign(key, "reply", envelope))
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def server(port, key, database):
    httpd = HTTPServer(("127.0.0.1", port), Handler)
    httpd.key = key
    httpd.store = sqlite3.connect(database, isolation_level=None, check_same_thread=False)
    httpd.store.executescript("""
        CREATE TABLE IF NOT EXISTS seen(nonce TEXT PRIMARY KEY, expires INTEGER);
        CREATE TABLE IF NOT EXISTS deliveries(id TEXT PRIMARY KEY, hash TEXT UNIQUE);
    """)
    return httpd


if __name__ == "__main__":
    with server(int(os.getenv("RETRYTOLL_PORT", "8793")), secret(), "provider.sqlite") as service:
        service.serve_forever()
