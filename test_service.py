import io
import json
import tempfile
import unittest
from pathlib import Path
from api.service import Service


class ServiceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"data.sqlite"
        self.admin = "a"*64
        self.app = Service(self.path, self.admin)
        self.policy = dict(cap=300, price=100, max_calls=4, review_after=2, fields=["ticket"])
        data = self.call(201, "/v1/tasks", self.policy, self.admin)
        self.task = "/v1/tasks/" + data["task"] + "/"
        self.agent = data["agent_token"]

    def call(self, expected, path, body=None, token=""):
        raw = json.dumps(body).encode()
        env = {"REQUEST_METHOD": "GET" if body is None else "POST",
               "PATH_INFO": path, "HTTP_AUTHORIZATION": "Bearer " + token,
               "CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(raw)),
               "wsgi.input": io.BytesIO(raw)}
        def check(status, headers):
            self.assertEqual(int(status.split()[0]), expected)
            self.assertEqual(dict(headers)["Cache-Control"], "no-store")
        return json.loads(self.app(env, check)[0])

    def test_isolation(self):
        self.call(200, "/health")
        self.call(401, self.task+"report")
        self.call(403, "/v1/tasks", self.policy, self.agent)
        other = self.call(201, "/v1/tasks", self.policy, self.admin)
        self.call(403, self.task+"report", token=other["agent_token"])
        self.call(403, self.task+"approve", {}, self.agent)
        self.call(400, self.task+"check", dict(operation="a", candidate="{}", approved=True), self.agent)
        self.call(400, "/v1/tasks", dict(self.policy, cap=True), self.admin)
        self.call(400, self.task+"check", dict(operation="x", candidate=" " * 33000), self.agent)
        with self.assertRaises(RuntimeError):
            Service(self.path, "")

    def test_durable_approval(self):
        for i, candidate in enumerate(["not-json", '{"ticket":null}']):
            data = self.call(200, self.task+"check", dict(operation=str(i),candidate=candidate), self.agent)
            self.assertFalse(data["result"]["valid"])
        args = dict(operation="final",candidate='{"ticket":"PRIVATE-STRING"}')
        blocked = self.call(409,self.task+"check",args,self.agent)
        self.assertEqual(blocked["report"]["spent"], 200)
        self.assertIn("approval", blocked["error"])
        self.app = Service(self.path, self.admin)
        result = self.call(200,self.task+"approve",args,self.admin)
        self.assertTrue(result["result"]["valid"])
        self.assertEqual(result["report"]["available"], 0)
        self.assertEqual(result, self.call(200,self.task+"check",args,self.agent))
        self.call(409,self.task+"approve",dict(args,operation="extra"),self.admin)
        self.call(409,self.task+"check",dict(args,candidate="{}"),self.agent)
        self.assertNotIn(b"PRIVATE-STRING", self.path.read_bytes())
        self.assertNotIn(self.agent.encode(), self.path.read_bytes())
