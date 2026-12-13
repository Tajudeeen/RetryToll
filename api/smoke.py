"""Launch the exact application server twice on loopback with temporary credentials."""
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def call(path, token="", payload=None, status=200):
    req = Request(base+path, data=json.dumps(payload).encode() if payload else None,
                  headers={"Content-Type":"application/json","Authorization":"Bearer "+token})
    try:
        with urlopen(req, timeout=3) as response:
            assert response.status == status
            return json.load(response)
    except HTTPError as exc:
        if exc.code != status:
            raise
        return json.load(exc)


@contextmanager
def running():
    proc = subprocess.Popen([sys.executable, "-m", "gunicorn", "--no-control-socket", "--workers", "1",
        "--threads", "4", "--bind", f"127.0.0.1:{port}", "api.service:create_app()"],
        env=dict(os.environ, RAILWAY_VOLUME_MOUNT_PATH=tmp, RETRYTOLL_OPERATOR_TOKEN=admin))
    try:
        for _ in range(120):
            if proc.poll() is not None:
                raise RuntimeError("Server failed to start")
            try:
                if call("/health")["status"] == "ok":
                    break
            except URLError:
                time.sleep(.1)
        else:
            raise RuntimeError("Health check timed out")
        yield
    finally:
        proc.terminate()
        proc.wait(timeout=15)


if __name__ == "__main__":
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    admin = secrets.token_hex(32)
    with tempfile.TemporaryDirectory() as tmp:
        with running():
            task = call("/v1/tasks", admin, dict(cap=300, price=100, max_calls=3,
                        review_after=2, fields=["ticket"]), 201)
            prefix, agent = "/v1/tasks/"+task["task"]+"/", task["agent_token"]
            for i in ["first","second"]:
                call(prefix+"check", agent, dict(operation=i,candidate="{}"))
            last = dict(operation="third",candidate='{"ticket":"ok"}')
            assert call(prefix+"check",agent,last,409)["report"]["available"]==100
            call(prefix+"approve",agent,last,403)
        with running():
            assert call(prefix+"report",agent)["spent"]==200
            assert call(prefix+"approve",admin,last)["result"]["valid"]
            assert call(prefix+"check",agent,last)["report"]["spent"]==300
            print("HTTP checks passed: hold at 200, restart, operator approval, replay at 300")
