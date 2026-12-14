"""Private RetryToll service client. Reads credentials only from the environment."""
import argparse
import http.client
import json
import os
import re
import sys
from urllib.parse import urlsplit


def request(origin, token, path, body=None):
    target = urlsplit(origin)
    if (not target.hostname or target.username or target.password or target.fragment
            or target.query or target.path not in ("", "/")
            or (target.scheme != "https" and
                not (target.scheme == "http" and target.hostname == "127.0.0.1"))):
        raise ValueError("Use a trusted HTTPS origin or loopback HTTP")
    cls = http.client.HTTPSConnection if target.scheme == "https" else http.client.HTTPConnection
    conn = cls(target.hostname, target.port, timeout=15)
    try:
        payload = json.dumps(body).encode() if body is not None else None
        conn.request("POST" if payload else "GET", path, payload,
                     {"Content-Type": "application/json", "Authorization": "Bearer " + token})
        response = conn.getresponse()
        if response.status not in (200, 201, 400, 401, 403, 409):
            raise RuntimeError(f"Unexpected HTTP status {response.status}. Check the report before retrying.")
        return response.status, json.loads(response.read(1024*1024))
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["create", "check", "approve", "report", "feedback"])
    parser.add_argument("--task")
    parser.add_argument("--operation")
    args = parser.parse_args()
    path = "/v1/tasks"
    body = None
    if args.action == "feedback":
        path = "/v1/operator/feedback"
    elif args.action == "create":
        if sys.stdout.isatty():
            parser.error("Redirect creation output to a private file. It contains a task credential.")
        body = json.load(sys.stdin)
    else:
        if not re.fullmatch("[a-f0-9]{32}", args.task or ""):
            parser.error("Supply --task with the task ID")
        path += "/" + args.task + "/" + args.action
        if args.action != "report":
            if not args.operation:
                parser.error("Supply --operation with a stable identifier")
            body = dict(operation=args.operation, candidate=sys.stdin.read(32769))
    role = "OPERATOR" if args.action in ("create", "approve", "feedback") else "AGENT"
    status, output = request(os.environ["RETRYTOLL_URL"],
                             os.environ["RETRYTOLL_" + role + "_TOKEN"], path, body)
    print(json.dumps(output, indent=2))
    return 0 if status < 300 else 1


if __name__ == "__main__":
    sys.exit(main())
